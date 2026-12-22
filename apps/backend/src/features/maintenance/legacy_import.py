"""The old app's data comes over once, before the migrations (FEAT-236 FR-003…FR-012; design/db/operations/legacy-import.md).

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

STAY = "Not brought over from the old app"
COMPLETE = "Please complete this bond"
SIDE_FILES = ("", "-wal", "-shm", "-journal")
NO_PRINCIPAL = "From the old app; the principal was not recorded there"
Left = tuple[str, object, str]  # (bond | goal | payment | incomplete, what names it, why)


class CheckFailed(Exception):
    """The count or paise check of legacy import §2 step 4 found a difference: nothing was changed."""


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
        for p in old.execute("SELECT * FROM payment_ledger WHERE paid = 1 AND amount > 0 ORDER BY bond_id, month"):
            self.paid.setdefault(p["bond_id"], []).append(dict(p))

    def id(self) -> str:
        return rules.new_id(self.now)

    def finished(self, bond: dict[str, object]) -> bool:
        """The old app's own rule 'Matured' (legacy/src/engine.py derive_health), its end-date part."""
        end = rules.day(bond["end_date"]) or rules.day(bond["maturity_date"])
        return bool(end) and str(end) <= self.today

    def goal(self, g: dict[str, object]) -> None:
        start, end = rules.day(g["start_date"]), rules.day(g["target_end_date"])
        name = str(g["name"] or "").strip()
        if not (name and g["monthly_amount"] is not None and start and end and end > start):
            why = "the monthly amount is missing" if g["monthly_amount"] is None else "the dates are missing"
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
            self.left.append(("goal", g["name"] or g["id"], refused(e)))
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
        self.new.execute(
            "INSERT INTO bond_instrument (id, isin, issuer_company_id, bond_name, issuer_type, is_secured, face_value_minor,"
            " coupon_percent, payout_cycle, credit_rating, rating_agency, maturity_on, listing_status, field_sources,"
            " last_fetched_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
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
                self.pick(isin, bond, "rating", "rating"),
                rules.agency(self.pick(isin, bond, "rating_agency", "rating_agency")),
                rules.day(self.pick(isin, bond, "maturity", "maturity_date")),
                self.pick(isin, bond, "listing_status", "listing_status"),
                json.dumps({"all": "oldApp"}),
                self.now,
            ),
        )
        return iid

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
        for n, p in enumerate(paid):
            net = rules.paise(p["amount"])
            tds = rules.tds_of(net) if p["tds_applied"] else 0
            last = ends and n == len(paid) - 1
            kind = "maturityRedemption" if last else "interestAfterTds" if tds else "grossInterest"
            self.new.execute(
                "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type, principal_minor,"
                " tds_minor, received_minor, remarks_chip, note, recorded_at) VALUES (?, ?, ?, ?, ?, 0, ?, ?, 'other', ?, ?)",
                (
                    self.id(),
                    pid,
                    p["month"],
                    max(1, (rules.month_no(str(p["month"])) - start) // step + 1),
                    kind,
                    tds,
                    net,
                    NO_PRINCIPAL if last else "From the old app",
                    self.now,
                ),
            )

    def bond(self, bond: dict[str, object]) -> None:
        """One old bond inside a savepoint: it comes over whole, or not at all and is named."""
        paid = self.paid.get(bond["id"], [])
        isin = str(bond["isin"] or "").strip().upper()
        self.new.execute("SAVEPOINT one")
        try:
            if not rules.isin_ok(isin):
                raise ValueError("the ISIN is not valid")
            bad = rules.unreadable(bond)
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
                text = f"{isin} came in as a Watchlist entry: {rules.missing_detail(bond)} in the old app. "
                self.left.append(
                    ("incomplete", isin, text + f"Move it to the Portfolio; {rules.payments_text(len(paid))}.")
                )
            self.new.execute("RELEASE one")
        except (ValueError, sqlite3.IntegrityError) as e:
            self.new.execute("ROLLBACK TO one")
            self.new.execute("RELEASE one")
            self.left = [x for x in self.left if not (x[0] == "payment" and x[1] in {p["id"] for p in paid})]
            why = str(e) if isinstance(e, ValueError) else refused(e)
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


def refused(e: sqlite3.IntegrityError) -> str:
    text = str(e)
    if text.startswith("B1"):
        return "its company already has a bought bond that is not finished"
    return f"the new app's rule {text.split(': ', 1)[-1].split()[0]} refuses it"


CLOCK: dict[str, tuple[dt.date, int]] = {}  # the start's injected clock: run() sets it, copy_rows() reads it


def copy_rows(old: sqlite3.Connection, new: sqlite3.Connection) -> list[Left]:
    """Copies every old row that fits; returns the rows that stay only in legacy-bonds.db, each with its reason."""
    today, now_ms = CLOCK["start"]
    return Copy(old, new, today, now_ms).all()


def check(old: sqlite3.Connection, new: sqlite3.Connection, left: list[Left]) -> None:
    """legacy import §2 step 4: every old row is in the new file or on the list, and the paise totals agree."""

    def n(sql: str, c: sqlite3.Connection = old) -> int:
        return int(c.execute(sql).fetchone()[0] or 0)

    def gone(kind: str) -> int:
        return sum(1 for x in left if x[0] == kind)

    paid = "FROM payment_ledger WHERE paid = 1 AND amount > 0"
    if n("SELECT count(*) FROM bonds") != n("SELECT count(*) FROM bond_position", new) + gone("bond"):
        raise CheckFailed("bond count")
    if n(f"SELECT count(*) {paid}") != n(
        "SELECT count(*) FROM monthly_payment WHERE recorded_at IS NOT NULL", new
    ) + gone("payment"):
        raise CheckFailed("payment count")
    if n("SELECT count(*) FROM financial_goals") != n("SELECT count(*) FROM goal", new) + gone("goal"):
        raise CheckFailed("goal count")
    stays = {x[1] for x in left if x[0] == "payment"}
    money = sum(rules.paise(r[1]) for r in old.execute(f"SELECT id, amount {paid}") if r[0] not in stays)
    if money != n("SELECT sum(received_minor) FROM monthly_payment", new):
        raise CheckFailed("payment total")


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
            (rules.new_id(now_ms), title, text, now_ms),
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
            repository.add_app_settings(
                new, rules.new_id(now_ms), rules.new_id(now_ms)
            )  # its company limit is read below
            left = copy_rows(old, new)
            after_step("in the import")
            check(old, new, left)
            alerts(new, left, now_ms)
            if new.execute("PRAGMA foreign_key_check").fetchall():
                raise CheckFailed("foreign keys")
            new.execute("COMMIT")
            new.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except CheckFailed:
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
        keys = r"FROM alert_prefs WHERE key LIKE 'gmail\_%' ESCAPE '\'"
        if (
            c.execute("SELECT count(*) FROM sqlite_master WHERE name = 'alert_prefs'").fetchone()[0]
            and c.execute(f"SELECT count(*) {keys}").fetchone()[0]
        ):
            c.execute("PRAGMA secure_delete = ON")
            c.execute(f"DELETE {keys}")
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
        os.replace(live, kept)
        after_step("between the renames")
    if not live.exists() and kept.exists() and fresh.exists():
        os.replace(fresh, live)
    after_step("renamed")
    if kept.exists():
        remove_google_keys(kept)
    return left


START_ERRORS: tuple[type[Exception], ...] = (CheckFailed, sqlite3.Error)
