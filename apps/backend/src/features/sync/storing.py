"""Stores one Fetch in one transaction, after the last website has answered (FEAT-237 §11; NFR-CAP-002)."""

import datetime as dt
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary

from backend.src.features.sync import change_store, limits, lowerings, market_store, repository, steady
from backend.src.features.sync.evidence import INDIA
from backend.src.features.sync.joining import FactChange, Joined, Stored, join
from backend.src.features.sync.names import company_key
from backend.src.features.sync.repository import Run, Snapshot
from backend.src.features.sync.rules import BondFacts, SourceFacts, SourceFailed
from backend.src.shared import logging as log
from backend.src.shared.ids import new_id
from backend.src.shared.jobs import LeaseLost, nothing

if TYPE_CHECKING:
    from backend.src.features.sync.gateways.repeats import Repeats
    from backend.src.shared.db import Connection, Database

JOB = "storeFetch"
SYNC = "refreshIcon"
DAY_FILES = "day files of nse"
DAY_MS = 24 * 60 * 60 * 1000
FILE_BUSY = 5  # SQLITE_BUSY: another connection writes in this moment
STUCK_AFTER, STUCK_SECONDS = 3, 60  # so many clean-ups in a row found the file busy, over more than this time
STUCK_GAP_SECONDS = 600  # after a longer pause nobody knows if the file was free meanwhile: counted anew
Outcome = SourceFacts | SourceFailed | None

_busy_since: "WeakKeyDictionary[Database, tuple[int, float, float]]" = (
    WeakKeyDictionary()
)  # how many in a row, the first, the last


def now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def in_ms(moment: dt.datetime) -> int:
    return int(moment.timestamp() * 1000)


@dataclass(frozen=True)
class Fetched:
    """What the asked websites said about one ISIN, by website code; a late website is a timeout.

    `turn` is asked inside the transaction that stores: a Sync that was given up writes nothing any more.
    `not_asked`: rating agencies nobody could ask, because no website named the company. They are silent for what is
    saved, but they did not fail."""

    isin: str
    started_at: dt.datetime
    outcomes: Mapping[str, Outcome]
    trigger: str = "isinEntry"
    turn: Callable[[], None] = nothing
    not_asked: frozenset[str] = frozenset()

    def failures(self) -> dict[str, SourceFailed]:
        return {code: one for code, one in self.outcomes.items() if isinstance(one, SourceFailed)}

    def silent(self) -> frozenset[str]:
        return self.not_asked | self.failures().keys()

    def silent_for_the_name(self) -> list[str]:
        """In the fixed order. An agency gives no name, so nobody waits for it."""
        return [code for code, one in self.outcomes.items() if code not in steady.RATERS and not answered_name(one)]


def answered_name(said: Outcome) -> bool:
    if isinstance(said, SourceFailed):
        return "company" in said.answered
    return said is None or "company" not in said.unread


class NoLongerWatched(Exception):
    """The last entry was removed while the Sync asked for the bond: nothing about it comes back (DBC-22)."""


def bond_with_only_its_isin(conn: "Connection", isin: str) -> str:
    """For a Save after a failed Fetch (FEAT-021, AF-02): the stored bond, or a new one that was never fetched."""
    now_ms = in_ms(now())
    return repository.bond_id(conn, isin) or repository.add_bond(
        conn, isin, repository.company_of(conn, isin, now_ms)[0], now_ms
    )


