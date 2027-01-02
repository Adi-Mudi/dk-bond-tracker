import datetime as dt
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
from collections import namedtuple
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

import identity_help
import migrate
from backend.src.app import main
from backend.src.features.maintenance.service import first_start
from backend.src.features.sync.evidence import shown
from backend.src.features.sync.grades import GRADES, low_grade
from backend.src.features.sync.repository import read_bond, read_ratings
from backend.src.features.sync.rules import grade
from backend.src.shared import logging as log
from backend.src.shared.db import Database, StorageFull
from stored import Phone, bond_a, rated

CHANGELOG = ROOT / "db/on-device"
NOW = 1_780_000_000_000
AGENCIES = ("crisil", "icra", "care", "acuite", "indiaRatings", "other")
Space = namedtuple("Space", "total used free")
STOPPED_HALFWAY = """
import resource, signal, sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from backend.src.shared.db import Database
signal.signal(signal.SIGXFSZ, getattr(signal, sys.argv[5]))
resource.setrlimit(resource.RLIMIT_FSIZE, (int(sys.argv[6]), resource.RLIM_INFINITY))
Database(Path(sys.argv[3]), Path(sys.argv[4])).prepare()
"""


def uid(kind, n=0):
    return f"{kind}{n:0{26 - len(kind)}d}"


def add(conn, table, **values):
    marks = ", ".join("?" * len(values))
    conn.execute(f"INSERT INTO {table} ({', '.join(values)}) VALUES ({marks})", list(values.values()))  # noqa: S608 - names from this file


def older(folder, *left_out):
    """The change sets before the first version that is left out."""
    changelog = folder / ("without_" + "_".join(left_out))
    later = [one.name for one in CHANGELOG.glob("v*") if one.name >= min(left_out)]
    shutil.copytree(CHANGELOG, changelog, ignore=shutil.ignore_patterns(*later))
    return changelog


def add_bond(conn, n):
    code = f"X{n:03d}"
    from_old_app = n < 10
    add(conn, "issuer_company", id=uid("C", n), issuer_code=code, company_name=f"Company {n} Limited")
    add(
        conn,
        "bond_instrument",
        id=uid("B", n),
        isin=f"INE{code}01011",
        issuer_company_id=uid("C", n),
        coupon_percent=95_000 + n,
        maturity_on="2032-01-19",
        credit_rating="AA" if n % 2 == 0 else None,
        rating_agency=AGENCIES[n % 6] if n % 4 == 0 else None,
        field_sources='{"all": "oldApp"}' if from_old_app else '{"rating": "nse"}',
        last_fetched_at=NOW + n,
    )


def add_owner_rows(conn):
    for n in range(12):
        add(
            conn,
            "bond_position",
            id=uid("P", n),
            bond_instrument_id=uid("B", n),
            broker_name=("Zerodha", "Kite", "Groww", None)[n % 4],
            saved_at=NOW,
        )
        add(conn, "watchlist_entry", bond_position_id=uid("P", n))
    for n in range(5):
        add(
            conn,
            "holding",
            bond_position_id=uid("P", n),
            purchase_on="2026-12-10",
            quantity=1,
            invested_minor=100_000,
        )
        for month in range(1, 7):
            add(
                conn,
                "monthly_payment",
                id=uid("M", n * 10 + month),
                holding_id=uid("P", n),
                payout_month=f"2027-{month:02d}",
                cycle_number=month,
                payment_type="grossInterest",
            )


def add_other_rows(conn):
    nsdl = conn.execute("SELECT id FROM data_source WHERE source_code = 'nsdl'").fetchone()[0]
    add(
        conn,
        "goal",
        id=uid("G"),
        goal_name="Rent",
        monthly_amount_minor=1,
        start_on="2026-01-01",
        end_on="2030-01-01",
        goal_status="active",
    )
    add(conn, "fetch_run", id=uid("F"), started_at=NOW, trigger_code="isinEntry")
    add(
        conn,
        "source_snapshot",
        fetch_run_id=uid("F"),
        bond_instrument_id=uid("B"),
        data_source_id=nsdl,
        fetch_outcome="ok",
        fetched_at=NOW,
    )
    add(
        conn,
        "instrument_change",
        id=uid("H"),
        bond_instrument_id=uid("B"),
        data_source_id=nsdl,
        changed_field="credit_rating",
        old_value="AA",
        new_value="AA-",
        changed_at=NOW,
        rating_direction="downgrade",
    )
    add(conn, "change_log", id=uid("L"), bond_position_id=uid("P"), action_code="saved", actor="user", logged_at=NOW)
    add(conn, "job_run", id=uid("J"), job_type="rawDataClear", run_on="2026-12-25", started_at=NOW)
    add(conn, "update_check", id=uid("K"), install_key="1" * 26)
    add(
        conn,
        "feedback_outbox",
        id=uid("O"),
        idempotency_key="00000000-0000-4000-8000-000000000000",
        message_body="hello",
        route="email",
        submitted_at=NOW,
    )
    add(
        conn,
        "alert",
        id=uid("A"),
        alert_type="fetchFailed",
        severity="Reminder",
        title="t",
        message="m",
        raised_at=NOW,
    )


