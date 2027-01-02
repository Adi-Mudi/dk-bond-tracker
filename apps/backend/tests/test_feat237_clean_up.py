"""Only What the Owner Keeps: a bond that nobody holds or watches goes, a bond in use never does (FEAT-237 XC-14)."""

import datetime as dt
import json
import sqlite3
import threading
import time
from contextlib import closing

import pytest
from backend.src.features.maintenance.service import first_start
from backend.src.features.sync import repository, statements, storing
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared.db import Database
from backend.src.shared.errors import UpstreamFailed
from stored import CHANGELOG, CRISIL, INDIA, ISIN, Phone, bond_a
from test_feat236_first_start import Old, isin, start
from test_feat237_store_upgrade import content, version_2  # noqa: F401 - a fixture

SAME_COMPANY, OTHER = "INE000X01242", "INE111X01230"
OF_THE_BOND = ("alert", "source_snapshot", "instrument_change", "instrument_rating", "bond_instrument")
HOUR = dt.timedelta(hours=1)
MS = dt.timedelta(milliseconds=1)
MANY_YEARS = dt.timedelta(days=3653)


@pytest.fixture
def phone(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    phone.step = dt.timedelta(0)
    return phone


def bond_of(phone, code=ISIN):
    found = phone.rows("SELECT id FROM bond_instrument WHERE isin = ?", code)
    return found[0][0] if found else None


def watch(phone, code=ISIN, broker="Grip"):
    entry = f"{code}{broker}".ljust(26, "P")
    phone.run(
        "INSERT INTO bond_position (id, bond_instrument_id, broker_name, saved_at) VALUES (?, ?, ?, 1)",
        entry,
        bond_of(phone, code),
        broker,
    )
    phone.run("INSERT INTO watchlist_entry (bond_position_id) VALUES (?)", entry)
    return entry


def buy(phone, entry):
    phone.run(
        "INSERT INTO holding (bond_position_id, purchase_on, quantity, invested_minor) VALUES (?, '2026-12-10', 1, 100)",
        entry,
    )


def look_up(phone, code=ISIN):
    """A bond with a row in every table that can name it."""
    phone.fetch(bond_a("indiabondinfo", CRISIL, isin=code), isin=code)
    phone.now += MS
    phone.fetch(bond_a("indiabondinfo", CRISIL, isin=code, series="II"), isin=code)
    phone.run(
        "INSERT INTO alert (id, alert_type, severity, direction, bond_instrument_id, message, raised_at)"
        " VALUES (?, 'ratingChange', 'Reminder', 'downgrade', ?, 'm', 1)",
        code.ljust(26, "A"),
        bond_of(phone, code),
    )
    assert all(rows_of(phone, bond_of(phone, code)).values())


def rows_of(phone, bond):
    names = {name: "id" if name == "bond_instrument" else "bond_instrument_id" for name in OF_THE_BOND}
    return {
        name: phone.rows(f"SELECT count(*) FROM {name} WHERE {key} = ?", bond)[0][0]  # noqa: S608 - fixed names
        for name, key in names.items()
    }


def remove(phone, entry, bond):
    """What Remove (FEAT-036) will do: one transaction, and the function at its end."""
    with phone.database.write() as conn:
        conn.execute("DELETE FROM watchlist_entry WHERE bond_position_id = ?", (entry,))
        conn.execute("DELETE FROM bond_position WHERE id = ?", (entry,))
        repository.drop_bond(conn, bond)


def remains(phone, code):
    """The files of the database that still hold the ISIN, and a write-ahead log that is not empty."""
    file = phone.database.file
    log = file.with_name("bonds.db-wal")
    found = [one.name for one in (file, log) if one.is_file() and code.encode() in one.read_bytes()]
    return found + (["log"] if log.is_file() and log.stat().st_size else [])


def refuse_delete(phone, table):
    phone.run(f"CREATE TRIGGER fault BEFORE DELETE ON {table} BEGIN SELECT RAISE(ABORT, 'a fault'); END")


@pytest.mark.parametrize(
    ("age", "stays"),
    [(23 * HOUR, True), (24 * HOUR, True), (24 * HOUR + MS, False), (-HOUR, True)],
    ids=["23 hours", "24 hours", "24 hours and 1 ms", "the clock went back"],
)
def test_FEAT237_XC14_TC95_a_bond_only_looked_up_goes_after_24_hours(phone, age, stays):
    look_up(phone)
    bond = bond_of(phone)
    phone.now += age
    phone.fetch(bond_a(isin=OTHER), isin=OTHER)
    left = rows_of(phone, bond)
    del left["source_snapshot"]  # they have their own rule: the raw answers of one day
    assert all(left.values()) if stays else not any(left.values())
    codes = [row[0] for row in phone.rows("SELECT issuer_code FROM issuer_company ORDER BY 1")]
    assert codes == (["000X", "111X"] if stays else ["111X"])
    assert bond_of(phone, OTHER)


@pytest.mark.parametrize(("age", "stays"), [(24 * HOUR, True), (24 * HOUR + MS, False)])
def test_FEAT237_XC14_TC95_a_bond_that_was_never_fetched_counts_from_its_first_day(phone, age, stays):
    with phone.database.write() as conn:
        storing.bond_with_only_its_isin(conn, ISIN)
    phone.now += age
    phone.fetch(bond_a(isin=OTHER), isin=OTHER)
    assert bool(bond_of(phone)) is stays


@pytest.mark.parametrize("failed", [False, True], ids=["stored", "failed"])
def test_FEAT237_XC14_TC95_the_bond_just_fetched_stays_and_the_others_go(phone, failed):
    look_up(phone)
    look_up(phone, OTHER)
    before = bond_of(phone)
    phone.now += 30 * HOUR
    if failed:
        with pytest.raises(UpstreamFailed):
            phone.fetch(nsdl=SourceFailed("timeout"))
    else:
        phone.fetch(bond_a())
    assert (bond_of(phone), bond_of(phone, OTHER)) == (before, None)


def test_FEAT237_XC14_TC95_a_failed_fetch_does_not_renew_the_24_hours(phone):
    look_up(phone)
    phone.now += 20 * HOUR
    with pytest.raises(UpstreamFailed):
        phone.fetch(nsdl=SourceFailed("timeout"))
    phone.now += 4 * HOUR + MS
    phone.fetch(bond_a(isin=OTHER), isin=OTHER)
    assert bond_of(phone) is None


@pytest.mark.parametrize(("age", "stays"), [(24 * HOUR, True), (24 * HOUR + MS, False)])
def test_FEAT237_XC14_TC95_another_time_zone_changes_nothing(phone, age, stays):
    look_up(phone)
    phone.now = (phone.now + age).astimezone(dt.timezone(-11 * HOUR))
    phone.fetch(bond_a(isin=OTHER), isin=OTHER)
    assert bool(bond_of(phone)) is stays


def test_FEAT237_XC14_TC96_a_bond_goes_only_with_its_last_entry(phone):
    look_up(phone)
    bond = bond_of(phone)
    first, second = watch(phone), watch(phone, broker="Zerodha")
    remove(phone, first, bond)
    assert all(rows_of(phone, bond).values())
    remove(phone, second, bond)
    assert not any(rows_of(phone, bond).values())
    assert phone.rows("SELECT * FROM issuer_company") == []


def test_FEAT237_XC14_TC96_a_company_goes_with_its_last_bond(phone):
    look_up(phone)
    look_up(phone, SAME_COMPANY)
    for code, left in ((ISIN, 1), (SAME_COMPANY, 0)):
        with phone.database.write() as conn:
            repository.drop_bond(conn, bond_of(phone, code))
        assert phone.rows("SELECT count(*) FROM issuer_company") == [(left,)]


@pytest.mark.parametrize("bought", [False, True], ids=["Watchlist", "Portfolio"])
def test_FEAT237_XC14_TC97_a_bond_in_use_stays_for_good(phone, bought):
    look_up(phone)
    entry = watch(phone)
    if bought:
        buy(phone, entry)
    phone.run("UPDATE bond_instrument SET last_fetched_at = NULL")
    kept = [name for name in OF_THE_BOND if name != "source_snapshot"]
    before = phone.content(*kept, "issuer_company", "bond_position", "watchlist_entry", "holding")
    with phone.database.write() as conn:
        repository.drop_bond(conn, bond_of(phone))
    storing.clean_up(phone.database, phone.now + MANY_YEARS)
    assert phone.content(*before) == before


@pytest.mark.parametrize("table", ["instrument_change", "instrument_rating", "bond_instrument", "issuer_company"])
def test_FEAT237_XC14_TC97_the_database_refuses_only_for_a_bond_in_use(phone, table):
    look_up(phone)
    entry = watch(phone)
    code = "B11" if table in ("instrument_change", "instrument_rating") else "CRUD"
    with pytest.raises(sqlite3.IntegrityError, match=code):
        phone.run(f"DELETE FROM {table}")  # noqa: S608 - fixed names
    phone.run("DELETE FROM watchlist_entry WHERE bond_position_id = ?", entry)
    phone.run("DELETE FROM bond_position WHERE id = ?", entry)
    for name in [*OF_THE_BOND, "issuer_company"]:
        phone.run(f"DELETE FROM {name}")  # noqa: S608 - fixed names
        if name == table:
            return


@pytest.mark.parametrize("table", [*OF_THE_BOND, "issuer_company"])
def test_FEAT237_XC14_TC98_a_fault_leaves_the_bond_whole_and_the_next_one_goes(phone, table, log_lines):
    look_up(phone)
    look_up(phone, OTHER)
    bond, other = bond_of(phone), bond_of(phone, OTHER)
    before = phone.content(*OF_THE_BOND[2:], "issuer_company")
    key = {"bond_instrument": "id", "issuer_company": "issuer_code"}.get(table, "bond_instrument_id")
    value = "000X" if table == "issuer_company" else bond
    phone.run(
        f"CREATE TRIGGER fault BEFORE DELETE ON {table} WHEN OLD.{key} = '{value}'"
        " BEGIN SELECT RAISE(ABORT, 'a fault'); END"
    )
    storing.clean_up(phone.database, phone.now + 30 * HOUR)
    assert rows_of(phone, bond)["bond_instrument"] == 1 and not any(rows_of(phone, other).values())
    after = phone.content(*before)
    assert all(row in before[name] for name in before for row in after[name])
    lines = log_lines()
    assert [json.loads(line)["event"] for line in lines.splitlines()].count("job_failed") == (
        2 if table == "source_snapshot" else 1
    )
    assert [word for word in (ISIN, bond, "Example") if word in lines] == []
    phone.run("DROP TRIGGER fault")
    storing.clean_up(phone.database, phone.now + 30 * HOUR)
    assert not any(rows_of(phone, bond).values())


def test_FEAT237_XC14_TC98_a_fault_that_undoes_everything_ends_only_its_own_bond(phone, log_lines):
    """As with a full storage: SQLite itself ends the transaction. The app is open, so another connection is too."""
    look_up(phone)
    look_up(phone, OTHER)
    phone.run("DELETE FROM source_snapshot")
    before = {name: [row for row in phone.content(name)[name] if bond_of(phone) in row] for name in OF_THE_BOND}
    phone.run(
        "CREATE TRIGGER fault BEFORE DELETE ON bond_instrument"
        f" WHEN OLD.isin = '{ISIN}' BEGIN SELECT RAISE(ROLLBACK, 'the first fault'); END"
    )
    with closing(phone.database.connect(read_only=True)) as other:
        other.execute("SELECT count(*) FROM bond_instrument").fetchone()
        storing.clean_up(phone.database, phone.now + 30 * HOUR)
        assert remains(phone, OTHER) == []
    assert bond_of(phone, OTHER) is None
    assert {name: [row for row in phone.content(name)[name] if bond_of(phone) in row] for name in before} == before
    failures = [line for line in log_lines().splitlines() if json.loads(line)["event"] == "job_failed"]
    assert ["the first fault" in line for line in failures] == [True]


def test_FEAT237_XC14_TC98_a_bond_fetched_after_the_list_was_read_stays(phone, monkeypatch):
    """After a fault the bonds go one by one, so a Fetch can come in between."""
    look_up(phone)
    look_up(phone, OTHER)
    phone.now += 30 * HOUR
    refuse_delete(phone, "issuer_company")
    drop = storing.drop_alone

    def late(database, bond, *more):
        phone.run("DROP TRIGGER IF EXISTS fault")
        phone.run("UPDATE bond_instrument SET last_fetched_at = ? WHERE isin = ?", storing.in_ms(phone.now), OTHER)
        return drop(database, bond, *more)

    monkeypatch.setattr(storing, "drop_alone", late)
    storing.clean_up(phone.database, phone.now)
    assert (bond_of(phone), bool(bond_of(phone, OTHER))) == (None, True)


def test_FEAT237_XC14_TC98_without_a_fault_all_bonds_go_in_one_transaction(phone, monkeypatch):
    look_up(phone)
    look_up(phone, OTHER)
    writes, write = [], Database.write
    monkeypatch.setattr(Database, "write", lambda *given: writes.append(1) or write(*given))
    assert storing.drop_unused_bonds(phone.database, storing.in_ms(phone.now + 30 * HOUR), None) == 2
    assert (len(writes), bond_of(phone), bond_of(phone, OTHER)) == (1, None, None)


def test_FEAT237_XC14_TC98_a_locked_database_is_asked_once_and_not_for_each_bond(phone, monkeypatch, log_lines):
    look_up(phone)
    look_up(phone, OTHER)
    asked = []

    def locked(*_):
        asked.append(1)
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(Database, "write", locked)
    storing.clean_up(phone.database, phone.now + 30 * HOUR)
    assert (len(asked), log_lines().count('"job_failed"')) == (2, 2)
    assert bond_of(phone) and bond_of(phone, OTHER)


def test_FEAT237_XC14_TC110_the_quiet_number_is_the_one_of_sqlite():
    assert storing.FILE_BUSY == sqlite3.SQLITE_BUSY


def events(lines):
    return [(one["event"], one["level"]) for one in map(json.loads, lines.splitlines())]


def test_FEAT237_XC14_TC109_a_clean_up_that_finds_the_file_busy_is_no_fault(phone, log_lines):
    """A save writes in the same moment: one quiet line, nothing is deleted, and the next clean-up does the work."""
    look_up(phone)
    look_up(phone, OTHER)
    kept, late = phone.content(*OF_THE_BOND), phone.now + 30 * HOUR
    before = len(log_lines().splitlines())
    with phone.database.write():
        storing.clean_up(phone.database, late)
    lines = "\n".join(log_lines().splitlines()[before:])
    assert events(lines) == [("job_postponed", "INFO")]
    assert "locked" not in lines  # the speed test takes this word for a fault
    assert phone.content(*OF_THE_BOND) == kept
    storing.clean_up(phone.database, late)
    assert (bond_of(phone), bond_of(phone, OTHER)) == (None, None)


@pytest.mark.parametrize(
    "code", ["SQLITE_LOCKED", "SQLITE_FULL", "SQLITE_IOERR", "SQLITE_CORRUPT", "SQLITE_READONLY", None]
)
def test_FEAT237_XC14_TC110_every_other_fault_of_the_file_stays_an_error(phone, monkeypatch, log_lines, code):
    """Also one that says the same words: only the number SQLITE_BUSY is quiet."""
    look_up(phone)
    fault = sqlite3.OperationalError("database is locked")
    if code:
        fault.sqlite_errorcode = getattr(sqlite3, code)

    def broken(*_):
        raise fault

    before = len(log_lines().splitlines())
    monkeypatch.setattr(Database, "write", broken)
    storing.clean_up(phone.database, phone.now + 30 * HOUR)
    assert events("\n".join(log_lines().splitlines()[before:])) == [("job_failed", "ERROR")] * 2


def test_FEAT237_XC14_TC110_a_busy_file_hides_no_fault_of_the_other_step(phone, monkeypatch, log_lines):
    look_up(phone)
    refuse_delete(phone, "issuer_company")
    clear = storing.clear_snapshots

    def busy(*given):
        with phone.database.write():
            return clear(*given)

    before = len(log_lines().splitlines())
    monkeypatch.setattr(storing, "clear_snapshots", busy)
    storing.clean_up(phone.database, phone.now + 30 * HOUR)
    assert sorted(events("\n".join(log_lines().splitlines()[before:]))) == [
        ("job_failed", "ERROR"),
        ("job_postponed", "INFO"),
    ]


def test_FEAT237_XC14_TC110_a_file_busy_after_a_fault_does_not_hide_that_fault(phone, monkeypatch, log_lines):
    """After a fault the bonds go one by one, and a save can come before each of them."""
    look_up(phone)
    look_up(phone, OTHER)
    refuse_delete(phone, "issuer_company")
    drop = storing.drop_alone

    def busy(*given):
        with phone.database.write():
            return drop(*given)

    before = len(log_lines().splitlines())
    monkeypatch.setattr(storing, "drop_alone", busy)
    storing.clean_up(phone.database, phone.now + 30 * HOUR)
    lines = "\n".join(log_lines().splitlines()[before:])
    assert events(lines) == [("job_failed", "ERROR"), ("job_postponed", "INFO")]
    assert "a fault" in lines and "locked" not in lines
    assert bond_of(phone) and bond_of(phone, OTHER)


def test_FEAT237_XC14_TC110_a_fetch_that_finds_the_file_busy_stays_an_error(phone, log_lines):
    """Only the clean-up is quiet: a Fetch that cannot be stored is a fault."""
    before = len(log_lines().splitlines())
    with phone.database.write(), pytest.raises(sqlite3.OperationalError, match="locked"):
        phone.fetch(bond_a("indiabondinfo", CRISIL))
    assert ("job_failed", "ERROR") in events("\n".join(log_lines().splitlines()[before:]))


class Clock:
    """The time that runs on, also when the clock of the phone is changed."""

    def __init__(self, monkeypatch):
        self.at = 1000.0
        monkeypatch.setattr(storing, "steady_seconds", lambda: self.at)


def last_events(log_lines, turns, clean):
    """What each of these clean-ups writes."""
    out = []
    for _ in range(turns):
        before = len(log_lines().splitlines())
        clean()
        out.append(events("\n".join(log_lines().splitlines()[before:])))
    return out


QUIET, LOUD = [("job_postponed", "INFO")], [("job_failed", "ERROR")]


def test_FEAT237_XC14_TC124_a_lock_that_stays_becomes_an_error(phone, monkeypatch, log_lines):
    """Three clean-ups in a row over more than a minute: no save is that long. The next good one starts again."""
    look_up(phone)
    clock, late = Clock(monkeypatch), phone.now + 30 * HOUR

    def clean():
        storing.clean_up(phone.database, late)
        clock.at += 31

    with phone.database.write():
        assert last_events(log_lines, 5, clean) == [QUIET, QUIET, LOUD, LOUD, LOUD]
    assert "database is locked" in log_lines().splitlines()[-1]
    clean()
    assert bond_of(phone) is None
    with phone.database.write():
        assert last_events(log_lines, 3, clean) == [QUIET, QUIET, LOUD]


def test_FEAT237_XC14_TC124_the_clock_goes_on_while_the_phone_sleeps(monkeypatch):
    """The hours between two Syncs are mostly sleep; a clock that stands still would call them one minute."""
    monkeypatch.setattr(storing.time, "clock_gettime", lambda which: which)
    assert storing.steady_seconds() == time.CLOCK_BOOTTIME


def test_FEAT237_XC14_TC124_many_saves_at_once_are_no_error(phone, monkeypatch, log_lines):
    """A Sync stores many bonds in a few seconds, and each has its clean-up."""
    clock, late = Clock(monkeypatch), phone.now + 30 * HOUR

    def clean():
        storing.clean_up(phone.database, late)
        clock.at += 1

    with phone.database.write():
        assert last_events(log_lines, 20, clean) == [QUIET] * 20


@pytest.mark.parametrize(
    "pauses, last",
    [
        ((59, 1), QUIET),  # exactly 60 seconds after the first one
        ((59, 1.001), LOUD),
        ((61,), QUIET),  # only two, however late the second one is
        ((1, 9 * 3600), QUIET),  # two in one Sync, and one 9 hours later: between them the file can have been free
        ((1, 600), LOUD),  # exactly ten minutes after the one before
        ((1, 600.001), QUIET),
        ((1, 9 * 3600, 61), QUIET),  # the later Sync counts from its own first one
        ((1, 9 * 3600, 30, 31), LOUD),
        ((9 * 3600, 1, 1), QUIET),  # three in one Sync, long after an older one
        ((9 * 3600,) * 5, QUIET),
    ],
)
def test_FEAT237_XC14_TC124_only_three_close_ones_over_a_minute_are_an_error(
    phone, monkeypatch, log_lines, pauses, last
):
    """More than 60 seconds since the first one, at least three, and never more than ten minutes between two of them."""
    clock, late = Clock(monkeypatch), phone.now + 30 * HOUR
    rest = [*pauses, 0]

    def clean():
        storing.clean_up(phone.database, late)
        clock.at += rest.pop(0)

    with phone.database.write():
        assert last_events(log_lines, len(rest), clean) == [QUIET] * len(pauses) + [last]


def test_FEAT237_XC14_TC97_a_bond_in_use_is_not_even_on_the_list(phone):
    look_up(phone)
    look_up(phone, OTHER)
    watch(phone)
    with closing(phone.database.connect(read_only=True)) as conn:
        found = repository.unused_bonds(conn, storing.in_ms(phone.now + 30 * HOUR))
    assert found == [bond_of(phone, OTHER)]


@pytest.mark.parametrize("late", ["a Fetch", "a Save after a failed Fetch"])
def test_FEAT237_XC14_TC98_a_writer_that_waits_for_the_clean_up_makes_the_bond_again(phone, late):
    look_up(phone)
    first, answers = bond_of(phone), []

    def save():
        with phone.database.write() as conn:
            answers.append(storing.bond_with_only_its_isin(conn, ISIN))

    write = (lambda: answers.append(phone.fetch(bond_a()))) if late == "a Fetch" else save
    waiting = threading.Thread(target=write)
    with phone.database.write() as conn:
        repository.drop_bond(conn, first)
        waiting.start()
        time.sleep(0.5)
        assert (waiting.is_alive(), answers) == (True, [])
    waiting.join(10)
    assert len(answers) == 1
    assert bond_of(phone) not in (None, first)
    assert phone.rows("PRAGMA foreign_key_check") == []


def test_FEAT237_XC14_TC98_a_fault_inside_remove_undoes_the_whole_remove(phone):
    look_up(phone)
    entry, bond = watch(phone), bond_of(phone)
    tables = (*OF_THE_BOND, "issuer_company", "bond_position", "watchlist_entry")
    before = phone.content(*tables)
    refuse_delete(phone, "instrument_rating")
    with pytest.raises(sqlite3.IntegrityError, match="a fault"):
        remove(phone, entry, bond)
    assert phone.content(*tables) == before


@pytest.mark.parametrize("broken", ["clear_snapshots", "unused_bonds"])
def test_FEAT237_XC14_TC98_the_two_cleanings_fail_alone_and_the_fetch_answers(phone, monkeypatch, broken):
    look_up(phone)
    phone.now += 30 * HOUR
    old_snapshots = phone.rows("SELECT count(*) FROM source_snapshot")
    monkeypatch.setattr(repository, broken, lambda *_: 1 // 0)
    assert phone.fetch(bond_a(isin=OTHER), isin=OTHER).facts.company == "Example Finance Limited"
    if broken == "clear_snapshots":
        assert bond_of(phone) is None
    else:
        assert bond_of(phone)
        assert phone.rows("SELECT count(*) FROM source_snapshot") < old_snapshots


@pytest.mark.parametrize("broken", ["check", "store"])
def test_FEAT237_XC14_TC98_a_fetch_that_cannot_be_stored_cleans_too(phone, monkeypatch, broken):
    """The first fault reaches the caller, one failed run is written, and the old bond that was only looked up goes."""

    def fault(*_args):
        raise RuntimeError(broken)

    look_up(phone)
    phone.now += dt.timedelta(days=1) + MS
    runs = phone.rows("SELECT count(*) FROM fetch_run")[0][0]
    with monkeypatch.context() as patch:
        patch.setattr(*((storing, "check") if broken == "check" else (repository, "store_ratings")), fault)
        with pytest.raises(RuntimeError, match=broken):
            phone.fetch(bond_a("indiabondinfo", isin=OTHER), isin=OTHER)
    added = phone.rows("SELECT run_outcome, error_code FROM fetch_run ORDER BY started_at")[runs:]
    assert [tuple(row) for row in added] == [("failed", "internalError")]
    assert (bond_of(phone), bond_of(phone, OTHER)) == (None, None)


def test_FEAT237_XC14_TC99_the_function_knows_every_table_that_names_a_bond(phone):
    tables = [row[0] for row in phone.rows("SELECT name FROM sqlite_schema WHERE type = 'table'")]
    naming = {
        table
        for table in tables
        for link in phone.rows(f"SELECT \"table\" FROM pragma_foreign_key_list('{table}')")  # noqa: S608 - names of the schema
        if link[0] == "bond_instrument"
    }
    assert naming - {"bond_position"} == set(OF_THE_BOND) - {"bond_instrument"}  # TC95 sees that all of them are empty
    assert set(statements.TABLES_OF_A_BOND) | {"alert"} == naming - {"bond_position"}  # alert: shared/db/alert_rows.py


def test_FEAT237_XC14_TC99_a_later_fetch_is_a_first_fetch(phone):
    look_up(phone)
    first = bond_of(phone)
    with phone.database.write() as conn:
        repository.drop_bond(conn, first)
    found = phone.fetch(bond_a(maturity_on=None))
    assert bond_of(phone) not in (None, first)
    assert (found.facts.maturity_on, found.stale) == (None, False)
    assert phone.rows("SELECT count(*) FROM instrument_change") == [(0,)]


def test_FEAT237_XC14_TC100_nothing_of_the_bond_is_left_in_the_bytes_of_the_file(phone):
    """Another connection is open, as in the app: closing the last one would empty the log by itself."""
    look_up(phone)
    with closing(phone.database.connect(read_only=True)) as other:
        other.execute("SELECT count(*) FROM bond_instrument").fetchone()
        storing.clean_up(phone.database, phone.now + 30 * HOUR)
        assert remains(phone, ISIN) == []


def test_FEAT237_XC14_TC100_a_reader_at_the_same_moment_is_no_fault(phone, log_lines):
    look_up(phone)
    with closing(phone.database.connect(read_only=True)) as reader:
        reader.execute("BEGIN")
        reader.execute("SELECT count(*) FROM bond_instrument").fetchone()
        began = dt.datetime.now(dt.UTC)
        storing.clean_up(phone.database, phone.now + 30 * HOUR)
        assert dt.datetime.now(dt.UTC) - began < dt.timedelta(seconds=2)
    assert bond_of(phone) is None
    assert "job_failed" not in log_lines()


def test_FEAT237_XC14_TC100_the_log_cannot_be_emptied_inside_a_transaction(phone):
    """Why the emptying comes after the COMMIT (audit E49, R4)."""
    phone.run("CREATE TABLE only_here (a)")
    with (
        pytest.raises(sqlite3.OperationalError, match="locked"),
        phone.database.write() as conn,
    ):
        conn.execute("INSERT INTO only_here VALUES (1)")
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")


NO_DAY, PART, REFUSED = (isin(f"INE10{n}A0701") for n in (3, 4, 6))


def old_app_alerts(folder, monkeypatch):
    """After a real import: two bonds came in incomplete, one was refused; each has an alert without a link."""
    old_file(folder)
    first_start(Database(folder / "bonds.db", CHANGELOG))
    phone = Phone(folder, monkeypatch)
    phone.step = dt.timedelta(0)
    return phone, alerts_of(phone)


def alerts_of(phone):
    return dict(phone.rows("SELECT id, message FROM alert WHERE bond_instrument_id IS NULL"))


def test_FEAT237_XC14_TC107_the_alert_to_complete_a_bond_goes_with_the_bond(tmp_path, monkeypatch):
    phone, before = old_app_alerts(tmp_path, monkeypatch)
    begins = f"{NO_DAY} came in as a Watchlist entry: "
    mine = [key for key, message in before.items() if message.startswith(begins)]
    assert (len(mine), sum(PART in message for message in before.values())) == (1, 1)
    bond = bond_of(phone, NO_DAY)
    (entry,) = phone.rows("SELECT id FROM bond_position WHERE bond_instrument_id = ?", bond)[0]
    remove(phone, entry, bond)
    phone.database.empty_log()
    assert alerts_of(phone) == {key: message for key, message in before.items() if key not in mine}
    assert NO_DAY.encode() not in phone.database.file.read_bytes()
    assert PART.encode() in phone.database.file.read_bytes()


def test_FEAT237_XC14_TC107_the_alert_to_complete_a_bond_in_use_stays(tmp_path, monkeypatch):
    phone, before = old_app_alerts(tmp_path, monkeypatch)
    with phone.database.write() as conn:
        repository.drop_bond(conn, bond_of(phone, NO_DAY))
    storing.clean_up(phone.database, phone.now + MANY_YEARS)
    assert alerts_of(phone) == before


def test_FEAT237_XC14_TC107_the_task_to_add_a_refused_bond_stays_after_a_look_up(tmp_path, monkeypatch):
    phone, before = old_app_alerts(tmp_path, monkeypatch)
    assert [message for message in before.values() if message.startswith(f"Old bond {REFUSED}: ")] != []
    look_up(phone, REFUSED)
    storing.clean_up(phone.database, phone.now + 30 * HOUR)
    assert bond_of(phone, REFUSED) is None
    assert alerts_of(phone) == before


@pytest.mark.parametrize(
    ("title", "message"),
    [
        ("Not brought over from the old app", f"{ISIN} came in as a Watchlist entry: x"),
        ("Please complete this bond", f"{ISIN} is due: x"),
        ("Please complete this bond", f"{OTHER} came in as a Watchlist entry: {ISIN} came in as a Watchlist entry: x"),
        ("Please complete this bond", f"{ISIN.lower()} came in as a Watchlist entry: x"),
    ],
    ids=["another title", "other words", "another bond", "not exactly this ISIN"],
)
def test_FEAT237_XC14_TC107_only_exactly_this_alert_goes(phone, title, message):
    look_up(phone)
    phone.run(
        "INSERT INTO alert (id, alert_type, severity, title, message, raised_at)"
        " VALUES (?, 'fetchFailed', 'Reminder', ?, ?, 1)",
        "Z" * 26,
        title,
        message,
    )
    storing.clean_up(phone.database, phone.now + 30 * HOUR)
    assert bond_of(phone) is None
    assert alerts_of(phone) == {"Z" * 26: message}


def old_file(folder):
    """Bought, watched, matured, incomplete, and three that are refused."""
    old = Old(folder)
    paid = old.bought("Paid Ltd", "INE101A0701", 10000, rating="BB/STABLE", rating_agency="CARE")
    old.paid(paid, "2026-02", 384.38)
    old.bought("Matured Ltd", "INE102A0701", 20000, end_date="2026-06-01")
    old.bought("No Day Ltd", "INE103A0701", 30000, purchase_date=None)
    old.bought("Part Ltd", "INE104A0701", 30000, qty=1.5)
    old.watched("Watched Ltd", "INE105A0701")
    old.bought("Date Ltd", "INE106A0701", 10000, purchase_date="31-02-2026")
    old.bought("Text Ltd", "INE107A0701", "abc")
    old.bought("Wrong Ltd", "INE000000000", 10000)
    old.goal("House")
    old.close()
    return {isin(f"INE10{n}A0701") for n in range(1, 6)}


def owned(file):
    tables = content(file)
    return {name: rows for name, rows in tables.items() if name not in ("fetch_run", "source_snapshot", "job_run")}


def test_FEAT237_XC14_TC101_no_bond_of_the_old_app_is_ever_lost(tmp_path, monkeypatch):
    kept = old_file(tmp_path)
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    first_start(database)
    before = owned(database.file)
    assert {row["isin"] for row in before["bond_instrument"]} == kept
    with closing(database.connect()) as conn:
        conn.execute("UPDATE bond_instrument SET last_fetched_at = NULL WHERE rowid % 2")
    before = owned(database.file)
    start(tmp_path)
    phone = Phone(tmp_path, monkeypatch)
    phone.now = dt.datetime(2036, 12, 26, 12, tzinfo=INDIA)
    phone.fetch(bond_a(isin=OTHER), isin=OTHER)
    phone.now += 30 * HOUR
    start(tmp_path)
    storing.clean_up(phone.database, phone.now)
    assert bond_of(phone, OTHER) is None
    assert owned(database.file) == before


def test_FEAT237_XC14_TC101_an_upgrade_keeps_every_bond_in_use(version_2, monkeypatch):  # noqa: F811 - the fixture
    file = version_2 / "bonds.db"
    first_start(Database(file, CHANGELOG))
    before = owned(file)
    in_use = {row["bond_instrument_id"] for row in before["bond_position"]}
    assert (len(before["bond_instrument"]), len(in_use)) == (40, 12)
    storing.clean_up(Database(file, CHANGELOG), dt.datetime(2036, 12, 26, tzinfo=INDIA))
    after = owned(file)
    for name in ("instrument_rating", "instrument_change"):
        assert after[name] == [row for row in before[name] if row["bond_instrument_id"] in in_use]
    assert after["bond_instrument"] == [row for row in before["bond_instrument"] if row["id"] in in_use]
    for name in ("bond_position", "watchlist_entry", "holding", "monthly_payment", "goal"):
        assert after[name] == before[name]


def test_FEAT237_XC14_TC102_the_start_cleans_once_and_a_fault_does_not_stop_it(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    look_up(phone)
    phone.now += 30 * HOUR
    refuse_delete(phone, "bond_instrument")
    assert start(tmp_path) is not None
    assert bond_of(phone)
    phone.run("DROP TRIGGER fault")
    start(tmp_path)
    assert bond_of(phone) is None
