"""FEAT-237 from the request to the file, with a killed engine, an old-app file and the place of the statements."""

import ast
import json
import random
import re
import sqlite3
import subprocess
import sys
import time
from decimal import Decimal

import pytest
import web_double
from backend.src.app import build
from backend.src.features.sync import repository, storing
from backend.src.features.sync.gateways import Engines
from backend.src.shared import logging as log
from backend.src.shared.config import Settings
from sources import ROOT
from stored import CHANGELOG, ISIN, READY, Phone, bond_a, d, rated
from test_feat236_first_start import Old, count, isin, rows, start

TABLES = "instrument_rating|instrument_change|fetch_run|source_snapshot"
STATEMENT = re.compile(rf"\b(?:INSERT INTO|UPDATE|DELETE FROM|FROM|JOIN)\s+(?:{TABLES})\b")
FIRST_START = "features/sync/first_rows.py"
STATEMENT_FILES = (
    "features/sync/repository.py",
    "features/sync/statements.py",
    "features/sync/change_store.py",
    FIRST_START,
)
STORE_FOREVER = """
import sys
sys.path[:0] = {paths!r}
from pathlib import Path
from backend.src.features.sync.storing import FetchStore, Fetched, now
from backend.src.shared.db import Database
from stored import CHANGELOG, bond_a, d, rated
store = FetchStore(Database(Path({file!r}), CHANGELOG))
print("ready", flush=True)
for n in range(100000):
    answer = bond_a("nse", rated("AA" if n % 2 else "AA-", "care", d(1 + n % 28)), credit_day=1 + n % 28, series=str(1 + n % 28))
    store.keep(Fetched({isin!r}, now(), {{"nse": answer}}))
"""


@pytest.fixture
def engine(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    answers = {}
    fakes = phone.service(answers)._engines
    monkeypatch.setattr("backend.src.features.sync.gateways.load_engines", lambda: Engines(fakes, {}))
    log.start(tmp_path, "INFO")
    app = build(
        Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}),
        CHANGELOG,
        transport=web_double.MockTransport(lambda _: None),
    )
    nonce = {"X-DKBT-Nonce": (tmp_path / "run/nonce").read_text()}

    def ask():
        return app.test_client().get("/watch/lookup", query_string={"isin": ISIN}, headers=nonce)

    yield ask, answers, phone
    log.stop()


def test_FEAT237_AC3_TC7_the_answer_says_that_a_fact_is_older(engine):
    ask, answers, _ = engine
    answers["nsdl"] = bond_a("nsdl", rated("AA", "crisil", d(1)))
    first = ask().get_json()
    assert (first["maturityDate"], first["staleData"], first["rating"]) == ("2032-01-19", False, "AA")
    assert (first["duplicateInWatchlist"], first["factSources"]["maturityDate"]) == (False, "nsdl")
    answers["nsdl"] = bond_a("nsdl", maturity_on=None)
    second = ask().get_json()
    assert (second["maturityDate"], second["staleData"], second["rating"]) == ("2032-01-19", True, "AA")


def test_FEAT237_AC3_TC53_the_older_facts_are_named_in_the_order_of_the_form(engine):
    ask, answers, _ = engine
    shown = {
        "company": "Example Finance Limited",
        "coupon_percent": Decimal("9.5"),
        "face_value_minor": 10000000,
        "payout_cycle": "annual",
        "issuer_type": "ncd",
        "listing_status": "listed",
        "maturity_on": d(19, 1, 2032),
        "credit_day": 19,
        "secured": True,
    }
    both = (rated("AA", "crisil", d(1)), rated("AA", "care", d(1)))
    answers["nsdl"] = bond_a("nsdl", *both, **shown)
    first = ask().get_json()
    assert (first["staleData"], first["olderFacts"]) == (False, [])
    answers["nsdl"] = bond_a("nsdl", *both, **shown | {"maturity_on": None})
    assert ask().get_json()["olderFacts"] == ["maturityDate"]
    answers["nsdl"] = bond_a("nsdl", both[0], **shown | {"maturity_on": None})
    assert ask().get_json()["olderFacts"] == ["rating", "maturityDate"]
    answers["nsdl"] = bond_a("nsdl", **dict.fromkeys(shown) | {"company": shown["company"]})
    last = ask().get_json()
    assert last["staleData"] is True
    assert last["olderFacts"] == [
        "rating",
        "couponPercent",
        "faceValue",
        "payoutCycle",
        "issuerType",
        "listingStatus",
        "maturityDate",
        "creditDay",
        "secured",
    ]


