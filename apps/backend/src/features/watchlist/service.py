import datetime as dt
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Protocol

from backend.src.features.sync import news, saved, storing
from backend.src.features.sync.joining import Moments, Stored
from backend.src.features.sync.kept import Kept
from backend.src.features.sync.liquidity import Liquidity
from backend.src.features.sync.market import Market
from backend.src.features.sync.names import name_key
from backend.src.features.sync.news import News
from backend.src.features.sync.payouts import PayoutPlan, time_left
from backend.src.features.sync.round import SyncRound, SyncState
from backend.src.features.sync.rules import BondFacts
from backend.src.features.sync.saved import SavedFacts
from backend.src.features.watchlist import repository, rules
from backend.src.features.watchlist.needed import missing
from backend.src.features.watchlist.own_values import (
    NO_END,
    Own,
    for_payouts,
    of_website,
    one_line,
    rating_of,
    read_own,
    scaled,
    typed_payouts,
    without_the_same,
)
from backend.src.features.watchlist.repository import Entry
from backend.src.features.watchlist.rules import Active, Risk
from backend.src.shared.brokers import broker_key, clean_broker
from backend.src.shared.db import Connection, Database
from backend.src.shared.errors import AppError, NoInternet, NotFound, PreconditionFailed, Refused, ValidationFailed

Rows = tuple[Stored, Moments]
WORDS = {
    "alreadyWatched": "This bond is already on the Watchlist at this broker.",
    "companyWatched": "Another bond of this company is on the Watchlist.",
    "companyBought": "A bond of this company is in the Portfolio.",
    "bondEnded": "This bond already ended.",
    "detailsMissing": "A detail that every saved bond needs is missing.",
    "riskNotConfirmed": "The owner has not confirmed the risk of this bond.",
    "inPortfolio": "This bond is in the Portfolio. Its values can no longer be changed.",
}
REFUSAL = dict.fromkeys(
    (
        "bondId",
        "isin",
        "company",
        "broker",
        "endedOn",
        "risk",
        "waitSeconds",
        "rating",
        "unrated",
        "agency",
        "agencyName",
        "noEndDate",
    )
)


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


@dataclass(frozen=True)
class Listed:
    """An entry with what the order, the filters and the counts of the list need of every bond."""

    entry: Entry
    status: rules.Status
    days: int | None
    time_left: tuple[int, int] | None
    fresh: bool


class Chosen(Protocol):
    @property
    def rows(self) -> Sequence[Listed]: ...


@dataclass(frozen=True)
class Watched:
    """An entry with all that is worked out when it is read."""

    entry: Entry
    facts: SavedFacts | None
    status: rules.Status
    days: int | None
    payouts: PayoutPlan = field(default_factory=PayoutPlan)
    liquidity: Liquidity = field(default_factory=Liquidity)
    news: News = field(default_factory=News)

    @property
    def missing(self) -> list[str]:
        entry = self.entry
        return missing(self.facts.answer if self.facts else None, entry.own, entry.values["offered_yield_percent"])


