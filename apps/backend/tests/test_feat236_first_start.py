"""FEAT-236 First start: acceptance tests written before the code (implementation step 7, checkpoint 7.4).

Spec: docs/specs/FEAT-236.json (criteria AC-1 … AC-8, XC-1 … XC-6, cases TC-1 … TC-28).
They were written first and marked xfail(strict=True), so each failed until the code was built; the marks went in
the change that made them pass (step 10, commit 26f7317e).

The old app's file is built here with the old schema of legacy/src/db.py, read only, in the same way as the design
proof design/db/verification/legacy_import_proof.py. Test data is synthetic; no real bonds.db is used.
"""

import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src.app import build, main
from backend.src.shared import logging as log
from backend.src.shared.config import Settings


def _old_schema():
    """legacy/src/db.py by its path (its package name src would meet the engine's own), read only."""
    import importlib
    import types

    package = types.ModuleType("old_app")
    package.__path__ = [str(ROOT / "legacy/src")]  # a folder without __init__.py, loaded as a package by hand
    sys.modules["old_app"] = package
    return importlib.import_module("old_app.db").init_db


init_db = _old_schema()

CHANGELOG = ROOT / "db/on-device"
TOKENS = (
    "gmail_access_token",
    "gmail_refresh_token",
    "gmail_token_expiry",
    "gmail_user",
    "gmail_client_id",
    "gmail_client_secret",
)
NO_GOOGLE_KEY = "key GLOB 'gmail_*'"
OWNER_TABLES = (
    "issuer_company",
    "bond_instrument",
    "goal",
    "bond_position",
    "watchlist_entry",
    "holding",
    "monthly_payment",
    "alert",
)
STEPS = ("new file made", "in the import", "import done", "between the renames", "renamed", "keys removed")


def paise(value):
    return int((Decimal(str(value)) * 100).quantize(Decimal(1), ROUND_HALF_UP))


def isin_ok(s):
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", s or ""):
        return False
    digits = "".join(str(int(c, 36)) for c in s)
    return sum(sum(divmod(int(c) * (2 if i % 2 else 1), 10)) for i, c in enumerate(reversed(digits))) % 10 == 0


def isin(body):
    """A valid ISIN: the 11 characters given plus their check digit."""
    return next(body + d for d in "0123456789" if isin_ok(body + d))


BOUGHT = dict(
    watch_state="holding",
    broker="GoldenPi",
    credit_day=15,
    tenure_months=24,
    payout_cycle="monthly",
    coupon_pct=10.25,
    face_value=1000,
    rating="AA",
    rating_agency="ICRA",
    start_date="2026-02-01",
    end_date="2028-02-01",
)


class Old:
    """The old app's bonds.db in a test folder."""

    def __init__(self, folder):
        self.file = folder / "bonds.db"
        init_db(self.file)
        self.db = sqlite3.connect(self.file)

    def add(self, table, **values):
        cols = ",".join(values)
        sql = f"INSERT INTO {table} ({cols}) VALUES ({','.join('?' * len(values))})"  # noqa: S608 - names from this file
        return self.db.execute(sql, list(values.values())).lastrowid

    def bought(self, company, body, amount, qty=10, purchase_date="2026-01-10", **extra):
        return self.add(
            "bonds",
            company=company,
            isin=isin(body) if len(body) == 11 else body,
            amount=amount,
            qty=qty,
            purchase_date=purchase_date,
            **{**BOUGHT, **extra},
        )

    def watched(self, company, body):
        return self.add(
            "bonds",
            company=company,
            isin=isin(body),
            watch_state="watching",
            broker="Zerodha",
            watch_investment=25000,
            qty=25,
        )

    def paid(self, bond, month, amount):
        return self.add("payment_ledger", bond_id=bond, month=month, amount=amount, paid=1, tds_applied=1)

    def goal(self, name, monthly=5000, start="2026-01-01", end="2030-01-01"):
        return self.add(
            "financial_goals",
            name=name,
            target_amount=500000,
            target_end_date=end,
            monthly_amount=monthly,
            start_date=start,
            status="active",
        )

    def tokens(self):
        for k in TOKENS:  # every key the old app writes; one of them without a value
            self.add("alert_prefs", key=k, value="" if k == "gmail_user" else "SECRET-" + k)

    def close(self):
        self.db.commit()
        self.db.close()


