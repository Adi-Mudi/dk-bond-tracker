"""The goals: one public function for each operation, and the two doors `open_goal` and `short` for the features above.

Each door runs inside the caller's transaction and gets today from it."""

import datetime as dt
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from backend.src.features.goals import repository, rules
from backend.src.shared.db import Connection, Database, RowRefused
from backend.src.shared.errors import Conflict, NotFound, PreconditionFailed, RuleViolated, ValidationFailed
from backend.src.shared.ids import new_id
from backend.src.shared.texts import typed

INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))  # the one of sync/evidence.py; this feature may not import sync
LIMIT = 100
LAST: dict[repository.Status, int] = {"active": 0, "achieved": 1, "archived": 2}


@dataclass(frozen=True)
class Short:
    """A goal on the page of a bond. `health` is empty for an archived goal."""

    row: str
    name: str
    saved_minor: int
    status: repository.Status
    health: rules.Health | None


@dataclass(frozen=True)
class Shown:
    """A stored goal with what its bonds have brought. `status` is the one that counts today."""

    goal: repository.Goal
    progress: rules.Progress
    status: repository.Status

    @property
    def missed(self) -> int | None:
        """A completed or archived goal asks for nothing any more, so it has no missed months."""
        return len(self.progress.missed) if self.status == "active" else None


@dataclass(frozen=True)
class GoalPage:
    rows: Sequence[Shown]
    cursor: str | None
    counts: Mapping[repository.Status, int]


@dataclass(frozen=True)
class LinkedBond:
    row: str
    isin: str
    company: str | None
    coupon_percent: int | None
    interest_minor: int


@dataclass(frozen=True)
class GoalDetail:
    shown: Shown
    bonds: Sequence[LinkedBond]


class GoalsService:
    def __init__(self, database: Database, now: Callable[[], dt.datetime]) -> None:
        self._database = database
        self._now = now

    def get_goals(self, sort: str = "status", cursor: str | None = None, limit: int = LIMIT) -> GoalPage:
        """Open goals first, then the completed, then the archived ones. The cursor is the last goal that was shown."""
        with self._database.read() as conn:
            rows = self._shown(conn, repository.goals(conn))
        rows.sort(key=by_name if sort == "name" else by_end)
        start = 0
        if cursor is not None:
            known = [one.goal.row for one in rows]
            if cursor not in known:
                raise ValidationFailed(errors=[("query:cursor", "is no cursor of this list")])
            start = known.index(cursor) + 1
        page = rows[start : start + limit]
        more = page[-1].goal.row if start + limit < len(rows) else None
        return GoalPage(page, more, Counter(one.status for one in rows))

    def get_goal_detail(self, row: str) -> GoalDetail:
        with self._database.read() as conn:
            one = known(conn, row)
            money = repository.money_of_goals(conn, [row])[row]
        bonds = linked(money)
        shown = shown_of(one, bonds, today_of(self._now()))
        return GoalDetail(shown, [bond_of(*pair) for pair in zip(money.bought, bonds, strict=True)])

    def create_goal(self, body: Mapping[str, Any]) -> Shown:
        sent, now = read_goal(body), self._now()
        row = new_id(in_ms(now))
        with self._database.write() as conn:
            check(conn, rules.Goal(**sent, made_on=today_of(now)))
            store(lambda: repository.add(conn, {"id": row, "goal_status": "active", **columns(sent, None)}, in_ms(now)))
            return self._again(conn, row)

    def update_goal(self, row: str, body: Mapping[str, Any], version: str | None) -> Shown:
        """Without a version the newest state is changed: nobody else writes inside this transaction."""
        sent, now = read_goal(body), self._now()
        with self._database.write() as conn:
            one = known(conn, row)
            if version is not None and version != etag(one):
                raise PreconditionFailed
            old = for_rules(one)
            new = replace(old, **sent)
            check(conn, new, one)
            values = {name: getattr(new, name) for name in ("name", "start_on", "end_on", "monthly_minor")}
            store(lambda: repository.change(conn, one, columns(values, one.note), in_ms(now)))
            return self._again(conn, row)

    def archive_goal(self, row: str) -> Shown:
        return self._set_status(row, "archived")

    def restore_goal(self, row: str) -> Shown:
        """The way back of an archived goal; its state is worked out new."""
        return self._set_status(row, "active")

    def _set_status(self, row: str, status: repository.Status) -> Shown:
        with self._database.write() as conn:
            one = known(conn, row)
            if (one.status == "archived") != (status == "archived"):
                repository.set_status(conn, one, status, in_ms(self._now()))
            return self._again(conn, row)

    def _again(self, conn: Connection, row: str) -> Shown:
        """The goal as it is stored after the write."""
        return self._shown(conn, [known(conn, row)])[0]

    def _shown(self, conn: Connection, found: Sequence[repository.Goal]) -> list[Shown]:
        money, today = repository.money_of_goals(conn, [one.row for one in found]), today_of(self._now())
        return [shown_of(one, linked(money[one.row]), today) for one in found]