class WatchlistService:
    def __init__(
        self, database: Database, look_up: Callable[[str], BondFacts | None], rounds: SyncRound, market: Market
    ) -> None:
        self._database = database
        self._look_up = look_up
        self._rounds = rounds
        self._market = market
        self._danger = Kept(saved.in_danger)
        self._facts = Kept(saved.answer_for_list)

    def lookup_isin(self, isin: str) -> Lookup:
        found = self._ask(isin)
        fetched_at = dt.datetime.now(dt.UTC)
        with self._database.read() as conn:
            traded = self._market.of_bond(conn, isin)
            if found is None:
                return Lookup(isin, liquidity=traded)
            duplicate, broker = repository.saved_entry(conn, isin)
            others = repository.watched_of(conn, isin)
        return Lookup(isin, found, duplicate, broker, fetched_at, others[0].own if others else {}, liquidity=traded)

    def _ask(self, isin: str) -> BondFacts | None:
        """The websites first; a Fetch also starts the reading of the trading days, or joins the one that runs."""
        try:
            found = self._look_up(isin)
        except NoInternet:
            raise
        except AppError:
            self._market.start()
            raise
        self._market.start()
        return found

    def liquidity(self, isin: str) -> Liquidity:
        with self._database.read() as conn:
            return self._market.of_bond(conn, isin)

    def watch_months(self, query: Mapping[str, Any]) -> PayoutPlan:
        """The payouts of the open form: the values typed there, else the stored facts of the websites."""
        typed = typed_payouts(query)
        with self._database.read() as conn:
            facts = saved.read(conn, query["isin"])
        return saved.payouts(facts.answer if facts else None, typed)

    def refresh_watchlist(self) -> SyncState:
        return self._rounds.start()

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
            website = of_website(facts.answer if facts else None)
            own = wanted_own(body, facts, others[0].own if others else {})
            company, name = repository.company_of(conn, isin)
            left_out = frozenset() if name else repository.names_left_out(conn, company)
            name = name or name_key(own.get("company_name"))  # counts only when no website name is stored (DBC-03)
            new = Active("", isin, company, name, None, None, "", watching=True, left_out=left_out)
            self._refuse_company(new, plan.get("broker_name"), repository.active(conn))
            refuse_ended(facts, own)
            refuse_missing(facts, own, plan.get("offered_yield_percent"))
            refuse_risk(facts, own, body.get("confirmedRisk"))
            bond = saved.make_bond(conn, isin)
            row = repository.add_entry(conn, bond, plan, now_ms)
            for one in repository.watched_of(conn, isin):
                repository.change_own(conn, one, own, website, now_ms)
            saved.warn(conn, bond, facts)
            return self._watched(conn, self._entry(conn, row))

    def update_bond(self, row: str, body: Mapping[str, Any], version: str | None) -> Watched:
        plan, now_ms = read_plan(body), storing.in_ms(storing.now())
        with self._database.write() as conn:
            old = self._changeable(conn, row)
            if version not in (None, "*", etag(old)):
                raise PreconditionFailed
            if "broker_name" in plan:
                new = Active(row, old.isin, old.company_key, "", None, None, "", watching=True)
                twins = [one for one in repository.active(conn) if one.isin == old.isin and one.watching]
                self._refuse_company(new, plan["broker_name"], twins)
            facts = saved.read(conn, old.isin)
            website = of_website(facts.answer if facts else None)
            own = wanted_own(body, facts, old.own)
            self._refuse_new_name(conn, old, own)
            refuse_missing(facts, own, plan.get("offered_yield_percent", old.values["offered_yield_percent"]))
            repository.change_plan(conn, old, plan, now_ms)
            if "ownValues" in body:
                for one in repository.watched_of(conn, old.isin):
                    repository.change_own(conn, one, own, website, now_ms)
            return self._watched(conn, self._entry(conn, row))

    def delete_watch_bond(self, row: str) -> None:
        """Remove leaves no trace of the entry; with the last entry the bond goes with everything about it (DBC-32)."""
        with self._database.write() as conn:
            one = self._changeable(conn, row)
            if repository.remove_entry(conn, one):
                saved.forget(conn, one.bond)
        storing.attempt(self._database.empty_log)  # the entry is gone: a busy file is no failed Remove

    def mark_changes_seen(self, row: str) -> None:
        """The owner opened the Details: "New" goes away at every broker of this bond (FE-D-51)."""
        with self._database.write() as conn:
            news.seen(conn, self._entry(conn, row).isin, storing.in_ms(storing.now()))

    def set_watch_sort(self, sort: str) -> None:
        """The order the owner chose stays after a restart (FE-D-42)."""
        with self._database.write() as conn:
            repository.keep_sort(conn, sort)

    def page[Page: Chosen](self, choose: Callable[[Sequence[Listed], int, str], Page]) -> tuple[Page, list[Watched]]:
        """`choose` gets every watched entry, the number of holdings and the order the owner chose.

        Only the rows it takes are worked out in full, all from one moment."""
        today = saved.today()
        with self._database.read() as conn:
            entries = repository.watched(conn)
            stored, told = self._stored(conn, entries)
            listed = [
                listed_of(one, told[one.isin], today, self._danger.of(one.isin, stored[one.isin][0].ratings, today))
                for one in entries
            ]
            page = choose(listed, repository.holdings(conn), repository.kept_sort(conn))
            shown = {one.entry.isin: stored[one.entry.isin] for one in page.rows}
            facts = {
                isin: saved.with_moments(self._facts.of(isin, rows, today), moments)
                for isin, (rows, moments) in shown.items()
            }
            return page, self._in_full(conn, page.rows, facts, told, today)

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
        self._refuse_company(replace(was, name=name), None, others)

    def _refuse_company(self, new: Active, broker: str | None, active: Sequence[Active]) -> None:
        wish = replace(new, broker=broker, broker_key=broker_key(broker))
        found = rules.in_the_way(wish, active)
        if found:
            reason, one = found
            raise refused(reason, bondId=one.entry, isin=one.isin, company=one.shown_name, broker=one.broker)