class FetchStore:
    def __init__(self, database: "Database") -> None:
        self._database = database

    def keep(self, fetched: Fetched) -> BondFacts:
        """The bond was found: stores the Fetch and answers with what is stored."""
        began = time.monotonic()
        moment = now()
        try:
            answers, snapshots = check(fetched)
            with self._database.write("fetch") as conn:
                joined, rows = self._store(conn, fetched, answers, snapshots, moment)
        except (NoLongerWatched, LeaseLost):
            raise
        except Exception:
            self._try_failed_run(fetched)
            clean_up(self._database, moment, fetched.isin)
            raise
        clean_up(self._database, moment, fetched.isin)
        run = run_of(fetched, moment)
        self._report(run, began, rows)
        return joined.answer

    def keep_run(self, fetched: Fetched, error_code: str | None = None) -> None:
        """Nobody knows the bond, or nobody answered: only the run, and the failures when the bond is stored."""
        began, moment = time.monotonic(), now()
        run = run_of(fetched, moment)
        if error_code:
            run = replace(run, outcome="failed", error_code=error_code)
        with self._database.write("fetch") as conn:
            fetched.turn()
            row = repository.add_run(conn, run)
            bond = repository.bond_id(conn, fetched.isin) if error_code else None
            if bond:
                repository.add_snapshots(conn, row, bond, check(fetched)[1], in_ms(moment))
        clean_up(self._database, moment, fetched.isin)
        self._report(run, began, 0)

    def _store(
        self,
        conn: "Connection",
        fetched: Fetched,
        answers: Sequence[SourceFacts],
        snapshots: Sequence[Snapshot],
        moment: dt.datetime,
    ) -> tuple[Joined, int]:
        now_ms, today = in_ms(moment), moment.astimezone(INDIA).date()
        fetched.turn()
        if fetched.trigger == SYNC and not repository.is_watched(conn, fetched.isin):
            raise NoLongerWatched
        company, name = repository.company_of(conn, fetched.isin, now_ms)
        of_old_app = repository.name_of_old_app(conn, company)
        if late := self._too_late(conn, fetched, now_ms):
            repository.add_run(conn, run_of(fetched, moment))
            return join(steady.with_own_name_giver(late, of_old_app=of_old_app), (), today, now_ms), 0
        stored = repository.read_bond(conn, fetched.isin)
        known = stored or Stored(SourceFacts("stored", fetched.isin), {})
        known = replace(known, facts=replace(known.facts, company=name), failed=fetched.silent())
        known = steady.with_own_name_giver(known, of_old_app=of_old_app)
        silent, order, left_out = fetched.silent_for_the_name(), list(fetched.outcomes), []
        while giver := steady.name_giver(known, silent, order, answers, of_old_app=of_old_app):
            if company_key(giver.company) == company_key(name):
                break
            if repository.name_company(conn, company, giver.company or ""):
                repository.clear_name_giver(conn, company)
                name = giver.company
                break
            left_out.append(giver)
            answers = [without_name(one, company_key(giver.company)) for one in answers]
        known, answers = steady.with_only_this_name(known, name, silent, order, answers)
        bond = repository.bond_id(conn, fetched.isin) or repository.add_bond(conn, fetched.isin, company, now_ms)
        before = join(known, (), today, now_ms).answer
        joined = join(known, answers, today, now_ms)
        repository.update_bond(conn, bond, joined, now_ms)
        repository.store_ratings(conn, bond, joined.heard)
        lowerings.renew(conn, bond, joined.answer.story, now_ms)
        run = repository.add_run(conn, run_of(fetched, moment))
        repository.add_snapshots(conn, run, bond, snapshots, now_ms)
        rows = change_store.add_changes(conn, bond, (*joined.changes, *new_rating(before, joined.answer)), now_ms)
        if joined.facts.company is None:
            rows += keep_left_out(conn, company, bond, left_out, now_ms)
        return joined, rows

    def _too_late(self, conn: "Connection", fetched: Fetched, now_ms: int) -> Stored | None:
        """The stored bond when a Fetch that began after this one is stored: older facts never go over newer ones."""
        bond = repository.bond_id(conn, fetched.isin)
        if bond and repository.has_newer_fetch(conn, bond, in_ms(fetched.started_at), now_ms):
            return repository.read_bond(conn, fetched.isin)
        return None

    def _try_failed_run(self, fetched: Fetched) -> None:
        run = replace(run_of(fetched, now()), outcome="failed", error_code="internalError", error_detail=None)
        try:
            with self._database.write("none") as conn:
                repository.add_run(conn, run)
        except Exception as fault:  # noqa: BLE001 - the first fault goes on to the owner, this one only to the log
            failed(fault)

    def _report(self, run: Run, began: float, rows: int) -> None:
        log.event(
            "job_finished",
            jobId=new_id(run.started_at),
            jobType=JOB,
            durationMs=int((time.monotonic() - began) * 1000),
            counts={run.outcome: 1, "websites": run.ok, "websitesFailed": run.failed, "historyRows": rows},
        )


