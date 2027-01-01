import datetime as dt
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Protocol

from backend.src.features.goals import service as goals
from backend.src.features.portfolio.ledger import Counts, HeldPage, Shown
from backend.src.features.portfolio.service import NOT_HELD, PortfolioService
from backend.src.features.sync import news, saved, storing
from backend.src.features.sync.joining import Moments, Stored
from backend.src.features.sync.kept import Kept
from backend.src.features.sync.liquidity import Liquidity
from backend.src.features.sync.market import Market
from backend.src.features.sync.names import name_key
from backend.src.features.sync.news import News
from backend.src.features.sync.payouts import PayoutPlan
from backend.src.features.sync.round import SyncRound, SyncState
from backend.src.features.sync.rules import BondFacts
from backend.src.features.sync.saved import SavedFacts
from backend.src.features.watchlist import repository
from backend.src.features.watchlist.limits import refuse_company, refuse_ended, refuse_missing, refuse_risk, refused
from backend.src.features.watchlist.own_values import (
    Own,
    for_payouts,
    name_of,
    of_website,
    one_line,
    read_own,
    scaled,
    typed_payouts,
    without_the_same,
)
from backend.src.features.watchlist.rules import Active, Entry
from backend.src.features.watchlist.watched import Listed, Watched, best_yield, listed_of, worked_out
from backend.src.shared.brokers import clean_broker
from backend.src.shared.db import Connection, Database, answers, settings_row
from backend.src.shared.errors import (
    AppError,
    Conflict,
    NoInternet,
    NotFound,
    PreconditionFailed,
    ValidationFailed,
)

Rows = tuple[Stored, Moments]


@dataclass(frozen=True)
class Lookup:
    isin: str
    found: BondFacts | None = None
    duplicate: bool | None = None
    broker: str | None = None
    fetched_at: dt.datetime | None = None
    own: Own = field(default_factory=dict)
    locked: bool = False
    liquidity: Liquidity = field(default_factory=Liquidity)

    plan: PayoutPlan | None = None

    @property
    def payouts(self) -> PayoutPlan:
        return self.plan or saved.payouts(self.found, {})


class Chosen(Protocol):
    @property
    def rows(self) -> Sequence[Listed]: ...


