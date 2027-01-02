"""FEAT-236 XC-2 and spec §5 step 3: old values the engine cannot read stay in legacy-bonds.db, each named in an Alert,
and never stop the import; a database error leaves no half-made file (findings of the AGY audit S1013)."""

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

import identity_help
from backend.src.app import main
from backend.src.shared import logging as log
from test_feat236_first_start import CHANGELOG, Old, count, digest, events, isin, rows, start

STAY = "Not brought over from the old app"


def alerts(folder):
    return sorted(rows(folder, "SELECT title, message FROM alert"))


def test_goal_with_an_unreadable_amount_or_wrong_dates_stays(tmp_path):
    old = Old(tmp_path)
    old.goal("Text", monthly="abc")
    old.goal("Blank", monthly="")
    old.goal("Backwards", start="2030-01-01", end="2026-01-01")
    old.goal("Fine")
    old.close()
    start(tmp_path)
    assert count(tmp_path, "goal") == 1
    assert alerts(tmp_path) == [
        (STAY, "Old goal Backwards: the end date is not after the start date. Please add it by hand."),
        (STAY, "Old goal Blank: the monthly amount is missing. Please add it by hand."),
        (STAY, 'Old goal Text: the monthly amount "abc" is not a number. Please add it by hand.'),
    ]


def test_FEAT236_AC4_TC8_an_old_goal_of_more_than_732_months_stays(tmp_path):
    old = Old(tmp_path)
    old.goal("Longest", start="2000-01-01", end="2060-12-31")
    old.goal("Too long", start="1990-01-01", end="2060-12-31")
    old.close()
    start(tmp_path)
    assert rows(tmp_path, "SELECT goal_name FROM goal") == [("Longest",)]
    assert alerts(tmp_path) == [(STAY, "Old goal Too long: it has more than 732 months. Please add it by hand.")]
    assert count(tmp_path, "financial_goals", "name = 'Too long'", file="legacy-bonds.db") == 1


def test_not_a_number_infinity_and_a_text_coupon_stay(tmp_path):
    old = Old(tmp_path)
    old.bought("Nan Ltd", "INE801N0701", "NaN")
    old.bought("Inf Ltd", "INE802N0701", "inf")
    old.bought("Coupon Ltd", "INE803N0701", 10000, coupon_pct="abc")
    old.bought("Fine Ltd", "INE804N0701", 10000)
    old.close()
    start(tmp_path)
    assert count(tmp_path, "holding") == 1
    assert alerts(tmp_path) == [
        (STAY, f'Old bond {isin("INE801N0701")}: the amount "NaN" is not a number. Please add it by hand.'),
        (STAY, f'Old bond {isin("INE802N0701")}: the amount "inf" is not a number. Please add it by hand.'),
        (STAY, f'Old bond {isin("INE803N0701")}: the coupon "abc" is not a number. Please add it by hand.'),
    ]


def test_a_paid_payment_that_cannot_be_read_keeps_its_bond_in_the_old_file(tmp_path):
    old = Old(tmp_path)
    b = old.bought("Ledger Ltd", "INE805N0701", 10000)
    old.paid(b, "2026-02", 100)
    old.paid(b, "2026-03", "abc")
    old.close()
    start(tmp_path)
    assert (count(tmp_path, "holding"), count(tmp_path, "monthly_payment")) == (0, 0)
    assert alerts(tmp_path) == [
        (
            STAY,
            f'Old bond {isin("INE805N0701")}: a paid payment of the month "2026-03" cannot be read. Please add it by hand.',
        )
    ]
    assert count(tmp_path, "payment_ledger", f"bond_id = {b}", file="legacy-bonds.db") == 2


def test_a_date_with_other_text_after_it_is_not_a_date(tmp_path):
    old = Old(tmp_path)
    old.bought("Tail Ltd", "INE806N0701", 10000, purchase_date="2026-01-01XYZ")
    old.close()
    start(tmp_path)
    assert alerts(tmp_path) == [
        (
            STAY,
            f'Old bond {isin("INE806N0701")}: the purchase date "2026-01-01XYZ" is not a date. Please add it by hand.',
        )
    ]


def test_one_paisa_after_tax_keeps_its_type_and_tax_is_a_ninth(tmp_path):
    old = Old(tmp_path)
    b = old.bought("Paisa Ltd", "INE807N0701", 10000)
    old.paid(b, "2026-02", 0.01)
    old.paid(b, "2026-03", 9)
    old.add("payment_ledger", bond_id=b, month="2026-04", amount=50, paid=1, tds_applied=0)
    old.close()
    start(tmp_path)
    got = rows(
        tmp_path,
        "SELECT payout_month, payment_type, tds_minor, received_minor, cycle_number FROM monthly_payment ORDER BY 1",
    )
    assert got == [
        ("2026-02", "interestAfterTds", 0, 1, 1),
        ("2026-03", "interestAfterTds", 100, 900, 2),
        ("2026-04", "grossInterest", 0, 5000, 3),
    ]


def test_a_database_error_in_the_import_changes_nothing(tmp_path, monkeypatch):
    from backend.src.features.maintenance import legacy_import

    old = Old(tmp_path)
    old.bought("Disk Ltd", "INE808N0701", 10000)
    old.close()
    before = digest(tmp_path / "bonds.db")

    def disk_full(old, new):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(legacy_import, "copy_rows", disk_full)
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    try:
        assert main(CHANGELOG) == 3  # the app shows the fault screen
    finally:
        log.stop()
    assert [e["excType"] for e in events(tmp_path, "db_open_failed")] == ["OperationalError"]
    assert digest(tmp_path / "bonds.db") == before
    assert sorted(p.name for p in tmp_path.glob("bonds*")) == ["bonds.db"]