def new_rating(before: BondFacts, after: BondFacts) -> tuple[FactChange, ...]:
    """The grade in the box Rating before and now; without a grade on one side it is no change (FE-D-51)."""
    old, new, source = before.rating, after.rating, after.given_by.get("rating")
    if not (old and new and source and old.grade and new.grade) or old.grade == new.grade:
        return ()
    return (FactChange("credit_rating", old.grade, new.grade, source),)


def keep_left_out(conn: "Connection", company: str, bond: str, answers: Sequence[SourceFacts], now_ms: int) -> int:
    """A name left out by rule B1 stays in the history of the bond while its company has none: the raw answers live
    only a day, and without the name a Save could not be sure of the company rule (FEAT-011)."""
    known = {company_key(one) for one in repository.names_left_out(conn, company)}
    new = [one for one in answers if company_key(one.company) not in known]
    if not new:
        return 0
    changes = [FactChange("company", None, one.company, one.source) for one in new]
    return sum(change_store.add_changes(conn, bond, [one], now_ms + place) for place, one in enumerate(changes))


def without_name(answer: SourceFacts, taken: str) -> SourceFacts:
    """The answer without its company name when that name belongs to another active company (B1)."""
    if answer.company is None or company_key(answer.company) != taken:
        return answer
    log.event("data_rejected", source=answer.source, field="company", rule="B1")
    return replace(answer, company=None)


def check(fetched: Fetched) -> tuple[list[SourceFacts], list[Snapshot]]:
    """The answers inside the limits of the tables, and one row for each asked website."""
    answers, snapshots = [], []
    for code, said in fetched.outcomes.items():
        if isinstance(said, SourceFailed):
            kind = "timeout" if said.kind == "timeout" else "error"
            snapshots.append(Snapshot(code, kind, error=f"{code}: {said.kind}"))
        elif said is None or said.isin != fetched.isin:
            snapshots.append(Snapshot(code, "notFound"))
        else:
            facts, refused = limits.checked(said)
            for one in refused:
                log.event("data_rejected", source=one.source, field=one.field, rule=one.rule)
            answers.append(facts)
            snapshots.append(Snapshot(code, "ok", facts))
    return answers, snapshots


def run_of(fetched: Fetched, moment: dt.datetime) -> Run:
    failures = fetched.failures()
    ok = sum(1 for one in fetched.outcomes.values() if isinstance(one, SourceFacts) and one.isin == fetched.isin)
    detail = ", ".join(f"{code}: {one.kind}" for code, one in failures.items())[:500]
    return Run(
        in_ms(fetched.started_at),
        in_ms(moment),
        fetched.trigger,
        "partial" if failures else "succeeded",
        ok,
        len(failures),
        error_detail=detail or None,
    )


def repeats_left(database: "Database") -> "dict[str, Repeats]":
    """The reserve of each website outlives a new start of the app: Android closes it often. After a repeat a new start
    has nothing left, until the calls of one running app have earned the whole reserve.

    NSE has one note for two callers. It belongs to the day files, so the pages of NSE always start with nothing left."""
    from backend.src.features.sync.gateways.repeats import Repeats  # brings the web client, too slow for the start

    with database.read() as conn:
        noted = market_store.asked_again(conn)
    left = {code: Repeats(used, partial(note_repeats, database, code)) for code, used in noted.items()}
    return left | {market_store.SOURCE: Repeats(used=True), DAY_FILES: left[market_store.SOURCE]}