def ac3_old_file(folder):
    """AC-3: 5 bought bonds, 2 watched bonds, 7 paid payments, 2 goals, all of them fit; the 6 old Google keys."""
    old = Old(folder)
    bonds = [old.bought(f"Company {c} Ltd", f"INE{c}{c}{c}A0701", 10000 * (n + 1)) for n, c in enumerate("12345")]
    old.watched("Company 6 Ltd", "INE666F0701")
    old.watched("Company 7 Ltd", "INE777G0701")
    for n, (b, m, a) in enumerate(
        [
            (0, "2026-02", 384.38),
            (0, "2026-03", 384.38),
            (1, "2026-02", 0.01),
            (2, "2026-02", 768.75),
            (3, "2026-02", 1025),
            (4, "2026-02", 1281.25),
            (4, "2026-03", 1281.25),
        ]
    ):
        old.paid(bonds[b], m, a)
        assert n < 7
    old.goal("House")
    old.goal("Car", monthly=2000.5)
    old.tokens()
    old.close()
    return {
        "invested": sum(paise(10000 * (n + 1)) for n in range(5)),
        "received": sum(paise(a) for a in (384.38, 384.38, 0.01, 768.75, 1025, 1281.25, 1281.25)),
    }


def start(folder):
    """One engine start, as the app shell does it."""
    log.start(folder, "INFO")
    try:
        return build(Settings.from_env({"DKBT_DATA_DIR": str(folder)}), CHANGELOG)
    finally:
        log.stop()


def rows(folder, sql, file="bonds.db"):
    db = sqlite3.connect(folder / file)
    try:
        return db.execute(sql).fetchall()
    finally:
        db.close()


def count(folder, table, where="1", file="bonds.db"):
    return rows(folder, f"SELECT count(*) FROM {table} WHERE {where}", file)[0][0]  # noqa: S608 - names from this file


def events(folder, name):
    """The engine log's lines of one event, as dictionaries."""
    lines = (folder / "logs/engine.jsonl").read_text(encoding="utf-8").splitlines()
    return [e for e in map(json.loads, lines) if e.get("event") == name]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# AC-1 Fresh install


def test_FEAT236_AC1_TC1_fresh_install(tmp_path):
    app = start(tmp_path)
    assert count(tmp_path, "data_source") == 17
    assert [r[0] for r in rows(tmp_path, "SELECT priority_rank FROM data_source ORDER BY priority_rank")] == list(
        range(1, 18)
    )
    assert count(tmp_path, "app_settings") == 1
    assert len(rows(tmp_path, "SELECT install_key FROM app_settings")[0][0]) == 26
    assert count(tmp_path, "update_check", "check_status = 'notChecked'") == 1
    for table in OWNER_TABLES:
        assert count(tmp_path, table) == 0, table
    nonce = (tmp_path / "run/nonce").read_text()
    assert app.test_client().get("/health", headers={"X-DKBT-Nonce": nonce}).status_code == 200


def test_FEAT236_AC1_TC2_folder_cannot_be_written(tmp_path, monkeypatch, capsys):
    """The settings check refuses the folder before the log or the database opens (startup_failed, exit 2)."""
    folder = tmp_path / "files"
    folder.mkdir(mode=0o500)
    monkeypatch.setenv("DKBT_DATA_DIR", str(folder))
    try:
        assert main(CHANGELOG) == 2  # the way the app starts the engine
        assert list(folder.iterdir()) == []
        line = json.loads(capsys.readouterr().err.strip().splitlines()[-1])
        assert (line["event"], line["key"]) == ("startup_failed", "DKBT_DATA_DIR")
    finally:
        log.stop()
        folder.chmod(0o700)


# AC-2 Second start


