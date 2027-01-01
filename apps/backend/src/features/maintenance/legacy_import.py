"""The old app's data comes over once, before the migrations (FEAT-236 FR-003…FR-012; design/db/operations/legacy-import.json).

Order of a start (legacy import §2): a left-over bonds.new.db is deleted; bonds.new.db is made with the schema; every old
row is copied in one transaction; the counts and the paise totals are checked before COMMIT; bonds.db becomes
legacy-bonds.db and bonds.new.db becomes bonds.db; the old Google keys are removed with secure delete. A start that was
killed at any point finishes the work at the next start. The old file is opened read-only until the import is committed.
`after_step` is called after each step, so a test can stop the start there (TC-15)."""

import datetime as dt
import os
from collections.abc import Callable
from pathlib import Path

from backend.src.features.goals import old_app as goals
from backend.src.features.maintenance import old_file, repository, rules
from backend.src.features.maintenance.legacy_check import HELD, CheckFailed, Left, check
from backend.src.features.portfolio import old_app as holdings
from backend.src.features.sync import old_app as bonds
from backend.src.features.watchlist import old_app as entries
from backend.src.shared.db import Connection, DatabaseFault, RowRefused, alert_rows, settings_row
from backend.src.shared.ids import new_id
from backend.src.shared.texts import CAME_IN, COMPLETE, raw_name, text

STAY = "Not brought over from the old app"
NO_PRINCIPAL = "From the old app; the principal was not recorded there"


CLOCK: dict[str, tuple[dt.date, int]] = {}  # the start's injected clock: run() sets it, copy_rows() reads it


def after_step(name: str) -> None:
    """A test hook (TC-15, TC-16); the app does nothing here."""