def test_a_wrong_paise_total_fails_the_check(tmp_path, monkeypatch):
    """The payment count agrees but the totals do not: the check of legacy import §2 step 4 still stops the import."""
    from backend.src.features.maintenance import legacy_import, rules

    old = Old(tmp_path)
    b = old.bought("Total Ltd", "INE809N0701", 10000)
    old.paid(b, "2026-02", 384.38)
    old.close()
    before = digest(tmp_path / "bonds.db")
    real = rules.paise
    monkeypatch.setattr(rules, "paise", lambda v: real(v) + (1 if str(v) == "384.38" else 0))  # the copy rounds wrong
    original_check = legacy_import.check

    def check_with_true_paise(o, n, left):
        monkeypatch.setattr(rules, "paise", real)
        original_check(o, n, left)

    monkeypatch.setattr(legacy_import, "check", check_with_true_paise)
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    try:
        assert main(CHANGELOG) == 3
    finally:
        log.stop()
    assert digest(tmp_path / "bonds.db") == before
    assert sorted(p.name for p in tmp_path.glob("bonds*")) == ["bonds.db"]


def test_a_taken_port_stops_the_engine_after_a_safe_start(tmp_path, monkeypatch):
    """Spec §5 step 8: the import and the database are done and safe; the engine stops, the app shows the fault."""
    import socket

    old = Old(tmp_path)
    old.bought("Port Ltd", "INE810N0701", 10000)
    old.close()
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
        monkeypatch.setenv("DKBT_PORT", str(taken.getsockname()[1]))
        identity_help.give(tmp_path)
        try:
            assert main(CHANGELOG) == 4
        finally:
            log.stop()
    assert (tmp_path / "run/stopped").exists()
    assert count(tmp_path, "holding") == 1
    assert sorted(p.name for p in tmp_path.glob("*.db")) == ["bonds.db", "legacy-bonds.db"]


def test_the_old_file_is_read_with_the_same_queries_for_1_or_60_bonds(tmp_path, monkeypatch):
    """Kit 10.4: no query per row on the old file (N+1)."""
    from backend.src.features.maintenance import legacy_import

    real = legacy_import.copy_rows
    seen: list[int] = []

    def counted(old, new):
        statements: list[str] = []
        old.set_trace_callback(statements.append)
        try:
            return real(old, new)
        finally:
            old.set_trace_callback(None)
            seen.append(len(statements))

    monkeypatch.setattr(legacy_import, "copy_rows", counted)
    for n in (1, 60):
        folder = tmp_path / str(n)
        folder.mkdir()
        old = Old(folder)
        for b in range(n):
            bond = old.bought(f"Company {b:03d} Ltd", f"INE{b:03d}Q0701", 10000)
            old.paid(bond, "2026-02", 100)
        old.close()
        start(folder)
        assert count(folder, "holding") == n
    assert seen[0] == seen[1]


def test_an_earlier_safety_copy_is_kept_not_overwritten(tmp_path):
    first = Old(tmp_path)
    first.bought("First Ltd", "INE811N0701", 10000)
    first.close()
    start(tmp_path)
    earlier = digest(tmp_path / "legacy-bonds.db")
    (tmp_path / "bonds.db").unlink()
    second = Old(tmp_path)
    second.bought("Second Ltd", "INE812N0701", 10000)
    second.close()
    start(tmp_path)
    copies = sorted(tmp_path.glob("legacy-bonds-*.db"))
    assert len(copies) == 1 and digest(copies[0]) == earlier


def test_invested_total_is_checked_before_the_commit(tmp_path, monkeypatch):
    """Kimi S1013: a wrong invested amount is caught by the check, nothing changes."""
    from backend.src.features.maintenance import legacy_import

    old = Old(tmp_path)
    old.bought("Invested Ltd", "INE813N0701", 10000)
    old.close()
    before = digest(tmp_path / "bonds.db")
    real = legacy_import.copy_rows

    def wrong_invested(o, n):
        left = real(o, n)
        n.execute("UPDATE holding SET invested_minor = invested_minor + 1")
        return left

    monkeypatch.setattr(legacy_import, "copy_rows", wrong_invested)
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    try:
        assert main(CHANGELOG) == 3
    finally:
        log.stop()
    assert digest(tmp_path / "bonds.db") == before
    assert sorted(p.name for p in tmp_path.glob("bonds*")) == ["bonds.db"]


def test_an_unreadable_master_maturity_falls_back_to_the_bond_own_date(tmp_path):
    old = Old(tmp_path)
    old.bought("Master Ltd", "INE814N0701", 10000, maturity_date="2030-06-30")
    old.add("bond_master", isin=isin("INE814N0701"), maturity="soon")
    old.close()
    start(tmp_path)
    assert rows(tmp_path, "SELECT maturity_on FROM bond_instrument") == [("2030-06-30",)]
    assert alerts(tmp_path) == []


def test_a_set_aside_copy_loses_its_google_keys_too(tmp_path):
    first = Old(tmp_path)
    first.bought("First Ltd", "INE815N0701", 10000)
    first.close()
    start(tmp_path)
    (tmp_path / "bonds.db").unlink()
    with sqlite3.connect(tmp_path / "legacy-bonds.db") as c:  # a copy whose key removal never ran (a stop)
        c.execute("INSERT INTO alert_prefs (key, value) VALUES ('gmail_refresh_token', 'x')")
    second = Old(tmp_path)
    second.bought("Second Ltd", "INE816N0701", 10000)
    second.close()
    start(tmp_path)
    for copy in tmp_path.glob("legacy-bonds*.db"):
        assert count(tmp_path, "alert_prefs", "key LIKE 'gmail%'", file=copy.name) == 0