def test_FEAT236_AC2_TC3_second_start_writes_nothing_twice(tmp_path):
    ac3_old_file(tmp_path)
    start(tmp_path)
    key = rows(tmp_path, "SELECT install_key FROM app_settings")[0][0]
    owned = [rows(tmp_path, f"SELECT * FROM {t} ORDER BY 1") for t in ("holding", "monthly_payment")]  # noqa: S608 - names from this file
    start(tmp_path)
    assert [rows(tmp_path, f"SELECT * FROM {t} ORDER BY 1") for t in ("holding", "monthly_payment")] == owned  # noqa: S608 - names from this file
    assert (count(tmp_path, "data_source"), count(tmp_path, "app_settings"), count(tmp_path, "update_check")) == (
        17,
        1,
        1,
    )
    assert rows(tmp_path, "SELECT install_key FROM app_settings")[0][0] == key


def test_FEAT236_AC2_TC4_missing_starting_rows_are_written_again(tmp_path):
    start(tmp_path)
    db = sqlite3.connect(tmp_path / "bonds.db")
    db.execute("DROP TRIGGER IF EXISTS tr_data_source_bd_never")  # the test only: reference rows are never deleted
    kept = rows(tmp_path, "SELECT * FROM data_source WHERE priority_rank < 11 ORDER BY priority_rank")
    order = rows(tmp_path, "SELECT source_code, priority_rank FROM data_source ORDER BY priority_rank")
    db.execute("DELETE FROM data_source WHERE priority_rank IN (16, 17)")
    db.commit()
    db.close()
    start(tmp_path)
    assert (count(tmp_path, "data_source"), count(tmp_path, "app_settings")) == (17, 1)
    assert rows(tmp_path, "SELECT * FROM data_source WHERE priority_rank < 11 ORDER BY priority_rank") == kept
    assert rows(tmp_path, "SELECT source_code, priority_rank FROM data_source ORDER BY priority_rank") == order


# AC-3 Update over the old app


def test_FEAT236_AC3_TC5_update_over_the_old_app(tmp_path):
    totals = ac3_old_file(tmp_path)
    start(tmp_path)
    assert count(tmp_path, "holding") == 5
    assert count(tmp_path, "bond_position") == 7
    assert count(tmp_path, "monthly_payment", "recorded_at IS NOT NULL") == 7
    assert count(tmp_path, "goal") == 2
    assert rows(tmp_path, "SELECT sum(invested_minor) FROM holding")[0][0] == totals["invested"]
    assert rows(tmp_path, "SELECT sum(received_minor) FROM monthly_payment")[0][0] == totals["received"]
    assert count(tmp_path, "alert") == 0
    assert (tmp_path / "legacy-bonds.db").is_file()
    assert count(tmp_path, "alert_prefs", NO_GOOGLE_KEY, file="legacy-bonds.db") == 0
    assert sorted(p.name for p in tmp_path.glob("*.db")) == ["bonds.db", "legacy-bonds.db"]


def test_FEAT236_AC3_TC6_money_turns_into_whole_paise(tmp_path):
    old = Old(tmp_path)
    big = old.bought("Big Ltd", "INE999Z0701", 10_000_000.005, coupon_pct=8.125)
    old.paid(big, "2026-02", 0.01)
    old.close()
    start(tmp_path)
    assert rows(tmp_path, "SELECT invested_minor FROM holding")[0][0] == 1_000_000_001
    assert rows(tmp_path, "SELECT received_minor FROM monthly_payment")[0][0] == 1
    assert rows(tmp_path, "SELECT coupon_percent FROM bond_instrument")[0][0] == 81_250


def test_FEAT236_AC3_TC7_open_month_is_not_a_payment(tmp_path):
    old = Old(tmp_path)
    b = old.bought("Open Ltd", "INE123B0701", 50000)
    old.paid(b, "2026-02", 384.38)
    old.add("payment_ledger", bond_id=b, month="2026-03", amount=99, paid=0, tds_applied=1)
    old.close()
    start(tmp_path)
    assert count(tmp_path, "monthly_payment", "recorded_at IS NOT NULL") == 1


# AC-4 Rows that do not fit