def note_repeats(database: "Database", code: str, used: bool) -> bool:
    """False: the phone could not keep it, so the website is not asked again."""
    try:
        with database.write("fetch") as conn:
            market_store.note_repeats(conn, code, in_ms(now()), used=used)
    except Exception as fault:  # noqa: BLE001 - a full phone or a busy file costs a repeat and never the Fetch
        failed(fault)
        return False
    return True


def clean_up(database: "Database", moment: dt.datetime, keep: str | None = None) -> None:
    """Deletes the raw answers of earlier days and each bond only looked up more than 24 hours ago, not `keep`.

    Each step alone, and after a fault each bond: it goes to the log, never to the Fetch or the start; the next call tries again.
    It does not wait for a save, so a busy file is no fault: one quiet line for the whole clean-up.
    A file that stays busy is one: no save takes a minute, so a lock was forgotten."""
    busy: list[Exception] = []
    midnight = moment.astimezone(INDIA).replace(hour=0, minute=0, second=0, microsecond=0)
    gone = attempt(lambda: clear_snapshots(database, in_ms(midnight)), busy)
    gone += attempt(lambda: drop_unused_bonds(database, in_ms(moment) - DAY_MS, keep, busy), busy)
    if gone:
        attempt(database.empty_log, busy)
    if not busy:
        _busy_since.pop(database, None)
    elif stays_busy(database):
        failed(busy[-1])
    else:
        log.event("job_postponed", jobType=JOB)


def stays_busy(database: "Database") -> bool:
    """Counts this busy clean-up. Many at once are a Sync, and those far apart are chance: only all three limits tell."""
    moment = steady_seconds()
    times, first, last = _busy_since.get(database, (0, moment, moment))
    if moment - last > STUCK_GAP_SECONDS:
        times, first = 0, moment
    _busy_since[database] = times + 1, first, moment
    return times + 1 >= STUCK_AFTER and moment - first > STUCK_SECONDS


def steady_seconds() -> float:
    """A clock that nobody sets, and that goes on while the phone sleeps: time.monotonic stands still then."""
    return time.clock_gettime(getattr(time, "CLOCK_BOOTTIME", time.CLOCK_MONOTONIC))


def attempt(step: Callable[[], int], busy: list[Exception] | None = None) -> int:
    """How many rows or bonds a step deleted; nothing when it failed.

    With `busy` a busy file goes into that list and not to the log as a fault. Only its own number counts, never the words."""
    try:
        return step()
    except Exception as fault:  # noqa: BLE001 - the Fetch is stored and the engine starts, whatever happens here
        if busy is not None and getattr(fault, "sqlite_errorcode", None) == FILE_BUSY:
            busy.append(fault)
        else:
            failed(fault)
        return 0


def clear_snapshots(database: "Database", before_ms: int) -> int:
    with database.write("none") as conn:
        return repository.clear_snapshots(conn, before_ms)


def drop_unused_bonds(
    database: "Database", before_ms: int, keep: str | None, busy: list[Exception] | None = None
) -> int:
    """All in one transaction, which is four times faster than one for each. After a fault they go one by one.

    When the file is busy then, nobody meets that fault again in this clean-up, so it goes to the log here."""
    bonds: list[str] = []
    late: list[Exception] = []
    try:
        with database.write("none") as conn:
            bonds = repository.unused_bonds(conn, before_ms, keep)
            return sum(repository.drop_bond(conn, bond) for bond in bonds)
    except Exception as fault:
        if not bonds:
            raise
        first = fault
    gone = sum(attempt(partial(drop_alone, database, bond, before_ms, keep), late) for bond in bonds)
    if late:
        failed(first)
        if busy is not None:
            busy += late
    return gone


def drop_alone(database: "Database", bond: str, before_ms: int, keep: str | None) -> int:
    """One bond in its own transaction: with a fault it stays whole, and the others go on.

    A Fetch can have renewed it since the list was read, so the list is asked again inside."""
    with database.write("none") as conn:
        return int(bond in repository.unused_bonds(conn, before_ms, keep) and repository.drop_bond(conn, bond))


def failed(fault: Exception) -> None:
    log.event("job_failed", jobType=JOB, code="internalError", **log.error_fields(fault))
