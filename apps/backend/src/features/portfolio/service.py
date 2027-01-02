"""The reads and writes of the Portfolio, one public function for each operation of the contract."""

import datetime as dt
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.src.features.goals import service as goals
from backend.src.features.portfolio import ledger, limits, moves, repository, rules
from backend.src.features.portfolio.ledger import Counts, Held, HeldPage, RatingShown, Shown
from backend.src.features.portfolio.money import Payout
from backend.src.features.portfolio.moves import Purchase
from backend.src.features.portfolio.plan import terms_of
from backend.src.features.portfolio.round import WAIT_S, Refreshes
from backend.src.features.portfolio.rules import Holding, Payment
from backend.src.features.sync import saved, storing
from backend.src.features.sync.joining import Moments, Stored
from backend.src.features.sync.kept import Kept
from backend.src.features.sync.market import Market
from backend.src.features.sync.round import SyncState
from backend.src.features.sync.rules import BondFacts
from backend.src.shared.db import Connection, Database, RowRefused
from backend.src.shared.errors import Conflict, NotFound, ValidationFailed
from backend.src.shared.ids import new_id

LIMIT = 100
FIRST_YEAR, LAST_YEAR = 1990, 2199
NOT_WATCHED = "This bond is not on the Watchlist."
NOT_HELD = "No bond with this id is in the Portfolio."
Log = Callable[[Connection, str, tuple[str, str | None, object, object], int], None]
OfWebsites = Mapping[str, tuple[Stored, Moments]]


@dataclass(frozen=True)
class PaymentPage:
    """`planned` has the planned payouts of the bond by month, for the words around a payment."""

    rows: Sequence[Payment]
    cursor: str | None
    planned: Mapping[str, Payout]


@dataclass(frozen=True)
class PlannedPayouts:
    rows: Sequence[Payout]
    most_minor: int


@dataclass(frozen=True)
class Detail:
    shown: Shown
    goal: goals.Short | None


@dataclass(frozen=True)
class Matrix:
    year: int
    months: tuple[str, ...]
    years: tuple[int, ...]
    rows: Sequence[tuple[Held, RatingShown]]