def test_FEAT236_AC4_TC8_rows_that_do_not_fit_are_named(tmp_path):
    old = Old(tmp_path)
    for c in "1234":
        old.bought(f"Fit {c} Ltd", f"INE{c}{c}{c}C0701", 10000)
    old.bought("Bad Ltd", "INE000A0000X", 10000)
    old.goal("House", monthly=None)
    old.close()
    start(tmp_path)
    assert count(tmp_path, "holding") == 4
    got = sorted(rows(tmp_path, "SELECT title, message FROM alert"))
    assert got == [
        ("Not brought over from the old app", "Old bond INE000A0000X: the ISIN is not valid. Please add it by hand."),
        ("Not brought over from the old app", "Old goal House: the monthly amount is missing. Please add it by hand."),
    ]
    assert count(tmp_path, "bonds", "isin = 'INE000A0000X'", file="legacy-bonds.db") == 1
    assert count(tmp_path, "financial_goals", "name = 'House'", file="legacy-bonds.db") == 1
    assert count(tmp_path, "goal") == 0


def test_FEAT236_AC4_TC9_no_alert_when_every_row_fits(tmp_path):
    ac3_old_file(tmp_path)
    start(tmp_path)
    assert (tmp_path / "legacy-bonds.db").is_file() and count(tmp_path, "alert") == 0


# AC-5 Bought bond with a missing detail


def test_FEAT236_AC5_TC10_missing_purchase_date_goes_to_the_watchlist(tmp_path):
    old = Old(tmp_path)
    b = old.bought("Detail Ltd", "INE601U07236", 30000, purchase_date=None)
    for m in ("2026-02", "2026-03", "2026-04"):
        old.paid(b, m, 230.4)
    old.close()
    start(tmp_path)
    assert (count(tmp_path, "watchlist_entry", "moved_at IS NULL"), count(tmp_path, "holding")) == (1, 0)
    assert rows(tmp_path, "SELECT title, message FROM alert") == [
        (
            "Please complete this bond",
            "INE601U07236 came in as a Watchlist entry: the purchase date was missing in the old app. "
            "Move it to the Portfolio; its 3 recorded payments come with it.",
        )
    ]
    assert count(tmp_path, "monthly_payment") == 0  # they come in with the owner's Move
    assert count(tmp_path, "payment_ledger", f"bond_id = {b} AND paid = 1", file="legacy-bonds.db") == 3


def test_FEAT236_AC5_TC11_part_of_a_unit_goes_to_the_watchlist(tmp_path):
    old = Old(tmp_path)
    old.bought("Half Ltd", "INE602U0723", 25000, qty=2.5)
    old.close()
    start(tmp_path)
    assert (count(tmp_path, "watchlist_entry", "moved_at IS NULL"), count(tmp_path, "holding")) == (1, 0)
    assert rows(tmp_path, "SELECT title, message FROM alert") == [
        (
            "Please complete this bond",
            f"{isin('INE602U0723')} came in as a Watchlist entry: the quantity was not a whole number in the old app. "
            "Move it to the Portfolio; its 0 recorded payments come with it.",
        )
    ]


# AC-6 File the engine cannot use


def test_FEAT236_AC6_TC12_foreign_file_is_left_as_it_is(tmp_path, monkeypatch):
    db = sqlite3.connect(tmp_path / "bonds.db")
    db.execute("PRAGMA application_id = 12345")
    db.execute("CREATE TABLE other (x)")
    db.commit()
    db.close()
    before = digest(tmp_path / "bonds.db")
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    try:
        assert main(CHANGELOG) == 3  # the way the app starts the engine; 3 = the app shows the fault screen
    finally:
        log.stop()
    assert digest(tmp_path / "bonds.db") == before
    assert not (tmp_path / "legacy-bonds.db").exists() and not (tmp_path / "bonds.new.db").exists()
    assert [e["excType"] for e in events(tmp_path, "db_open_failed")] == ["MigrationError"]


def test_FEAT236_AC6_TC13_failed_count_check_rolls_back(tmp_path, monkeypatch):
    from backend.src.features.maintenance import legacy_import

    old = Old(tmp_path)
    old.bought("Fit Ltd", "INE321C0701", 10000)
    old.bought("Bad Ltd", "INE000A0000X", 10000)
    old.close()
    before = digest(tmp_path / "bonds.db")
    copy = legacy_import.copy_rows

    def forgets_one(old, new):
        """A defect: a row that does not fit is left off the list, so the count check finds a difference.
        (Deleting a copied payment is not possible: the schema's triggers refuse it.)"""
        return copy(old, new)[1:]

    monkeypatch.setattr(legacy_import, "copy_rows", forgets_one)
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    try:
        assert main(CHANGELOG) == 3  # the app shows the fault screen
    finally:
        log.stop()
    assert [e["event"] for e in events(tmp_path, "db_open_failed")] == ["db_open_failed"]
    assert digest(tmp_path / "bonds.db") == before
    assert not (tmp_path / "legacy-bonds.db").exists() and not (tmp_path / "bonds.new.db").exists()


