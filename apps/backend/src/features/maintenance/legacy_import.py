"""The old app's data comes over once, before the migrations (FEAT-236 FR-003…FR-012; design/db/operations/legacy-import.json).

Order of a start (legacy import §2): a left-over bonds.new.db is deleted; bonds.new.db is made with the schema; every old
row is copied in one transaction; the counts and the paise totals are checked before COMMIT; bonds.db becomes
legacy-bonds.db and bonds.new.db becomes bonds.db; the old Google keys are removed with secure delete. A start that was
killed at any point finishes the work at the next start. The old file is opened read-only until the import is committed.
`after_step` is called after each step, so a test can stop the start there (TC-15)."""

import datetime as dt
import json
import os
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

from backend.src.features.maintenance import repository, rules
from backend.src.features.maintenance.legacy_check import HELD, CheckFailed, Left, check
from backend.src.features.sync.rules import grade
from backend.src.shared.brokers import broker_key
from backend.src.shared.ids import new_id
from backend.src.shared.texts import CAME_IN, COMPLETE, MOST, raw_name, text

STAY = "Not brought over from the old app"
SIDE_FILES = ("", "-wal", "-shm", "-journal")
NO_PRINCIPAL = "From the old app; the principal was not recorded there"


CLOCK: dict[str, tuple[dt.date, int]] = {}  # the start's injected clock: run() sets it, copy_rows() reads it


def after_step(name: str) -> None:
    """A test hook (TC-15, TC-16); the app does nothing here."""