class PortfolioService:
    """`log` writes a row of the Change Log; the table belongs to the Watchlist, which stands above this feature."""

    def __init__(
        self, database: Database, look_up: Callable[[str], BondFacts | None], market: Market, log: Log
    ) -> None:
        self._database = database
        self.one_refresh = threading.Lock()  # a tap on Sync this bond starts when the answer of the one before is kept
        self._refreshes = Refreshes(look_up)
        self._market = market
        self._log = log
        self._held = Kept(ledger.held_of)
        self._facts = Kept(saved.answer_for_list)

    def held_page(self, conn: Connection, query: Mapping[str, Any]) -> HeldPage:
        """The bought bonds for getBonds, inside the read of the Watchlist, so both come from one moment."""
        today = saved.today()
        found, stored = self._all(conn, today)
        page = ledger.page_of(found, query)
        traded = self._market.of_bonds(conn, {one.one.isin for one in page.rows})
        rows = []
        for one in page.rows:
            isin = one.one.isin
            of_websites, moments = stored[isin]
            facts = saved.with_moments(self._facts.of(isin, of_websites, today), moments)
            rows.append(ledger.shown_of(one, facts, traded[isin], today))
        return HeldPage(page, rows)

    def held_counts(self, conn: Connection) -> Counts:
        """For every other view of getBonds."""
        return ledger.counts_of(self._all(conn, saved.today())[0])

    def get_bond_detail(self, row: str) -> Detail:
        with self._database.read() as conn:
            shown = self.shown(conn, row)
            goal = shown.held.one.goal
            return Detail(shown, goals.short(conn, goal, shown.today) if goal else None)

    def shown(self, conn: Connection, row: str) -> Shown:
        """One bought bond in full; also the answer of moveBond and linkGoal, inside their transaction."""
        holding, today = known(conn, row), saved.today()
        (one,), stored = self._worked_out(conn, [holding], today)
        facts = saved.worked_out(*stored[holding.isin])
        return ledger.shown_of(one, facts, self._market.of_bond(conn, holding.isin), today)

    def refresh_bond_facts(self, row: str) -> None:
        """Asks the websites for one bond, before any write of this tap begins (DBC-12). When they fail, its facts stay."""
        with self._database.read() as conn:
            isin = known(conn, row).isin
        self._refreshes.ask(row, isin)
        self._market.start()

    def refreshed(self) -> SyncState:
        """What the app gets after a refresh that came to its end."""
        return SyncState("success", storing.now(), 1, 1, wait_seconds=WAIT_S, trading=self._market.trading_days())

    def get_planned_payouts(self, row: str, form: Mapping[str, Any]) -> PlannedPayouts:
        """The payouts the owner should have got since the day of the form. Nothing is stored."""
        today, bought_on = saved.today(), limits.purchase_day(form["purchaseDate"])
        with self._database.read() as conn:
            bond = repository.watched_bond(conn, row)
        if bond is None:
            raise NotFound(NOT_WATCHED)
        facts = ledger.terms_facts(bond.facts, bond.start_on)
        terms = terms_of(facts, bought_on, form["quantity"], form.get("creditDay"))
        return PlannedPayouts(limits.to_ask(terms, today), bond.most)

    def get_cashflow_matrix(self, year: str | None = None) -> Matrix:
        """Every bought bond with one calendar year of payouts, in the order of the list."""
        today = saved.today()
        wanted = today.year if year is None else int(year)
        if not FIRST_YEAR <= wanted <= LAST_YEAR:
            raise ValidationFailed(errors=[("query:/cy", "is outside the limits")])
        with self._database.read() as conn:
            found, stored = self._all(conn, today)
        rows = []
        for one in sorted(found, key=ledger.key_of):
            isin = one.one.isin
            rows.append((one, ledger.rating_of(one.one, self._facts.of(isin, stored[isin][0], today))))
        return Matrix(wanted, rules.columns(wanted, today), rules.years_of(one.bought for one in found), rows)

    def get_payments(self, holding: str, cursor: str | None = None, limit: int = LIMIT) -> PaymentPage:
        """The saved payments of a bought bond, the oldest month first. The cursor is the last payment that was shown."""
        today = saved.today()
        with self._database.read() as conn:
            one = self._one(conn, holding, today)
        rows = list(one.payments.values())
        start = 0
        if cursor is not None:
            ids = [one.row for one in rows]
            if cursor not in ids:
                raise ValidationFailed(errors=[("query:/cursor", "is no cursor of this list")])
            start = ids.index(cursor) + 1
        page = rows[start : start + limit]
        return PaymentPage(page, page[-1].row if start + limit < len(rows) else None, planned_by_month(one))

    def create_payment(self, holding: str, body: Mapping[str, Any]) -> tuple[Payment, Payout | None]:
        """One payment of one month and its line in the Change Log, in one transaction: both are stored, or nothing."""
        today, now_ms = saved.today(), storing.in_ms(storing.now())
        with self._database.write() as conn:
            one = self._one(conn, holding, today)
            values = limits.new_payment(body, one.bought, today)
            row, month = self._store(conn, holding, values, now_ms), str(values["payout_month"])
            payment = next(each for each in repository.payments_of(conn, [holding])[holding] if each.row == row)
        return payment, planned_by_month(one).get(month)

    def purchase_of(self, conn: Connection, row: str, form: Mapping[str, Any]) -> Purchase:
        """Step 1 of the Move, inside its transaction: the values of the form. The Watchlist then asks for goal and company."""
        bond = repository.watched_bond(conn, row)
        if bond is None:
            raise NotFound(NOT_WATCHED)
        return moves.purchase_of(row, bond.most, ledger.terms_facts(bond.facts, bond.start_on), form, saved.today())

    def add_bought(self, conn: Connection, one: Purchase, now_ms: int) -> None:
        """Step 2 of the Move: the holding and its old payouts, each with its line in the Change Log. One error stores nothing."""
        holding, payments = moves.holding_of(one), moves.payments_of(one)
        try:
            repository.add_holding(conn, holding)
        except RowRefused:
            raise Conflict("This purchase does not fit what is saved already.") from None
        for values in payments:
            self._store(conn, one.row, values, now_ms)

    def _store(self, conn: Connection, holding: str, values: Mapping[str, object], now_ms: int) -> str:
        """A payment never stands without its line in the Change Log."""
        row = new_id(now_ms)
        try:
            repository.add_payment(conn, {**values, "id": row, "holding_id": holding, "recorded_at": now_ms})
        except RowRefused:
            raise Conflict("This payment does not fit the payments that are saved already.") from None
        amount = values.get("received_minor", values.get("liquidation_proceeds_minor"))
        self._log(conn, holding, ("paymentRecorded", str(values["payout_month"]), None, amount), now_ms)
        return row

    def _one(self, conn: Connection, row: str, today: dt.date) -> Held:
        return self._worked_out(conn, [known(conn, row)], today)[0][0]

    def _all(self, conn: Connection, today: dt.date) -> tuple[list[Held], OfWebsites]:
        return self._worked_out(conn, repository.holdings(conn), today)

    def _worked_out(
        self, conn: Connection, holdings: Sequence[Holding], today: dt.date
    ) -> tuple[list[Held], OfWebsites]:
        """Each table is asked once for all bonds, never once for each bond, and without a bond not at all."""
        if not holdings:
            return [], {}
        stored = saved.rows_of(conn, {one.isin for one in holdings})
        payments = repository.payments_of(conn, [one.row for one in holdings])
        found = [
            self._held.of(one.row, (one, payments[one.row], stored[one.isin][0].ratings), today) for one in holdings
        ]
        return found, stored


def planned_by_month(one: Held) -> dict[str, Payout]:
    return {each.month: each for each in one.bought.planned}


def known(conn: Connection, row: str) -> Holding:
    found = repository.holding_of(conn, row)
    if found is None:
        raise NotFound(NOT_HELD)
    return found