def open_goal(conn: Connection, row: str, today: dt.date) -> repository.Goal:
    """The goal when it may get a bond; an archived or a completed one may not."""
    one = known(conn, row)
    if progress(conn, one, today).status != "active":
        raise RuleViolated("This goal is not open any more.", errors=[("/goalId", "must be an open goal")])
    return one


def short(conn: Connection, row: str, today: dt.date) -> Short:
    found = progress(conn, known(conn, row), today)
    return Short(row, found.goal.name, found.progress.saved_minor, found.status, found.progress.health)


def known(conn: Connection, row: str) -> repository.Goal:
    found = repository.goal(conn, row)
    if found is None:
        raise NotFound("No goal with this id exists.")
    return found


def progress(conn: Connection, one: repository.Goal, today: dt.date) -> Shown:
    return shown_of(one, linked(repository.money_of_goals(conn, [one.row])[one.row]), today)


def shown_of(one: repository.Goal, bonds: Sequence[rules.Linked], today: dt.date) -> Shown:
    """A goal is completed by itself as soon as its amount is reached; that is never stored."""
    found = rules.progress_of(for_rules(one), bonds, today)
    done = one.status == "active" and found.health == "achieved"
    return Shown(one, found, "achieved" if done else one.status)


def for_rules(one: repository.Goal) -> rules.Goal:
    made_on = dt.datetime.fromtimestamp(one.created_at / 1000, INDIA).date()
    return rules.Goal(one.name, one.start_on, one.end_on, one.monthly, made_on, one.status == "archived")


def linked(money: repository.Money) -> list[rules.Linked]:
    """Each bond with its own payments. An early exit has no amounts, only its proceeds."""
    paid: dict[str, list[rules.Paid]] = defaultdict(list)
    for one in money.paid:
        amount = one.received or one.proceeds or 0
        paid[one.holding].append(rules.Paid(one.month, one.kind, amount, one.principal or 0))
    return [rules.Linked(one.purchase_on, one.invested, tuple(paid[one.holding])) for one in money.bought]


def bond_of(one: repository.Bought, bond: rules.Linked) -> LinkedBond:
    interest = sum(rules.interest_of(paid, bond.invested_minor) for paid in bond.paid)
    return LinkedBond(one.holding, one.isin, one.company_name, one.coupon_percent, interest)


def check(conn: Connection, new: rules.Goal, old: repository.Goal | None = None) -> None:
    """Refuses wrong values, and the name and months of another goal.

    Two goals of the old app that are the same but for capital letters stay, and each can still be changed."""
    if wrong := rules.slips(new):
        raise RuleViolated(errors=wrong)
    for one in repository.goals(conn):
        if old is not None and (one.row == old.row or rules.same_name(for_rules(one), for_rules(old))):
            continue
        if rules.same_name(for_rules(one), new):
            raise same_goal()


def store(write: Callable[[], object]) -> None:
    """The database refuses the same name with the same days too."""
    try:
        write()
    except RowRefused:
        raise same_goal() from None


def same_goal() -> Conflict:
    return Conflict("You already have this goal.", errors=[("/name", "another goal has this name and these months")])


def read_goal(body: Mapping[str, Any]) -> dict[str, Any]:
    """The values that were sent, by the names of the rules."""
    sent: dict[str, Any] = {}
    wrong = []
    if "name" in body:
        sent["name"] = typed(body["name"])
    if "monthlyAmount" in body:
        sent["monthly_minor"] = int(body["monthlyAmount"]["amountMinor"])
    for field, name in (("startDate", "start_on"), ("endDate", "end_on")):
        if field in body:
            try:
                sent[name] = dt.date.fromisoformat(body[field])
            except ValueError:
                wrong.append((f"/{field}", "is no day of the calendar"))
    if wrong:
        raise ValidationFailed(errors=wrong)
    return sent


def columns(values: Mapping[str, Any], note: str | None) -> dict[str, object]:
    return {
        "goal_name": values["name"],
        "monthly_amount_minor": values["monthly_minor"],
        "start_on": values["start_on"].isoformat(),
        "end_on": values["end_on"].isoformat(),
        "note": note,
    }


def by_end(one: Shown) -> tuple[int, int]:
    return LAST[one.status], rules.month_count(one.goal.end_on)


def by_name(one: Shown) -> tuple[int, str]:
    return LAST[one.status], one.goal.name.casefold()


def etag(one: repository.Goal) -> str:
    return f'"{one.version}"'


def today_of(now: dt.datetime) -> dt.date:
    return now.astimezone(INDIA).date()


def in_ms(moment: dt.datetime) -> int:
    return int(moment.timestamp() * 1000)