def content(file):
    with closing(sqlite3.connect(file)) as conn:
        conn.row_factory = sqlite3.Row
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_schema WHERE type = 'table'")]
        return {
            table: [dict(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY 1, 2, 3")]  # noqa: S608 - names from the file
            for table in tables
            if not table.startswith("sqlite_")
        }


def version(file):
    with closing(sqlite3.connect(file)) as conn:
        return conn.execute("PRAGMA user_version").fetchone()[0]


@pytest.fixture
def version_2(tmp_path):
    database = Database(tmp_path / "bonds.db", older(tmp_path, "v003"))
    database.prepare()
    with closing(database.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(40):
            add_bond(conn, n)
        add_owner_rows(conn)
        add_other_rows(conn)
        conn.execute("COMMIT")
    return tmp_path


def test_FEAT237_AC8_TC22_every_row_and_value_of_version_2_stays(version_2):
    file = version_2 / "bonds.db"
    before = content(file)
    assert all(before.values()), "every table needs a row"
    Database(file, CHANGELOG).prepare()
    after = content(file)
    assert version(file) == 7
    assert set(after) - set(before) == {"instrument_rating", "market_day", "market_trade", "saved_answer", "failed_job"}
    for table, rows in before.items():
        kept = [{name: row[name] for name in rows[0]} for row in after[table]]
        assert kept == rows, table
    with closing(sqlite3.connect(file)) as conn:
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    assert version(version_2 / "bonds.before-v7.db") == 2
    assert content(version_2 / "bonds.before-v7.db") == before


def test_FEAT237_AC8_TC22_each_rating_gets_one_row_of_its_agency(version_2):
    file = version_2 / "bonds.db"
    rated = {r["id"]: r for r in content(file)["bond_instrument"] if r["credit_rating"]}
    Database(file, CHANGELOG).prepare()
    rows = content(file)["instrument_rating"]
    assert len(rows) == len(rated) == 20
    assert len({row["id"] for row in rows}) == 20 and all(len(row["id"]) == 26 for row in rows)
    for row in rows:
        bond = rated[row["bond_instrument_id"]]
        assert (row["grade"], row["rating_agency"]) == (bond["credit_rating"], bond["rating_agency"] or "other")
        assert (row["sent_grade"], row["statement_kind"]) == (bond["credit_rating"], "valid")
        assert row["first_seen_at"] == row["last_seen_at"] == bond["last_fetched_at"]
        unknown = ("data_source_id", "agency_name", "outlook", "rating_action", "rating_watch", "rated_on")
        assert [row[name] for name in unknown] == [None] * 6


OLD_TEXTS = {
    "AA+": ("AA+", "AA+", "AA+"),
    " AA ": ("AA", "AA", "AA"),
    "BBB-(SO)": ("BBB-(SO)", "BBB-(SO)", "BBB-(SO)"),
    "\tAA(CE)\t": ("AA(CE)", "AA(CE)", "AA(CE)"),
    "\xa0AA-\r\n": ("AA-", "AA-", "AA-"),
    "D": ("D", "D", "D"),
    "AA (CE)": ("AA(CE)", "AA(CE)", "AA (CE)"),
    "BB+ (CE)": ("BB+(CE)", "BB+(CE)", "BB+ (CE)"),
    "BB-\xa0 (SO)": ("BB-(SO)", "BB-(SO)", "BB-\xa0 (SO)"),
    "D\t(SO)": ("D(SO)", "D(SO)", "D\t(SO)"),
    "BB(CE)(SO)": (None, "BB(CE)", "BB(CE)(SO)"),
    "(CE)BB": (None, None, "(CE)BB"),
    "CRISIL AA+": (None, "AA+", "CRISIL AA+"),
    "[ICRA]AA-": (None, "AA-", "[ICRA]AA-"),
    "IVR BB-": (None, "BB-", "IVR BB-"),
    "BB+ (CE)/S": (None, "BB+(CE)", "BB+ (CE)/S"),
    "aa": (None, "AA", "aa"),
    "BB/STABLE": (None, "BB", "BB/STABLE"),
    "BB - Stab": (None, "BB-", "BB - Stab"),
    "BB WD": (None, None, "BB WD"),
    "A1+": (None, None, "A1+"),
    "nAAA": (None, None, "nAAA"),
    "AAA-": (None, None, "AAA-"),
    "D+": (None, "D", "D+"),
    "Unrated": (None, None, "Unrated"),
    "AA A": (None, None, "AA A"),
    "BBB -": (None, "BBB-", "BBB -"),
    "BB B": (None, None, "BB B"),
}
AGENCY_WORDS = "CRISIL ICRA [ICRA] CARE ACUITE ACUIT\xc9 IND IND-RA BWR IVR SMERA FITCH ivr Care".split()
SPACES = (" ", "\t", "\xa0", "\n", "\u2009", "  ")
TAILS = ("", "/Stable", "/STABLE", "{0}Stable", ";{0}Stable", "(Stable)", "{0}(Stab)", "/Negative", "/A4+", "{0}A4+")
TAILS += ("{0}-", "{0}+", "{0}-{0}Stab", "{0}+{0}Stab", "{0}-/Neg", "{0}-S", "{0}1+", "{0}B", "{0}A", "{0}WD", "/N")


def old_ratings(folder, texts, *left_out):
    """A file of an older version with one bond for each text, upgraded: its rows and what the engine loads of them."""
    file = folder / "bonds.db"
    Database(file, older(folder, *left_out)).prepare()
    with closing(sqlite3.connect(file)) as conn, conn:
        add(conn, "issuer_company", id=uid("C"), issuer_code="X000")
        for n, text in enumerate(texts):
            values = {"credit_rating": text, "last_fetched_at": NOW, "issuer_company_id": uid("C")}
            add(conn, "bond_instrument", id=uid("B", n), isin=f"INEX000{n // 10:04X}{n % 10}", **values)
    database = Database(file, CHANGELOG)
    database.prepare()
    rows = {row["bond_instrument_id"]: (row["grade"], row["sent_grade"]) for row in content(file)["instrument_rating"]}
    with closing(database.connect(read_only=True)) as conn:
        loaded = [[one.rating.grade for one in read_ratings(conn, uid("B", n))] for n in range(len(texts))]
    return [rows.get(uid("B", n)) for n in range(len(texts))], loaded


@pytest.mark.parametrize("left_out", [("v002", "v003"), ("v003",)], ids=["version 1", "version 2"])
def test_FEAT237_AC8_TC79_the_text_of_the_old_rating_stays_and_the_reader_reads_it(tmp_path, left_out):
    rows, loaded = old_ratings(tmp_path, [*OLD_TEXTS, "  ", "\t\xa0", None], *left_out)
    assert rows == [*((column, sent) for column, _, sent in OLD_TEXTS.values()), None, None, None]
    assert loaded == [*([read] for _, read, _ in OLD_TEXTS.values()), [], [], []]


@pytest.mark.parametrize("left_out", [("v002", "v003"), ("v003",)], ids=["version 1", "version 2"])
def test_FEAT237_AC8_TC79_each_of_the_26_grades_gets_its_column_with_and_without_blanks(tmp_path, left_out):
    grades = [one + sign for one in GRADES for sign in ("", "+", "-") if grade(one + sign) == one + sign]
    ends = ["", *(space + end for end in ("(CE)", "(SO)") for space in ("", " ", "  ", "\t", "\xa0"))]
    texts = [one + end for one in grades for end in ends if len(one + end) <= 10]
    rows, loaded = old_ratings(tmp_path, texts, *left_out)
    assert len(grades) == 26
    assert rows == [("".join(text.split()), text) for text in texts]
    assert loaded == [["".join(text.split())] for text in texts]


def test_FEAT237_AC8_TC79_an_old_text_is_read_by_the_reader_of_the_websites(tmp_path):
    """Every text of at most 10 characters, the limit of version 2; the column never holds another grade."""
    who = ["", *(word + space for word in AGENCY_WORDS for space in ("", ":", *SPACES))]
    grades = [letters + sign for letters in GRADES for sign in ("", "+", "-")]
    ends = {end + tail.format(space) for end in ("", "(CE)", "(SO)", " (CE)") for tail in TAILS for space in SPACES}
    texts = sorted({one for a in who for b in grades for c in ends if len(one := a + b + c) <= 10})
    rows, loaded = old_ratings(tmp_path, texts, "v003")
    read = [grade(text) for text in texts]
    assert len(texts) > 10_000 and sum(low_grade(one) for one in read) > 3_000
    wrong = [(text, one, right) for text, one, right in zip(texts, loaded, read, strict=True) if one != [right]]
    assert wrong[:10] == []
    assert [text for text, row, right in zip(texts, rows, read, strict=True) if row[0] not in (None, right)] == []


@pytest.mark.parametrize(("sent", "read"), [("IVR BB-", "BB-"), ("BB+ (CE)/S", "BB+(CE)"), ("BB - Stab", "BB-")])
def test_FEAT237_AC8_TC79_an_old_low_rating_shows_without_an_answer_about_it(tmp_path, monkeypatch, sent, read):
    old_ratings(tmp_path, [sent], "v003")
    isin, phone = "INEX00000000", Phone(tmp_path, monkeypatch)
    before = content(phone.database.file)["instrument_rating"]
    with closing(phone.database.connect(read_only=True)) as conn:
        stored = read_bond(conn, isin)
    assert [one.rating.grade for one in shown(stored.ratings, dt.date(2026, 12, 20))] == [read]
    found = phone.fetch(bond_a(isin=isin), isin=isin)
    assert (found.rating.grade, found.rating.text) == (read, sent)
    assert content(phone.database.file)["instrument_rating"] == before


def test_FEAT237_AC8_TC79_the_empty_grade_of_a_website_stays_empty(tmp_path, monkeypatch):
    """Only a text of the old app is read again; else the same sentence would be a new row at each Fetch."""
    phone = Phone(tmp_path, monkeypatch)
    said = rated(None, "care", text="AA/Stable")
    for _ in range(2):
        phone.fetch(bond_a("indiabondinfo", said))
    rows = content(phone.database.file)["instrument_rating"]
    assert [(row["grade"], row["sent_grade"]) for row in rows] == [(None, "AA/Stable")]


def test_FEAT237_AC8_TC22_the_new_marks_start_at_0(version_2):
    file = version_2 / "bonds.db"
    Database(file, CHANGELOG).prepare()
    assert {(r["is_unrated"], r["has_no_end_date"]) for r in content(file)["bond_instrument"]} == {(0, 0)}
    assert {r["own_values"] for r in content(file)["bond_position"]} == {None}


def test_FEAT237_AC8_TC23_a_stop_in_the_middle_leaves_version_2(version_2):
    file = version_2 / "bonds.db"
    before = content(file)
    broken = version_2 / "broken"
    shutil.copytree(CHANGELOG, broken)
    (broken / "v003").mkdir(exist_ok=True)
    (broken / "v003/089_stop.sql").write_text("INSERT INTO no_such_table VALUES (1);\n", encoding="utf-8")
    with pytest.raises(migrate.MigrationError):
        Database(file, broken).prepare()
    assert (version(file), content(file)) == (2, before)
    Database(file, CHANGELOG).prepare()
    assert version(file) == 7


@pytest.mark.parametrize("left_out", [("v002", "v003"), ("v003",)])
def test_FEAT237_AC8_TC24_an_empty_older_file_reaches_the_newest_version(tmp_path, left_out):
    file = tmp_path / "bonds.db"
    Database(file, older(tmp_path, *left_out)).prepare()
    Database(file, CHANGELOG).prepare()
    assert version(file) == 7


def test_FEAT237_AC8_TC41_no_start_changes_a_kept_copy_within_30_days(version_2):
    file = version_2 / "bonds.db"
    kept = [version_2 / name for name in ("bonds.before-v2.db", "bonds.before-v7.db", "legacy-bonds.db")]
    Database(file, CHANGELOG).prepare()
    for copy in (kept[0], kept[2]):
        copy.write_bytes(kept[1].read_bytes())
    before = [copy.read_bytes() for copy in kept]
    first_start(Database(file, CHANGELOG))
    with closing(Database(file, CHANGELOG).connect()) as conn:
        conn.execute("DELETE FROM watchlist_entry WHERE bond_position_id = ?", (uid("P", 11),))
        conn.execute("DELETE FROM bond_position WHERE id = ?", (uid("P", 11),))
    first_start(Database(file, CHANGELOG))
    assert [copy.read_bytes() for copy in kept] == before


def test_FEAT237_AC8_TC42_too_little_free_space_changes_nothing(version_2, monkeypatch):
    file = version_2 / "bonds.db"
    before, size = content(file), file.stat().st_size
    free = [int(size * 2.9)]
    monkeypatch.setattr("backend.src.shared.db.shutil.disk_usage", lambda _: Space(0, 0, free[0]))
    with pytest.raises(StorageFull, match="phone storage is full"):
        Database(file, CHANGELOG).prepare()
    assert (version(file), content(file)) == (2, before)
    assert not list(version_2.glob("*before-v7*"))
    free[0] = size * 3
    Database(file, CHANGELOG).prepare()
    assert version(file) == 7


HANDED_OVER = ("nonce", "port", "identity")


@pytest.mark.parametrize(("times", "code", "signs"), [(2.9, 3, ["storage_full"]), (0, 0, [])])
def test_FEAT237_AC8_TC42_the_engine_tells_the_app_why_it_stopped(version_2, monkeypatch, times, code, signs):
    monkeypatch.setenv("DKBT_DATA_DIR", str(version_2))
    monkeypatch.setattr(
        "backend.src.shared.web_server.create_server",
        lambda *_, **__: SimpleNamespace(run=lambda: None, effective_port=40000),
    )
    identity_help.give(version_2)
    identity_help.app_starts(version_2)
    size = (version_2 / "bonds.db").stat().st_size
    if times:
        monkeypatch.setattr("backend.src.shared.db.shutil.disk_usage", lambda _: Space(0, 0, int(size * times)))
    try:
        assert main(CHANGELOG) == code
    finally:
        log.stop()
    left = {sign.name: sign.stat().st_size for sign in (version_2 / "run").iterdir() if sign.name not in HANDED_OVER}
    assert left == dict.fromkeys(signs, 0)


@pytest.fixture
def second_upgrade(version_2):
    """The owner put the copy back and went on: version 2 again, with one more company, beside the older copy."""
    file, copy = version_2 / "bonds.db", version_2 / "bonds.before-v7.db"
    Database(file, CHANGELOG).prepare()
    shutil.copy(copy, file)
    with closing(sqlite3.connect(file)) as conn:
        add(conn, "issuer_company", id=uid("Z"), issuer_code="ZZZZ")
        conn.commit()
    return file, copy


def stop_halfway(file, on_the_limit):
    paths = (ROOT / "apps", ROOT / "tools/db-changelog", file, CHANGELOG)
    half = file.stat().st_size // 2
    return subprocess.run(  # noqa: S603 - this Python with the text of this file
        [sys.executable, "-B", "-c", STOPPED_HALFWAY, *map(str, paths), on_the_limit, str(half)],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("on_the_limit", ["SIG_IGN", "SIG_DFL"], ids=["write error", "app is killed"])
def test_FEAT237_AC8_TC76_a_stop_halfway_leaves_the_older_copy(second_upgrade, on_the_limit):
    file, copy = second_upgrade
    before, old_copy = content(file), copy.read_bytes()
    stopped = stop_halfway(file, on_the_limit)
    if on_the_limit == "SIG_DFL":
        assert stopped.returncode == -signal.SIGXFSZ
        assert copy.with_suffix(".part").stat().st_size > 0
    else:
        assert "no safety copy before the upgrade" in stopped.stderr
    assert copy.read_bytes() == old_copy
    assert (version(file), content(file)) == (2, before)
    Database(file, CHANGELOG).prepare()
    assert (version(file), version(copy), content(copy)) == (7, 2, before)
    assert not list(file.parent.glob("*.part*"))


def test_FEAT237_AC8_TC76_the_new_copy_is_checked_before_it_takes_the_place(second_upgrade, monkeypatch):
    file, copy = second_upgrade
    before, old_copy, seen = content(file), copy.read_bytes(), []
    replace = os.replace

    def watched(part, target):
        seen.append((version(part), content(part) == before, Path(target).read_bytes() == old_copy))
        replace(part, target)

    monkeypatch.setattr("backend.src.shared.db.os.replace", watched)
    Database(file, CHANGELOG).prepare()
    assert seen == [(2, True, True)]
    assert (content(copy), version(file)) == (before, 7)


def test_FEAT237_AC8_TC76_a_damaged_file_does_not_replace_a_good_copy(second_upgrade):
    file, copy = second_upgrade
    old_copy, damaged = copy.read_bytes(), bytearray(file.read_bytes())
    with closing(sqlite3.connect(file)) as conn:
        page, size = conn.execute(
            "SELECT rootpage, (SELECT page_size FROM pragma_page_size) FROM sqlite_master WHERE name = 'bond_instrument'"
        ).fetchone()
    damaged[(page - 1) * size : page * size] = b"\xff" * size
    file.write_bytes(damaged)
    with pytest.raises(migrate.MigrationError):
        Database(file, CHANGELOG).prepare()
    assert (copy.read_bytes(), file.read_bytes()) == (old_copy, bytes(damaged))
    assert not list(file.parent.glob("*.part*"))