# AC-7 Stop during the import


@pytest.mark.parametrize("step", STEPS)
def test_FEAT236_AC7_TC15_stop_at_every_step(tmp_path, monkeypatch, step):
    from backend.src.features.maintenance import legacy_import

    class Killed(Exception):
        pass

    totals = ac3_old_file(tmp_path)

    def stop(name):
        if name == step:
            raise Killed(name)

    monkeypatch.setattr(legacy_import, "after_step", stop)
    with pytest.raises(Killed):
        start(tmp_path)
    monkeypatch.undo()
    start(tmp_path)
    start(tmp_path)
    assert (count(tmp_path, "holding"), count(tmp_path, "bond_position"), count(tmp_path, "goal")) == (5, 7, 2)
    assert (count(tmp_path, "monthly_payment"), count(tmp_path, "alert")) == (7, 0)  # no row twice
    assert rows(tmp_path, "SELECT sum(invested_minor) FROM holding")[0][0] == totals["invested"]
    assert rows(tmp_path, "SELECT sum(received_minor) FROM monthly_payment")[0][0] == totals["received"]
    assert count(tmp_path, "alert_prefs", NO_GOOGLE_KEY, file="legacy-bonds.db") == 0


def test_FEAT236_AC7_TC16_second_rename_is_finished(tmp_path, monkeypatch):
    from backend.src.features.maintenance import legacy_import

    ac3_old_file(tmp_path)

    def stop(name):
        if name == "between the renames":
            raise RuntimeError(name)

    monkeypatch.setattr(legacy_import, "after_step", stop)
    with pytest.raises(RuntimeError):
        start(tmp_path)
    monkeypatch.undo()
    assert not (tmp_path / "bonds.db").exists() and (tmp_path / "bonds.new.db").exists()
    start(tmp_path)
    assert sorted(p.name for p in tmp_path.glob("*.db")) == ["bonds.db", "legacy-bonds.db"]
    assert count(tmp_path, "holding") == 5


# XC-1 Only the engine opens the database files