class Copy:
    """One import: the old file read-only, the new file inside one open transaction."""

    def __init__(self, old: sqlite3.Connection, new: sqlite3.Connection, today: dt.date, now_ms: int) -> None:
        self.old, self.new, self.today, self.now = old, new, today.isoformat(), now_ms
        self.left: list[Left] = []
        self.goals: dict[object, str] = {}
        self.facts = {r["isin"]: dict(r) for r in old.execute("SELECT * FROM bond_master")}
        self.paid: dict[object, list[dict[str, object]]] = {}
        self.bad: dict[object, str] = {}  # a bond with a paid row that cannot be read stays, with the reason
        for row in old.execute(
            "SELECT id, bond_id, month, amount, tds_applied FROM payment_ledger WHERE paid = 1 ORDER BY bond_id, month"
        ):
            p, state = dict(row), rules.payment_state(row["amount"], row["month"])
            if state == "unreadable":
                self.bad.setdefault(p["bond_id"], f'a paid payment of the month "{p["month"]}" cannot be read')
            if state:
                self.paid.setdefault(p["bond_id"], []).append(p)

    def id(self) -> str:
        return new_id(self.now)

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
        gid = self.id()
        try:
            self.new.execute(
                "INSERT INTO goal (id, goal_name, monthly_amount_minor, start_on, end_on, note, goal_status)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    gid,
                    name,
                    rules.paise(g["monthly_amount"]),
                    start,
                    end,
                    g["note"],
                    "archived" if g["status"] == "archived" else "active",
                ),
            )
        except sqlite3.IntegrityError as e:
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
        code = isin[3:7]
        company = self.new.execute("SELECT id FROM issuer_company WHERE issuer_code = ?", (code,)).fetchone()
        cid = company[0] if company else self.id()
        if not company:
            self.new.execute(
                "INSERT INTO issuer_company (id, issuer_code, company_name) VALUES (?, ?, ?)",
                (cid, code, self.pick(isin, bond, "company", "company")),
            )
        found = self.new.execute("SELECT id FROM bond_instrument WHERE isin = ?", (isin,)).fetchone()
        if found:
            return str(found[0])
        iid, face = self.id(), self.pick(isin, bond, "face_value", "face_value")
        for value, name in ((face, "face value"), (self.pick(isin, bond, "coupon", "coupon_pct"), "coupon")):
            problem = rules.number_problem(value, name)
            if problem:
                raise ValueError(problem)
        maturity = rules.day(self.pick(isin, bond, "maturity", "maturity_date")) or rules.day(bond["maturity_date"])
        self.new.execute(
            "INSERT INTO bond_instrument (id, isin, issuer_company_id, bond_name, issuer_type, is_secured, face_value_minor,"
            " coupon_percent, payout_cycle, maturity_on, listing_status, field_sources, last_fetched_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                iid,
                isin,
                cid,
                bond["name"],
                self.pick(isin, bond, "issuer_type", "issuer_type"),
                self.pick(isin, bond, "secured", "secured"),
                None if face is None else rules.paise(face),
                rules.percent(self.pick(isin, bond, "coupon", "coupon_pct")),
                self.pick(isin, bond, "payout_cycle", "payout_cycle"),
                maturity,  # an unreadable bond_master date falls back to the bond's own (Kimi S1013R2)
                self.pick(isin, bond, "listing_status", "listing_status"),
                json.dumps({"all": "oldApp"}),
                self.now,
            ),
        )
        self.rating(iid, isin, bond)
        return iid

    def rating(self, iid: str, isin: str, bond: dict[str, object]) -> None:
        """A rating of the old app has no website and no day (FEAT-237); an unknown grade is kept as text only."""
        sent = text(self.pick(isin, bond, "rating", "rating"))
        if sent:
            written = self.pick(isin, bond, "rating_agency", "rating_agency")
            who = rules.agency(written) or "other"
            name = raw_name(written) if who == "other" else None
            self.new.execute(
                "INSERT INTO instrument_rating (id, bond_instrument_id, rating_agency, agency_name, statement_kind,"
                " grade, sent_grade, first_seen_at, last_seen_at) VALUES (?, ?, ?, ?, 'valid', ?, ?, ?, ?)",
                (self.id(), iid, who, name, grade(sent), sent[:MOST].strip(), self.now, self.now),
            )

    def position(self, iid: str, bond: dict[str, object], full: bool) -> str:
        amount = bond["amount"]
        plan = (
            bond["watch_investment"]
            if rules.given(bond["watch_investment"])
            else amount
            if rules.given(amount)
            else None
        )
        limit = self.new.execute(
            "SELECT company_limit_minor + company_limit_buffer_minor FROM app_settings"
        ).fetchone()[0]
        over = rules.paise(amount) if full and rules.paise(amount) > limit else None
        pid = self.id()
        self.new.execute(
            "INSERT INTO bond_position (id, bond_instrument_id, goal_id, broker_name, planned_amount_minor, offered_yield_percent,"
            " source_note, limit_override_minor, limit_override_acknowledged_at, saved_at, planned_quantity)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                pid,
                iid,
                self.goals.get(bond["goal_id"]),
                bond["broker"],
                None if plan is None else rules.paise(plan),
                rules.percent(bond["expected_yield_pct"]),
                bond["source_note"],
                over,
                self.now if over else None,
                rules.instant(bond["created_at"], self.now),
                rules.whole(bond["qty"]),
            ),
        )
        self.new.execute("INSERT INTO watchlist_entry (bond_position_id) VALUES (?)", (pid,))
        return pid

    def holding(self, pid: str, isin: str, bond: dict[str, object], paid: list[dict[str, object]]) -> None:
        HELD.add(bond["id"])
        self.new.execute(
            "INSERT INTO holding (bond_position_id, purchase_on, quantity, invested_minor, credit_day, broker_ref)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                pid,
                rules.day(bond["purchase_date"]),
                rules.whole(bond["qty"]),
                rules.paise(bond["amount"]),
                bond["credit_day"],
                bond["broker_ref"],
            ),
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
            rows.append((self.id(), pid, p["month"], cycle, kind, tds, net, note, self.now))
        self.new.executemany(  # one batch per bond: the phone is many times slower than a computer (XC-5)
            "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type, principal_minor,"
            " tds_minor, received_minor, remarks_chip, note, recorded_at) VALUES (?, ?, ?, ?, ?, 0, ?, ?, 'other', ?, ?)",
            rows,
        )

    def watched(self, isin: str, bond: dict[str, object]) -> bool:
        """Zerodha, Kite and Zerodha-Kite are one broker (FEAT-237 XC-13)."""
        found = self.new.execute(
            "SELECT p.broker_name FROM bond_position p JOIN bond_instrument b ON b.id = p.bond_instrument_id"
            " JOIN watchlist_entry w ON w.bond_position_id = p.id WHERE b.isin = ?",
            (isin,),
        )
        here = broker_key(str(bond["broker"] or ""))
        return any(broker_key(name or "") == here for (name,) in found)

    def bond(self, bond: dict[str, object]) -> None:
        """One old bond inside a savepoint: it comes over whole, or not at all and is named."""
        paid = self.paid.get(bond["id"], [])
        isin = str(bond["isin"] or "").strip().upper()
        self.new.execute("SAVEPOINT one")
        try:
            if not rules.isin_ok(isin):
                raise ValueError("the ISIN is not valid")
            bad = rules.unreadable(bond) or self.bad.get(bond["id"])
            if bad:
                raise ValueError(bad)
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
            self.new.execute("RELEASE one")
        except (ValueError, sqlite3.IntegrityError) as e:
            self.new.execute("ROLLBACK TO one")
            self.new.execute("RELEASE one")
            HELD.discard(bond["id"])
            self.left = [x for x in self.left if not (x[0] == "payment" and x[1] in {p["id"] for p in paid})]
            why = str(e) if isinstance(e, ValueError) else rules.refused(e)
            if isinstance(e, sqlite3.IntegrityError) and str(e).startswith("B1:") and self.watched(isin, bond):
                why = "it is already on the Watchlist at the same broker (rule B1)"
            self.left.append(("bond", isin or bond["id"], why))
            self.left += [("payment", p["id"], "its bond was not imported") for p in paid]

    def all(self) -> list[Left]:
        for g in self.old.execute("SELECT * FROM financial_goals ORDER BY id"):
            self.goal(dict(g))
        bonds = [dict(b) for b in self.old.execute("SELECT * FROM bonds")]
        # bought before watched, unfinished after finished, older first: the company rule keeps the first unfinished one
        bonds.sort(
            key=lambda b: (
                b["watch_state"] != "holding",
                not self.finished(b),
                rules.day(b["purchase_date"]) or "9999",
                b["id"],
            )
        )
        for b in bonds:
            self.bond(b)
        return self.left