def listed_of(one: Entry, told: News, today: dt.date, in_danger: bool) -> Listed:
    ending = one.maturity_on
    days = rules.days_to(ending, today)
    left = time_left(ending, today) if ending and ending >= today else None
    return Listed(one, rules.status_of(days, in_danger=in_danger), days, left, told.fresh)


def worked_out(one: Listed, facts: SavedFacts, traded: Liquidity, told: News, today: dt.date) -> Watched:
    plan = saved.payouts(facts.answer, for_payouts(one.entry.own), today)
    return Watched(one.entry, facts, one.status, one.days, plan, traded, told)


def best_yield(one: Entry) -> tuple[bool, int, str, str]:
    """The best expected yield first, without a yield last, then the name of the broker."""
    offered = one.values["offered_yield_percent"]
    return offered is None, -(offered or 0), (one.values["broker_name"] or "").casefold(), one.row


def etag(one: Entry) -> str:
    return f'"{one.version}"'


def refused(reason: str, **known: object) -> Refused:
    return Refused({"reason": reason, **REFUSAL, "missing": [], **known}, WORDS[reason])


def refuse_ended(facts: SavedFacts | None, own: Own) -> None:
    """The maturity date that counts: the own one, else the website's (FEAT-021)."""
    website = facts and facts.answer.facts.maturity_on
    ending = own.get("maturity_on", website and website.isoformat())
    if ending and ending != NO_END and ending < saved.today().isoformat():
        raise refused("bondEnded", endedOn=ending)


def refuse_missing(facts: SavedFacts | None, own: Own, offered_yield: int | None) -> None:
    """Every box of the groups A, B and C is full, or nothing is saved (FEAT-246)."""
    if empty := missing(facts.answer if facts else None, own, offered_yield):
        raise refused("detailsMissing", missing=empty)


def refuse_risk(facts: SavedFacts | None, own: Own, confirmed: str | None) -> None:
    answer = facts.answer if facts else None
    endless = NO_END in (own.get("maturity_on"), of_website(answer).get("maturity_on"))
    risk: Risk = rules.risk_of(answer, rating_of(own), endless)
    if rules.is_confirmed(risk, confirmed):
        return
    raise refused(
        "riskNotConfirmed",
        company=own.get("company_name") or (answer and answer.facts.company),
        risk=risk.level,
        waitSeconds=rules.WAIT_S[risk.level],
        rating=risk.grade,
        unrated=risk.unrated,
        agency=risk.agency,
        agencyName=risk.name,
        noEndDate=risk.no_end_date,
    )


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
        plan["broker_name"] = clean_broker(one_line(body["broker"]))
    if "sourceNote" in body:
        plan["source_note"] = note(body["sourceNote"])
    return plan


def note(value: str | None) -> str | None:
    """The note keeps its lines; other control signs count as blanks."""
    lines = (value or "").replace("\r\n", "\n").split("\n")
    return "\n".join(one_line(line) or "" for line in lines).strip() or None