class WatchlistService:
    """Without `portfolio` no bond can be moved; app.py hands it over as the last step of FEAT-033."""

    def __init__(
        self,
        database: Database,
        look_up: Callable[[str], BondFacts | None],
        rounds: SyncRound,
        market: Market,
        portfolio: PortfolioService | None = None,
    ) -> None:
        self.portfolio = portfolio
        self._database = database
        self._look_up = look_up
        self._rounds = rounds
        self._market = market
        self._danger = Kept(saved.in_danger)
        self._facts = Kept(saved.answer_for_list)

    def lookup_isin(self, isin: str) -> Lookup:
        """The websites first; a Fetch also starts the reading of the trading days, or joins the one that runs."""
        found = self._ask(isin)
        fetched_at = dt.datetime.now(dt.UTC)
        with self._database.read() as conn:
            self._market.start(conn)
            traded = self._market.of_bond(conn, isin)
            if found is None:
                return Lookup(isin, liquidity=traded)
            duplicate, broker = repository.saved_entry(conn, isin)
            others = repository.watched_of(conn, isin)
        return Lookup(isin, found, duplicate, broker, fetched_at, others[0].own if others else {}, liquidity=traded)

    def _ask(self, isin: str) -> BondFacts | None:
        try:
            return self._look_up(isin)
        except NoInternet:
            raise
        except AppError:
            self._market.start()
            raise

    def liquidity(self, isin: str) -> Liquidity:
        with self._database.read() as conn:
            return self._market.of_bond(conn, isin)

    def watch_months(self, query: Mapping[str, Any]) -> PayoutPlan:
        """The payouts of the open form: the values typed there, else the stored facts of the websites."""
        typed = typed_payouts(query)
        with self._database.read() as conn:
            facts = saved.read(conn, query["isin"])
        return saved.payouts(facts.answer if facts else None, typed)

    def refresh_watchlist(self, key: str) -> SyncState:
        return self._rounds.start(key)

    def watch_detail(self, row: str) -> tuple[Watched, Lookup, list[Entry]]:
        with self._database.read() as conn:
            one = self._watched(conn, self._entry(conn, row))
            everywhere = repository.watched_of(conn, one.entry.isin)
        facts, broker = one.facts, one.entry.values["broker_name"]
        answer = facts.answer if facts and facts.fetched_at else None
        if answer:
            answer = replace(
                answer, next_interest=saved.next_interest_with(answer, for_payouts(one.entry.own), saved.today())
            )
        fetched_at = facts.fetched_at if facts else None
        lookup = Lookup(
            one.entry.isin, answer, True, broker, fetched_at, one.entry.own, True, one.liquidity, one.payouts
        )
        return one, lookup, sorted(everywhere, key=best_yield)

    def create_bond(self, body: Mapping[str, Any]) -> Watched:
        """Saves one entry. The refusals come in the order of the contract; without a refusal all is stored, or nothing."""
        if body["watchState"] != "watching":
            raise ValidationFailed(errors=[("/watchState", "is watching for a new entry")])
        isin, plan, now_ms = body["isin"], read_plan(body), storing.in_ms(storing.now())
        with self._database.write() as conn:
            facts, others = saved.read(conn, isin), repository.watched_of(conn, isin)
            answer = facts.answer if facts else None
            website = of_website(answer)
            own = wanted_own(body, facts, others[0].own if others else {})
            company, name = repository.company_of(conn, isin)
            left_out = frozenset() if name else repository.names_left_out(conn, company)
            name = name or name_key(own.get("company_name"))  # counts only when no website name is stored (DBC-03)
            new = Active("", isin, company, name, None, None, "", watching=True, left_out=left_out)
            refuse_company(new, plan.get("broker_name"), repository.active(conn))
            refuse_ended(answer, own, saved.today())
            refuse_missing(answer, own, plan.get("offered_yield_percent"))
            refuse_risk(answer, own, body.get("confirmedRisk"))
            bond = saved.make_bond(conn, isin)
            row = repository.add_entry(conn, bond, plan, now_ms)
            for one in repository.watched_of(conn, isin):
                repository.change_own(conn, one, own, website, now_ms)
            saved.warn(conn, bond, facts)
            return self._watched(conn, self._entry(conn, row))

    def update_bond(self, row: str, body: Mapping[str, Any], version: str) -> Watched:
        plan, now_ms = read_plan(body), storing.in_ms(storing.now())
        with self._database.write() as conn:
            old = self._changeable(conn, row)
            if version != etag(old):
                raise PreconditionFailed
            if "broker_name" in plan:
                new = Active(row, old.isin, old.company_key, "", None, None, "", watching=True)
                twins = [one for one in repository.active(conn) if one.isin == old.isin and one.watching]
                refuse_company(new, plan["broker_name"], twins)
            facts = saved.read(conn, old.isin)
            answer = facts.answer if facts else None
            website = of_website(answer)
            own = wanted_own(body, facts, old.own)
            self._refuse_new_name(conn, old, own)
            refuse_missing(answer, own, plan.get("offered_yield_percent", old.values["offered_yield_percent"]))
            repository.change_plan(conn, old, plan, now_ms)
            if "ownValues" in body:
                for one in repository.watched_of(conn, old.isin):
                    repository.change_own(conn, one, own, website, now_ms)
            return self._watched(conn, self._entry(conn, row))

    def delete_watch_bond(self, row: str) -> None:
        """Remove leaves no trace of the entry; with the last entry the bond goes with everything about it (DBC-32)."""
        with self._database.write() as conn:
            one = self._changeable(conn, row)
            answers.forget(conn, row)
            if repository.remove_entry(conn, one):
                saved.forget(conn, one.bond)
        self._empty_log()

    def move_bond(self, row: str, body: Mapping[str, Any]) -> Shown:
        """Move to Portfolio: the purchase, its goal and its old payouts are stored together, or nothing (FEAT-033).

        The entries of the other brokers go in the same step (DBC-10): their rows by a rule of the database, their kept
        answers here. No website is asked."""
        portfolio, now_ms = self._with_portfolio(), storing.in_ms(storing.now())
        with self._database.write() as conn:
            old = self._changeable(conn, row)
            purchase = portfolio.purchase_of(conn, row, body)
            goal = body.get("goalId")
            if goal is not None and goal != old.values["goal_id"]:
                link(conn, old, goal, now_ms)
            active = repository.active(conn)
            own = next(one for one in active if one.entry == row)
            refuse_company(own, own.broker, [one for one in active if not one.watching])
            others = [one.row for one in repository.watched_of(conn, old.isin) if one.row != row]
            for other in others:
                answers.forget(conn, other)
            portfolio.add_bought(conn, purchase, now_ms)
            repository.log(conn, row, ("moved", None, None, None), now_ms)
            shown = portfolio.shown(conn, row)
        if others:
            self._database.after_commit(self._empty_log, lambda: None)
        return shown

    def link_goal(self, row: str, goal: str) -> Shown:
        """A bought bond without a goal gets one, once (PF-D6)."""
        portfolio, now_ms = self._with_portfolio(), storing.in_ms(storing.now())
        with self._database.write() as conn:
            one = repository.entry(conn, row)
            if one is None or one.watching:
                raise NotFound(NOT_HELD)
            link(conn, one, goal, now_ms)
            return portfolio.shown(conn, row)

    def mark_changes_seen(self, row: str) -> None:
        """The owner opened the Details: "New" goes away at every broker of this bond (FE-D-51)."""
        with self._database.write() as conn:
            news.seen(conn, self._entry(conn, row).isin, storing.in_ms(storing.now()))

    def set_watch_sort(self, sort: str) -> None:
        """The order the owner chose stays after a restart (FE-D-42)."""
        with self._database.write() as conn:
            settings_row.keep_sort(conn, sort)

    def held_page[Page](
        self, query: Mapping[str, Any], choose: Callable[[Sequence[Listed], Counts, str], Page]
    ) -> tuple[HeldPage, Page]:
        """The bought bonds, and from the same moment what `choose` takes of the Watchlist for its numbers."""
        portfolio, today = self._with_portfolio(), saved.today()
        with self._database.read() as conn:
            listed, _, _ = self._listed(conn, today)
            found = portfolio.held_page(conn, query)
            return found, choose(listed, found.page.counts, repository.kept_sort(conn))

    def page[Page: Chosen](
        self, choose: Callable[[Sequence[Listed], Counts | int, str], Page]
    ) -> tuple[Page, list[Watched]]:
        """`choose` gets every watched entry, the numbers of the holdings and the order the owner chose.

        Only the rows it takes are worked out in full, all from one moment."""
        today = saved.today()
        with self._database.read() as conn:
            listed, stored, told = self._listed(conn, today)
            held = self.portfolio.held_counts(conn) if self.portfolio else repository.holdings(conn)
            page = choose(listed, held, repository.kept_sort(conn))
            shown = {one.entry.isin: stored[one.entry.isin] for one in page.rows}
            facts = {
                isin: saved.with_moments(self._facts.of(isin, rows, today), moments)
                for isin, (rows, moments) in shown.items()
            }
            return page, self._in_full(conn, page.rows, facts, told, today)

    def _empty_log(self) -> None:
        storing.attempt(self._database.empty_log)  # the entry is gone: a busy file is no failed Remove

    def _with_portfolio(self) -> PortfolioService:
        if self.portfolio is None:
            raise NotFound(NOT_HELD)
        return self.portfolio

    def _listed(self, conn: Connection, today: dt.date) -> tuple[list[Listed], Mapping[str, Rows], Mapping[str, News]]:
        """Every watched entry, with the stored rows it came from."""
        entries = repository.watched(conn)
        stored, told = self._stored(conn, entries)
        listed = [
            listed_of(one, told[one.isin], today, self._danger.of(one.isin, stored[one.isin][0].ratings, today))
            for one in entries
        ]
        return listed, stored, told

    def _entry(self, conn: Connection, row: str) -> Entry:
        one = repository.entry(conn, row)
        if one is None or not one.watching:
            raise NotFound("This bond is not on the Watchlist.")
        return one

    def _changeable(self, conn: Connection, row: str) -> Entry:
        one = repository.entry(conn, row)
        if one is None:
            raise NotFound("This bond is not on the Watchlist.")
        if not one.watching:
            raise refused("inPortfolio", bondId=row)
        return one

    def _watched(self, conn: Connection, one: Entry) -> Watched:
        stored, told = self._stored(conn, [one])
        (rows, moments), today = stored[one.isin], saved.today()
        listed = listed_of(one, told[one.isin], today, saved.in_danger(rows.ratings, today))
        return self._in_full(conn, [listed], {one.isin: saved.worked_out(rows, moments)}, told, today)[0]

    def _stored(self, conn: Connection, entries: Sequence[Entry]) -> tuple[Mapping[str, Rows], Mapping[str, News]]:
        """Each table is asked once for all bonds, never once for each bond."""
        stored = saved.rows_of(conn, {one.isin for one in entries})
        return stored, news.of_bonds(conn, {isin: moments for isin, (_, moments) in stored.items()})

    def _in_full(
        self,
        conn: Connection,
        rows: Sequence[Listed],
        facts: Mapping[str, SavedFacts],
        told: Mapping[str, News],
        today: dt.date,
    ) -> list[Watched]:
        traded = self._market.of_bonds(conn, facts.keys())
        return [
            worked_out(one, facts[one.entry.isin], traded[one.entry.isin], told[one.entry.isin], today) for one in rows
        ]

    def _refuse_new_name(self, conn: Connection, old: Entry, own: Own) -> None:
        """A changed own name counts when no website gave one; who was of the company before the change stays (DBC-03)."""
        before, name = (name_key(values.get("company_name")) for values in (old.own, own))
        if name in ("", before) or repository.company_of(conn, old.isin)[1]:
            return
        left_out = repository.names_left_out(conn, old.company_key)
        was = Active(old.row, old.isin, old.company_key, before, None, None, "", watching=True, left_out=left_out)
        others = [one for one in repository.active(conn) if one.isin != old.isin and not one.is_of_company(was)]
        refuse_company(replace(was, name=name), None, others)