def copy_rows(old: sqlite3.Connection, new: sqlite3.Connection) -> list[Left]:
    """Copies every old row that fits; returns the rows that stay only in legacy-bonds.db, each with its reason."""
    today, now_ms = CLOCK["start"]
    return Copy(old, new, today, now_ms).all()


def is_old(path: Path) -> bool:
    """The old app's file: no application id of ours and the old tables (legacy import §1)."""
    if not path.exists():
        return False
    with closing(sqlite3.connect(f"{path.absolute().as_uri()}?mode=ro", uri=True)) as c:
        try:
            if c.execute("PRAGMA application_id").fetchone()[0] != 0:
                return False
            names = "SELECT count(*) FROM sqlite_master WHERE name IN ('bonds', 'payment_ledger')"
            return bool(c.execute(names).fetchone()[0] == 2)
        except sqlite3.DatabaseError:
            return False


def remove(path: Path) -> None:
    for side in SIDE_FILES:
        Path(str(path) + side).unlink(missing_ok=True)


def alerts(new: sqlite3.Connection, left: list[Left], now_ms: int) -> None:
    """One Alert per row that stays and per bought bond that came in as a Watchlist Entry (FR-006, FR-007)."""
    for kind, what, why in left:
        if kind == "payment":
            continue
        title = COMPLETE if kind == "incomplete" else STAY
        text = why if kind == "incomplete" else f"Old {kind} {what}: {why}. Please add it by hand."
        new.execute(
            "INSERT INTO alert (id, alert_type, severity, title, message, raised_at) VALUES (?, 'fetchFailed', 'Reminder', ?, ?, ?)",
            (new_id(now_ms), title, text, now_ms),
        )


def import_file(
    live: Path, fresh: Path, make: Callable[[Path], sqlite3.Connection], today: dt.date, now_ms: int
) -> list[Left]:
    """Steps 3 and 4: bonds.new.db made and filled in one transaction, checked, committed. The old file is unchanged
    when anything fails, and no bonds.new.db stays."""
    remove(fresh)
    with closing(sqlite3.connect(f"{live.absolute().as_uri()}?mode=ro", uri=True)) as old:
        old.row_factory = sqlite3.Row
        new = make(fresh)
        after_step("new file made")
        try:
            new.execute("BEGIN IMMEDIATE")
            repository.add_app_settings(new, new_id(now_ms), new_id(now_ms))  # its company limit is read below
            HELD.clear()
            left = copy_rows(old, new)
            after_step("in the import")
            check(old, new, left)
            alerts(new, left, now_ms)
            if new.execute("PRAGMA foreign_key_check").fetchall():
                raise CheckFailed("foreign keys")
            new.execute("COMMIT")
            new.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except BaseException:  # any failure (a check, a full disk, a stop): no half-made bonds.new.db stays
            new.close()
            remove(fresh)
            raise
        finally:
            new.close()
    with closing(sqlite3.connect(live)) as c:  # the old file's own write-ahead log goes into it before the rename
        c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    after_step("import done")
    return left


def remove_google_keys(kept: Path) -> None:
    """Step 6: every old Google key leaves legacy-bonds.db, the empty ones too, with secure delete (XC-3)."""
    with closing(sqlite3.connect(kept, isolation_level=None)) as c:
        if (
            c.execute("SELECT count(*) FROM sqlite_master WHERE name = 'alert_prefs'").fetchone()[0]
            and c.execute(r"SELECT count(*) FROM alert_prefs WHERE key LIKE 'gmail\_%' ESCAPE '\'").fetchone()[0]
        ):
            c.execute("PRAGMA secure_delete = ON")
            c.execute(r"DELETE FROM alert_prefs WHERE key LIKE 'gmail\_%' ESCAPE '\'")
            c.execute("VACUUM")
            c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    after_step("keys removed")


def run(folder: Path, make: Callable[[Path], sqlite3.Connection], today: dt.date, now_ms: int) -> list[Left] | None:
    """The import part of a start. Returns the rows that stay, or None when no import ran at this start."""
    live, fresh, kept = folder / "bonds.db", folder / "bonds.new.db", folder / "legacy-bonds.db"
    left = None
    CLOCK["start"] = (today, now_ms)
    if is_old(live):
        left = import_file(live, fresh, make, today, now_ms)
        if kept.exists():  # an earlier import's safety copy is kept under its own name, never overwritten
            os.replace(kept, folder / f"legacy-bonds-{now_ms}.db")
        os.replace(live, kept)
        after_step("between the renames")
    if not live.exists() and kept.exists() and fresh.exists():
        os.replace(fresh, live)
    after_step("renamed")
    for copy in sorted(folder.glob("legacy-bonds*.db")):  # an earlier set-aside copy too (Kimi S1013R2)
        remove_google_keys(copy)
    return left


START_ERRORS: tuple[type[Exception], ...] = (CheckFailed, sqlite3.Error)