def test_FEAT237_AC3_TC53_a_bond_nobody_knows_names_no_older_fact(engine):
    ask, _, _ = engine
    body = ask().get_json()
    assert (body["state"], body["staleData"], body["olderFacts"]) == ("notFound", False, [])


def test_FEAT237_AC3_TC53_no_end_date_kept_is_not_named_while_the_box_is_empty(engine):
    ask, answers, _ = engine
    answers["nsdl"] = bond_a("nsdl", maturity_on=None, no_end_date=True)
    ask()
    answers["nsdl"] = bond_a("nsdl", maturity_on=None)
    body = ask().get_json()
    assert (body["maturityDate"], body["staleData"], body["olderFacts"]) == (None, False, [])


def test_FEAT237_AC7_TC19_TC20_TC21_the_answers_of_a_failure(engine, monkeypatch):
    ask, answers, phone = engine
    assert ask().get_json()["state"] == "notFound"
    answers["nsdl"] = lambda: (_ for _ in ()).throw(storing.SourceFailed("unreachable"))
    assert (ask().status_code, ask().get_json()["code"]) == (502, "fetchFailed")
    answers["nsdl"] = bond_a("nsdl")
    monkeypatch.setattr(
        repository, "add_snapshots", lambda *_: (_ for _ in ()).throw(sqlite3.OperationalError("disk is full"))
    )
    failed = ask()
    assert (failed.status_code, failed.get_json()["code"]) == (500, "internalError")
    assert "disk" not in failed.get_data(as_text=True)
    assert phone.rows("SELECT count(*) FROM bond_instrument") == [(0,)]


def test_FEAT237_XC9_TC34_a_kill_while_storing_leaves_a_whole_fetch(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    paths = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog"), str(ROOT / "apps/backend/tests")]
    code = STORE_FOREVER.format(paths=paths, file=str(phone.database.file), isin=ISIN)
    for _ in range(20):
        with subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE) as storer:  # noqa: S603 - this test's own code
            storer.stdout.readline()
            time.sleep(random.uniform(0.01, 0.2))  # noqa: S311 - a test moment, not a secret
            storer.kill()
        found = phone.rows("SELECT series, credit_day FROM bond_instrument")
        assert all(series == str(day) for series, day in found)
        assert phone.rows("SELECT count(*) FROM fetch_run WHERE run_outcome = 'running'") == [(0,)]
        alone = "SELECT count(*) FROM fetch_run WHERE id NOT IN (SELECT fetch_run_id FROM source_snapshot)"
        assert phone.rows(alone) == [(0,)]
    assert phone.rows("SELECT count(*) > 0 FROM fetch_run") == [(1,)]


def test_FEAT237_XC13_TC49_the_old_app_with_one_bond_at_two_names_of_a_broker(tmp_path):
    old = Old(tmp_path)
    whole = isin("INE000X0123")
    for written, broker in ((whole, "Zerodha"), (whole.lower(), "Kite")):  # the old app keeps both writings apart
        old.bought("Example Finance", written, 1000, watch_state="watching", broker=broker)
    old.close()
    start(tmp_path)
    assert rows(tmp_path, "SELECT broker_name FROM bond_position") == [("Zerodha",)]
    assert count(tmp_path, "bonds", file="legacy-bonds.db") == 2
    ((message,),) = rows(tmp_path, "SELECT message FROM alert")
    assert (
        message
        == f"Old bond {whole}: it is already on the Watchlist at the same broker (rule B1). Please add it by hand."
    )