def test_FEAT236_XC1_TC17_the_app_code_passes_the_check():
    r = subprocess.run(  # noqa: S603 - our own check script on the app's code
        ["/bin/bash", str(ROOT / "config/scripts/check_flutter_imports.sh"), str(ROOT / "apps/frontend/lib")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0, r.stdout + r.stderr


def test_FEAT236_XC1_TC18_flutter_code_never_names_a_database_file(tmp_path):
    lib = tmp_path / "lib/features/x/data/services"
    lib.mkdir(parents=True)
    (lib / "planted.dart").write_text("final f = 'legacy-bonds.db';\n", encoding="utf-8")
    r = subprocess.run(  # noqa: S603 - our own check script on a test folder
        ["/bin/bash", str(ROOT / "config/scripts/check_flutter_imports.sh"), str(tmp_path / "lib")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode != 0 and (r.stdout + r.stderr).count("planted.dart") == 1  # exactly one violation


# XC-2 Every old value is checked at the boundary


def test_FEAT236_XC2_TC19_bad_old_values_are_named_not_changed(tmp_path):
    old = Old(tmp_path)
    old.bought("Date Ltd", "INE701D0701", 10000, purchase_date="31-02-2026")
    old.bought("Text Ltd", "INE702D0701", "abc")
    old.close()
    before = rows(tmp_path, "SELECT * FROM bonds ORDER BY id")
    start(tmp_path)
    assert (count(tmp_path, "bond_position"), count(tmp_path, "watchlist_entry")) == (0, 0)  # unreadable is not missing
    assert sorted(rows(tmp_path, "SELECT title, message FROM alert")) == [
        (
            "Not brought over from the old app",
            f'Old bond {isin("INE701D0701")}: the purchase date "31-02-2026" is not a date. Please add it by hand.',
        ),
        (
            "Not brought over from the old app",
            f'Old bond {isin("INE702D0701")}: the amount "abc" is not a number. Please add it by hand.',
        ),
    ]
    assert rows(tmp_path, "SELECT * FROM bonds ORDER BY id", file="legacy-bonds.db") == before  # no value changed


# XC-3 No Google token stays


def test_FEAT236_XC3_TC20_no_token_byte_stays(tmp_path):
    ac3_old_file(tmp_path)
    start(tmp_path)
    data = (tmp_path / "legacy-bonds.db").read_bytes()
    assert all(("SECRET-" + k).encode() not in data for k in TOKENS)
    assert count(tmp_path, "alert_prefs", NO_GOOGLE_KEY, file="legacy-bonds.db") == 0  # the empty one too
    assert rows(tmp_path, "SELECT email_address FROM app_settings")[0][0] in (None, "")


# XC-4 The log tells the counts and nothing else


def test_FEAT236_XC4_TC21_first_start_event_without_values(tmp_path):
    old = Old(tmp_path)
    old.bought("Fit Ltd", "INE321C0701", 12345.67)
    old.bought("Bad Ltd", "INE000A0000X", 10000)
    old.goal("House", monthly=None)
    old.close()
    start(tmp_path)
    done = [e for e in events(tmp_path, "job_finished") if e.get("jobType") == "firstStart"]
    assert len(done) == 1 and done[0]["counts"]["notBroughtOver"] == 2 and done[0]["counts"]["holding"] == 1
    text = (tmp_path / "logs/engine.jsonl").read_text(encoding="utf-8")
    for value in (isin("INE321C0701"), "INE000A0000X", "Fit Ltd", "Bad Ltd", "House", "12345", "1234567"):
        assert value not in text, value


# XC-6 A kill at any moment


ONE_START = """
import sys
sys.path[:0] = [{apps!r}, {tools!r}]
from pathlib import Path
from backend.src.app import build
from backend.src.shared import logging as log
from backend.src.shared.config import Settings
log.start(Path({folder!r}), "INFO")
build(Settings.from_env({{"DKBT_DATA_DIR": {folder!r}}}), Path({changelog!r}))
"""


def test_FEAT236_XC6_TC23_kill_at_a_random_moment(tmp_path):
    """A real engine process is killed at 20 moments; each next start ends with the totals of an import without a kill."""
    import random
    import time

    def engine_for(folder):
        code = ONE_START.format(
            apps=str(ROOT / "apps"),
            tools=str(ROOT / "tools/db-changelog"),
            folder=str(folder),
            changelog=str(CHANGELOG),
        )
        return subprocess.Popen([sys.executable, "-c", code])  # noqa: S603 - this test's own start code

    calibrate = (
        tmp_path / "whole start"
    )  # how long one start takes here, so every kill falls inside a start (AGY S1013)
    calibrate.mkdir()
    ac3_old_file(calibrate)
    began = time.monotonic()
    engine_for(calibrate).wait()
    whole = time.monotonic() - began
    for run in range(20):
        folder = tmp_path / str(run)
        folder.mkdir()
        totals = ac3_old_file(folder)
        engine = engine_for(folder)
        time.sleep(random.uniform(0, whole))  # noqa: S311 - a test moment, not a secret
        engine.kill()
        engine.wait()
        start(folder)
        assert (count(folder, "holding"), count(folder, "bond_position"), count(folder, "goal")) == (5, 7, 2), run
        assert rows(folder, "SELECT sum(invested_minor) FROM holding")[0][0] == totals["invested"], run
        assert rows(folder, "SELECT sum(received_minor) FROM monthly_payment")[0][0] == totals["received"], run
        assert count(folder, "alert_prefs", NO_GOOGLE_KEY, file="legacy-bonds.db") == 0, run


# AC-8 Old rows that meet the new rules

OF_ISIN = (
    "FROM bond_position p JOIN bond_instrument i ON i.id = p.bond_instrument_id "
    "LEFT JOIN monthly_payment m ON m.holding_id = p.id WHERE i.isin = "
)


def test_FEAT236_AC8_TC24_finished_bond_limit_and_company_rule(tmp_path):
    old = Old(tmp_path)
    d = old.bought(
        "Delta Ltd",
        "INE444D0701",
        30000,
        qty=3,
        purchase_date="2024-01-10",
        start_date="2024-02-01",
        end_date="2026-02-01",
    )
    old.paid(d, "2025-12", 230.4)
    old.paid(d, "2026-01", 30230.4)
    old.bought("Beta Ltd", "INE222B0701", 250000.75, qty=2)
    old.bought("Alpha Ltd", "INE111A0701", 50000)
    old.bought("Alpha Ltd", "INE111A0702", 10000, qty=1, purchase_date="2026-05-10")
    old.watched("Alpha Ltd", "INE111A0703")
    old.close()
    start(tmp_path)
    last = rows(
        tmp_path,
        "SELECT m.payment_type, m.principal_minor, m.note, m.received_minor "
        + OF_ISIN
        + "'INE444D07013' ORDER BY m.payout_month DESC LIMIT 1",
    )
    assert last == [("maturityRedemption", 0, "From the old app; the principal was not recorded there", 3_023_040)]
    assert rows(tmp_path, "SELECT DISTINCT p.limit_override_minor " + OF_ISIN + "'INE222B07017'") == [(25_000_075,)]
    stays = "its company already has a bought bond that is not finished. Please add it by hand."
    assert sorted(rows(tmp_path, "SELECT title, message FROM alert")) == [
        ("Not brought over from the old app", f"Old bond INE111A07022: {stays}"),
        ("Not brought over from the old app", f"Old bond INE111A07030: {stays}"),
    ]
    assert count(tmp_path, "bonds", "isin IN ('INE111A07022', 'INE111A07030')", file="legacy-bonds.db") == 2
    assert count(tmp_path, "bond_instrument", "isin IN ('INE111A07022', 'INE111A07030')") == 0
    acknowledged = "SELECT DISTINCT p.limit_override_acknowledged_at " + OF_ISIN + "'INE222B07017'"
    assert rows(tmp_path, acknowledged)[0][0] is not None  # the import time


def test_FEAT236_AC8_TC25_finished_bond_without_payment_stays_unfinished(tmp_path):
    old = Old(tmp_path)
    old.bought(
        "Delta Ltd",
        "INE444D0701",
        30000,
        qty=3,
        purchase_date="2024-01-10",
        start_date="2024-02-01",
        end_date="2026-02-01",
    )
    old.close()
    start(tmp_path)
    assert count(tmp_path, "holding") == 1
    assert count(tmp_path, "monthly_payment", "payment_type = 'maturityRedemption'") == 0
    assert count(tmp_path, "v_bond_position", "has_final_exit") == 0  # it stays unfinished


def test_FEAT236_AC8_TC26_company_limit_boundary(tmp_path):
    old = Old(tmp_path)
    old.bought("At Ltd", "INE501K0701", 105_000.00, qty=105)  # 10,000,000 + 500,000 paise: the limit and its buffer
    old.bought("Over Ltd", "INE502K0701", 105_000.01, qty=105)
    old.close()
    start(tmp_path)
    got = dict(
        rows(
            tmp_path,
            "SELECT i.isin, p.limit_override_minor FROM bond_position p "
            "JOIN bond_instrument i ON i.id = p.bond_instrument_id",
        )
    )
    assert got == {isin("INE501K0701"): None, isin("INE502K0701"): 10_500_001}


def test_FEAT236_XC2_TC28_amount_zero_is_a_value_below_zero_stays(tmp_path):
    old = Old(tmp_path)
    old.bought("Zero Ltd", "INE777K0701", 0, qty=1)
    old.bought("Below Ltd", "INE777L0701", -0.01, qty=1)
    old.close()
    start(tmp_path)
    assert rows(tmp_path, "SELECT invested_minor FROM holding") == [(0,)]
    assert rows(tmp_path, "SELECT title, message FROM alert") == [
        (
            "Not brought over from the old app",
            f'Old bond {isin("INE777L0701")}: the amount "-0.01" is below 0. Please add it by hand.',
        )
    ]
    assert count(tmp_path, "bonds", f"isin = '{isin('INE777L0701')}'", file="legacy-bonds.db") == 1