class Copy:
    """One import: the old file read-only, the new file inside one open transaction."""

    def __init__(self, old: Connection, new: Connection, today: dt.date, now_ms: int) -> None:
        self.old, self.new, self.today, self.now = old, new, today.isoformat(), now_ms
        self.left: list[Left] = []
        self.goals: dict[object, str] = {}
        self.facts = {r["isin"]: r for r in old_file.facts(old)}
        self.paid: dict[object, list[dict[str, object]]] = {}
        self.bad: dict[object, str] = {}  # a bond with a paid row that cannot be read stays, with the reason
        for p in old_file.paid(old):
            state = rules.payment_state(p["amount"], p["month"])
            if state == "unreadable":
                self.bad.setdefault(p["bond_id"], f'a paid payment of the month "{p["month"]}" cannot be read')
            if state:
                self.paid.setdefault(p["bond_id"], []).append(p)

    def finished(self, bond: dict[str, object]) -> bool:
        """The old app's own rule 'Matured' (legacy/src/engine.py derive_health), its end-date part."""
        end = rules.day(bond["end_date"]) or rules.day(bond["maturity_date"])
        return bool(end) and str(end) <= self.today

    def goal(self, g: dict[str, object]) -> None:
        start, end = rules.day(g["start_date"]), rules.day(g["target_end_date"])
        name = str(g["name"] or "").strip()
        why = rules.goal_problem(g, name, start, end)
        if why:
            self.left.append(("goal", g["name"] or g["id"], why))
            return
        try:
            gid = goals.add_goal(
                self.new,
                {
                    "goal_name": name,
                    "monthly_amount_minor": rules.paise(g["monthly_amount"]),
                    "start_on": start,
                    "end_on": end,
                    "note": g["note"],
                    "goal_status": "archived" if g["status"] == "archived" else "active",
                },
                self.now,
            )
        except RowRefused as e:
            self.left.append(("goal", g["name"] or g["id"], rules.refused(e)))
            return
        self.goals[g["id"]] = gid

    def pick(self, isin: str, bond: dict[str, object], fact: str, own: str | None) -> object:
        """A value of the old app's bond_master when it has one, else the bond's own."""
        f = self.facts.get(isin)
        if f is not None and f.get(fact) not in (None, ""):
            return f[fact]
        return bond[own] if own else None

    def instrument(self, isin: str, bond: dict[str, object]) -> str:
        company = bonds.company_of(self.new, isin, self.pick(isin, bond, "company", "company"), self.now)
        found = bonds.known_bond(self.new, isin)
        if found:
            return found
        face = self.pick(isin, bond, "face_value", "face_value")
        for value, name in ((face, "face value"), (self.pick(isin, bond, "coupon", "coupon_pct"), "coupon")):
            problem = rules.number_problem(value, name)
            if problem:
                raise ValueError(problem)
        maturity = rules.day(self.pick(isin, bond, "maturity", "maturity_date")) or rules.day(bond["maturity_date"])
        values = {
            "isin": isin,
            "issuer_company_id": company,
            "bond_name": bond["name"],
            "issuer_type": self.pick(isin, bond, "issuer_type", "issuer_type"),
            "is_secured": self.pick(isin, bond, "secured", "secured"),
            "face_value_minor": None if face is None else rules.paise(face),
            "coupon_percent": rules.percent(self.pick(isin, bond, "coupon", "coupon_pct")),
            "payout_cycle": self.pick(isin, bond, "payout_cycle", "payout_cycle"),
            "maturity_on": maturity,  # an unreadable bond_master date falls back to the bond's own (Kimi S1013R2)
            "listing_status": self.pick(isin, bond, "listing_status", "listing_status"),
        }
        iid = bonds.add_bond(self.new, values, self.now)
        self.rating(iid, isin, bond)
        return iid

    def rating(self, iid: str, isin: str, bond: dict[str, object]) -> None:
        """A rating of the old app has no website and no day (FEAT-237); an unknown grade is kept as text only."""
        sent = text(self.pick(isin, bond, "rating", "rating"))
        if sent:
            written = self.pick(isin, bond, "rating_agency", "rating_agency")
            who = rules.agency(written) or "other"
            name = raw_name(written) if who == "other" else None
            bonds.add_rating(self.new, iid, (who, name), sent, self.now)

    def position(self, iid: str, bond: dict[str, object], full: bool) -> str:
        amount = bond["amount"]
        plan = (
            bond["watch_investment"]
            if rules.given(bond["watch_investment"])
            else amount
            if rules.given(amount)
            else None
        )
        limit = repository.company_limit(self.new)
        over = rules.paise(amount) if full and rules.paise(amount) > limit else None
        values = {
            "bond_instrument_id": iid,
            "goal_id": self.goals.get(bond["goal_id"]),
            "broker_name": bond["broker"],
            "planned_amount_minor": None if plan is None else rules.paise(plan),
            "offered_yield_percent": rules.percent(bond["expected_yield_pct"]),
            "source_note": bond["source_note"],
            "limit_override_minor": over,
            "limit_override_acknowledged_at": self.now if over else None,
            "saved_at": rules.instant(bond["created_at"], self.now),
            "planned_quantity": rules.whole(bond["qty"]),
        }
        return entries.add_entry(self.new, values, self.now)

    def holding(self, pid: str, isin: str, bond: dict[str, object], paid: list[dict[str, object]]) -> None:
        HELD.add(bond["id"])
        holdings.add_holding(
            self.new,
            {
                "bond_position_id": pid,
                "purchase_on": rules.day(bond["purchase_date"]),
                "quantity": rules.whole(bond["qty"]),
                "invested_minor": rules.paise(bond["amount"]),
                "credit_day": bond["credit_day"],
                "broker_ref": bond["broker_ref"],
            },
        )
        step = rules.CYCLE_MONTHS.get(str(self.pick(isin, bond, "payout_cycle", "payout_cycle")), 1)
        first = rules.day(bond["start_date"]) or (str(paid[0]["month"]) if paid else None)
        start = rules.month_no(first) if first else 0
        ends = self.finished(bond)
        rows = []
        for n, p in enumerate(paid):
            net = rules.paise(p["amount"])
            last = ends and n == len(paid) - 1
            kind = "maturityRedemption" if last else "interestAfterTds" if p["tds_applied"] else "grossInterest"
            cycle = max(1, (rules.month_no(str(p["month"])) - start) // step + 1)
            tds = rules.tds_of(net) if p["tds_applied"] else 0
            note = NO_PRINCIPAL if last else "From the old app"
            rows.append(
                {
                    "payout_month": p["month"],
                    "cycle_number": cycle,
                    "payment_type": kind,
                    "principal_minor": 0,
                    "tds_minor": tds,
                    "received_minor": net,
                    "remarks_chip": "other",
                    "note": note,
                    "recorded_at": self.now,
                }
            )
        holdings.add_payments(self.new, pid, rows, self.now)

    def bond(self, bond: dict[str, object]) -> None:
        """One old bond inside a savepoint: it comes over whole, or not at all and is named."""
        paid = self.paid.get(bond["id"], [])
        isin = str(bond["isin"] or "").strip().upper()
        try:
            with repository.one_bond(self.new):
                if not rules.isin_ok(isin):
                    raise ValueError("the ISIN is not valid")
                bad = rules.unreadable(bond) or self.bad.get(bond["id"])
                if bad:
                    raise ValueError(bad)
                self.bring(isin, bond, paid)
        except (ValueError, RowRefused) as e:
            HELD.discard(bond["id"])
            self.left = [x for x in self.left if not (x[0] == "payment" and x[1] in {p["id"] for p in paid})]
            why = str(e) if isinstance(e, ValueError) else rules.refused(e)
            if (
                isinstance(e, RowRefused)
                and str(e).startswith("B1:")
                and entries.is_watched_at(self.new, isin, str(bond["broker"] or ""))
            ):
                why = "it is already on the Watchlist at the same broker (rule B1)"
            self.left.append(("bond", isin or bond["id"], why))
            self.left += [("payment", p["id"], "its bond was not imported") for p in paid]

    def bring(self, isin: str, bond: dict[str, object], paid: list[dict[str, object]]) -> None:
        iid = self.instrument(isin, bond)
        bought = bond["watch_state"] == "holding"
        full = (
            bought
            and bool(rules.whole(bond["qty"]))
            and rules.given(bond["amount"])
            and bool(rules.day(bond["purchase_date"]))
        )
        pid = self.position(iid, bond, full)
        if full:
            self.holding(pid, isin, bond, paid)
        else:
            self.left += [("payment", p["id"], "filled in after the Move") for p in paid]
        if bought and not full:
            text = f"{isin}{CAME_IN}{rules.missing_detail(bond)} in the old app. "
            self.left.append(
                ("incomplete", isin, text + f"Move it to the Portfolio; {rules.payments_text(len(paid))}.")
            )

    def all(self) -> list[Left]:
        for g in old_file.goals(self.old):
            self.goal(g)
        rows = old_file.bonds(self.old)
        # bought before watched, unfinished after finished, older first: the company rule keeps the first unfinished one
        rows.sort(
            key=lambda b: (
                b["watch_state"] != "holding",
                not self.finished(b),
                rules.day(b["purchase_date"]) or "9999",
                b["id"],
            )
        )
        for b in rows:
            self.bond(b)
        return self.left


def copy_rows(old: Connection, new: Connection) -> list[Left]:
    """Copies every old row that fits; returns the rows that stay only in legacy-bonds.db, each with its reason."""
    today, now_ms = CLOCK["start"]
    return Copy(old, new, today, now_ms).all()


def alerts(new: Connection, left: list[Left], now_ms: int) -> None:
    """One Alert per row that stays and per bought bond that came in as a Watchlist Entry (FR-006, FR-007)."""
    for kind, what, why in left:
        if kind == "payment":
            continue
        title = COMPLETE if kind == "incomplete" else STAY
        text = why if kind == "incomplete" else f"Old {kind} {what}: {why}. Please add it by hand."
        alert_rows.remind(new, new_id(now_ms), (title, text), now_ms)


def import_file(live: Path, fresh: Path, make: Callable[[Path], Connection], today: dt.date, now_ms: int) -> list[Left]:
    """Steps 3 and 4: bonds.new.db made and filled in one transaction, checked, committed. The old file is unchanged
    when anything fails, and no bonds.new.db stays."""
    old_file.remove(fresh)
    with old_file.opened(live) as old:
        new = make(fresh)
        after_step("new file made")
        try:
            with repository.whole(new):
                settings_row.add_missing(new, new_id(now_ms), new_id(now_ms))  # its company limit is read below
                HELD.clear()
                left = copy_rows(old, new)
                after_step("in the import")
                check(old, new, left)
                alerts(new, left, now_ms)
                if repository.has_broken_links(new):
                    raise CheckFailed("foreign keys")
            repository.empty_log(new)
        except BaseException:  # any failure (a check, a full disk, a stop): no half-made bonds.new.db stays
            new.close()
            old_file.remove(fresh)
            raise
        finally:
            new.close()
    old_file.finish_log(live)
    after_step("import done")
    return left


def run(folder: Path, make: Callable[[Path], Connection], today: dt.date, now_ms: int) -> list[Left] | None:
    """The import part of a start. Returns the rows that stay, or None when no import ran at this start."""
    live, fresh, kept = folder / "bonds.db", folder / "bonds.new.db", folder / "legacy-bonds.db"
    left = None
    CLOCK["start"] = (today, now_ms)
    if old_file.is_old(live):
        left = import_file(live, fresh, make, today, now_ms)
        if kept.exists():  # an earlier import's safety copy is kept under its own name, never overwritten
            os.replace(kept, folder / f"legacy-bonds-{now_ms}.db")
        os.replace(live, kept)
        after_step("between the renames")
    if not live.exists() and kept.exists() and fresh.exists():
        os.replace(fresh, live)
    after_step("renamed")
    for copy in sorted(folder.glob("legacy-bonds*.db")):  # an earlier set-aside copy too (Kimi S1013R2)
        old_file.remove_google_keys(copy)
        after_step("keys removed")
    return left


START_ERRORS: tuple[type[Exception], ...] = (CheckFailed, DatabaseFault)