@pytest.mark.parametrize(
    ("rating", "agency", "want"),
    [
        ("AA", "ICRA", [("icra", None, "AA", "AA")]),
        ("AA", None, [("other", None, "AA", "AA")]),
        ("BWR AA (Stable)", " Brickwork  Ratings", [("other", "brickwork ratings", "AA", "BWR AA (Stable)")]),
        ("A1+", "CARE", [("care", None, None, "A1+")]),
        ("CARE AAA-", "CARE", [("care", None, None, "CARE AAA-")]),
        ("AA " + "x" * 200, "CARE", [("care", None, "AA", "AA " + "x" * 97)]),
        (None, "ICRA", []),
        ("  ", "ICRA", []),
        ("N/A", "ICRA", []),
    ],
)
def test_FEAT237_AC8_TC22_the_import_writes_the_rating_to_its_own_table(tmp_path, rating, agency, want):
    old = Old(tmp_path)
    old.bought("Example Finance", "INE000X0123", 1000, rating=rating, rating_agency=agency)
    old.close()
    start(tmp_path)
    found = rows(
        tmp_path,
        "SELECT rating_agency, agency_name, grade, sent_grade FROM instrument_rating WHERE data_source_id IS NULL"
        " AND rated_on IS NULL AND statement_kind = 'valid' AND first_seen_at = last_seen_at",
    )
    assert (found, count(tmp_path, "bond_instrument")) == (want, 1)
    assert rows(tmp_path, "SELECT credit_rating, rating_agency FROM bond_instrument") == [(None, None)]


def statements_outside(folder):
    found = []
    for file in sorted(folder.rglob("*.py")):
        name = file.relative_to(folder).as_posix()
        texts = [
            node.value
            for node in ast.walk(ast.parse(file.read_text(encoding="utf-8")))
            if isinstance(node, ast.Constant)
        ]
        if name not in STATEMENT_FILES and any(isinstance(t, str) and STATEMENT.search(t) for t in texts):
            found.append(name)
    return found


def test_FEAT237_XC1_TC25_the_statements_stand_in_the_repository_only(tmp_path):
    assert statements_outside(ROOT / "apps/backend/src") == []
    planted = tmp_path / "features/watchlist/service.py"
    planted.parent.mkdir(parents=True)
    planted.write_text('SQL = "SELECT grade FROM instrument_rating"\n', encoding="utf-8")
    assert statements_outside(tmp_path) == ["features/watchlist/service.py"]


def test_FEAT237_XC1_TC25_no_flutter_file_names_the_database(tmp_path):
    (tmp_path / "main.dart").write_text("final f = 'bonds.db';\n", encoding="utf-8")
    check = subprocess.run(  # noqa: S603 - the project's own check
        ["/bin/bash", str(ROOT / "config/scripts/check_flutter_imports.sh"), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (check.returncode, "main.dart" in check.stdout) == (1, True)


def test_FEAT237_XC7_TC32_the_answer_event_holds_counts_only(engine):
    ask, answers, phone = engine
    answers["nsdl"] = bond_a("nsdl")
    ask()
    lines = (phone.database.file.parent / "logs/engine.jsonl").read_text(encoding="utf-8").splitlines()
    done = [json.loads(line) for line in lines if '"storeFetch"' in line]
    assert [row["counts"] for row in done] == [{"succeeded": 1, "websites": 1, "websitesFailed": 0, "historyRows": 0}]


def test_FEAT237_TC1_every_website_of_the_app_is_a_data_source(tmp_path, monkeypatch):
    codes = {row[0] for row in Phone(tmp_path, monkeypatch).rows("SELECT source_code FROM data_source")}
    assert {one.config.code for one in READY.values()} <= codes