def link(conn: Connection, one: Entry, goal: str, now_ms: int) -> None:
    """A bond counts for one goal, and only an open goal gets it (DBC-24)."""
    if one.values["goal_id"] is not None:
        raise Conflict("This bond is already linked to a goal.")
    goals.open_goal(conn, goal, saved.today())
    repository.fill_goal(conn, one.row, goal, now_ms)


def etag(one: Entry) -> str:
    return f'"{one.version}"'


def wanted_own(body: Mapping[str, Any], facts: SavedFacts | None, before: Own) -> Own:
    """The own values after the write: those of the request without the ones a website says too, else those already there."""
    if "ownValues" not in body:
        return before
    website = of_website(facts.answer if facts else None)
    return without_the_same(read_own(body["ownValues"], facts.answer.facts.start_on if facts else None), website)


def read_plan(body: Mapping[str, Any]) -> dict[str, Any]:
    """The owner's fields that were sent, by column; null and a text of blanks empty a field."""
    plan: dict[str, Any] = {}
    if "amount" in body:
        amount = body["amount"] and int(body["amount"]["amountMinor"])
        if amount is not None and not 1 <= amount:
            raise ValidationFailed(errors=[("/amount", "is above 0")])
        plan["planned_amount_minor"] = amount
    if "expectedYieldPercent" in body:
        plan["offered_yield_percent"] = scaled(body["expectedYieldPercent"], "/expectedYieldPercent")
    if "qty" in body:
        plan["planned_quantity"] = None if body["qty"] is None else int(body["qty"])
    if "broker" in body:
        plan["broker_name"] = clean_broker(name_of(body["broker"]))
    if "sourceNote" in body:
        plan["source_note"] = note(body["sourceNote"])
    return plan


def note(value: str | None) -> str | None:
    """The note keeps its lines; other control signs count as blanks."""
    lines = (value or "").replace("\r\n", "\n").split("\n")
    return "\n".join(one_line(line) or "" for line in lines).strip() or None
