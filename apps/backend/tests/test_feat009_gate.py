import json
import re
import secrets
import socket
import sqlite3
import statistics
import string
import sys
import threading
import time
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest
import web_double
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src import app as engine_app
from backend.src.app import build
from backend.src.shared import logging as log
from backend.src.shared.config import Settings
from backend.src.shared.db import Database
from sources import SAMPLES, reply

CHANGELOG = ROOT / "db/on-device"
MONTHLY = "INE721A07NU1"
METHODS = {"get", "post", "patch", "put", "delete"}
ATTACKS = [
    "INE721A07NU1' OR '1'='1",
    "INE721A07NU1; DROP TABLE bond_instrument",
    "../../../etc/passwd",
    "$(reboot)",
    "`id`",
    "%00INE721A07N",
    "{isin}{0.__class__}",
    "http://127.0.0.1/",
    "INE721A07NU\u0661",
    "INE721A07NU1\n",
]


class Websites:
    def __init__(self):
        self.calls = 0

    def __call__(self, request):
        self.calls += 1
        if request.url.host != "www.indiabondinfo.nsdl.com":
            return reply({}, status=500)
        page = request.url.path.rsplit("/", 1)[1]
        name = "monthly" if request.url.params["isin"] == MONTHLY else "not_found"
        saved = json.loads((SAMPLES / f"indiabondinfo/{name}__{page}.json").read_text(encoding="utf-8"))
        return reply(saved["body"], saved["status"])


@pytest.fixture
def engine(tmp_path):
    websites = Websites()
    log.start(tmp_path, "INFO")
    app = build(
        Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}), CHANGELOG, transport=web_double.MockTransport(websites)
    )
    yield app, {"X-DKBT-Nonce": (tmp_path / "run/nonce").read_text()}, websites, tmp_path
    log.stop()


def look_up(app, headers, isin):
    return app.test_client().get("/watch/lookup", query_string={"isin": isin}, headers=headers)


def test_FEAT009_every_route_is_an_operation_of_the_contract(engine):
    app = engine[0]
    contract = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))
    declared = {
        (one["operationId"], method.upper(), path)
        for path, item in contract["paths"].items()
        for method, one in item.items()
        if method in METHODS
    }
    routes = {
        (rule.endpoint, method, re.sub("<(?:[^:>]+:)?([^>]+)>", r"{\1}", rule.rule))
        for rule in app.url_map.iter_rules()
        for method in rule.methods - {"HEAD", "OPTIONS"}
    }
    assert routes
    assert routes <= declared


@pytest.mark.parametrize("attack", ATTACKS)
def test_FEAT009_an_attack_text_is_refused_before_any_website_is_asked(engine, attack):
    app, headers, websites, _ = engine
    answer = look_up(app, headers, attack)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "validationError")
    assert websites.calls == 0


def test_FEAT009_random_requests_never_break_the_engine(engine):
    app, headers, websites, folder = engine
    chance = secrets.SystemRandom()
    letters = string.printable + "éß\u0966\u200b\U0001f600"
    for _ in range(300):
        name = chance.choice(["isin", "isin", "ISIN", "x", ""])
        value = "".join(chance.choices(letters, k=chance.randrange(0, 40)))
        answer = app.test_client().get("/watch/lookup", query_string={name: value}, headers=headers)
        assert (answer.status_code, name, value) == (400, name, value)
        assert answer.mimetype == "application/problem+json"
    assert websites.calls == 0
    assert '"internal_error"' not in (folder / "logs/engine.jsonl").read_text(encoding="utf-8")


def test_FEAT009_an_isin_sent_twice_is_refused(engine):
    app, headers, websites, _ = engine
    answer = app.test_client().get(f"/watch/lookup?isin={MONTHLY}&isin=INE000A00006", headers=headers)
    assert (answer.status_code, answer.get_json()["errors"][0]["field"]) == (400, "query:/isin")
    assert websites.calls == 0


def test_FEAT009_two_lookups_at_the_same_moment_keep_their_own_answers(engine):
    app, headers, _, _ = engine
    answers = {}

    def ask(isin):
        answers[isin] = look_up(app, headers, isin)

    threads = [threading.Thread(target=ask, args=(isin,)) for isin in (MONTHLY, "INE000A00006")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(20)
    assert (answers[MONTHLY].status_code, answers[MONTHLY].get_json()["isin"]) == (200, MONTHLY)
    assert answers["INE000A00006"].status_code == 502


def test_FEAT009_every_log_line_of_one_lookup_has_its_request_id(engine):
    app, headers, _, folder = engine
    look_up(app, headers, MONTHLY)
    look_up(app, headers, "INE000A00006")
    lines = [json.loads(line) for line in (folder / "logs/engine.jsonl").read_text(encoding="utf-8").splitlines()]
    calls = [line["requestId"] for line in lines if line["event"] == "outbound_call"]
    lookups = [line["requestId"] for line in lines if line["event"] == "request_summary"]
    assert len(set(lookups)) == 2
    assert set(calls) == set(lookups)


def test_FEAT009_no_web_page_may_read_an_answer(engine):
    app, headers, _, _ = engine
    answer = app.test_client().get("/health", headers=headers | {"Origin": "https://example.org"})
    assert not [name for name, _ in answer.headers if name.startswith("Access-Control")]


def test_FEAT009_a_read_only_connection_refuses_a_write(tmp_path):
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    with closing(database.connect(read_only=True)) as conn, pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM data_source")


def test_FEAT009_the_duplicate_check_uses_an_index(tmp_path):
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    with closing(database.connect()) as conn:
        plan = conn.execute(
            "EXPLAIN QUERY PLAN SELECT p.broker_name FROM bond_instrument b"
            " JOIN bond_position p ON p.bond_instrument_id = b.id WHERE b.isin = ? ORDER BY p.saved_at DESC LIMIT 1",
            (MONTHLY,),
        ).fetchall()
    steps = [row[3] for row in plan]
    assert any("SEARCH b" in step for step in steps)
    assert not [step for step in steps if step.startswith("SCAN")]


def test_FEAT009_the_engine_itself_adds_little_time(engine):
    app, headers, _, _ = engine
    look_up(app, headers, MONTHLY)
    spent = []
    for _ in range(5):
        begun = time.monotonic()
        assert look_up(app, headers, MONTHLY).status_code == 200
        spent.append(time.monotonic() - begun)
    assert statistics.median(spent) < 1


FAR = ("192.0.2.1", 443)  # an address for examples, no computer has it


@pytest.mark.parametrize(
    "way_out",
    [
        lambda line: socket.getaddrinfo("nsdl.com", 443),
        lambda line: socket.gethostbyname("nsdl.com"),
        lambda line: socket.gethostbyname_ex("nsdl.com"),
        lambda line: socket.gethostbyaddr("192.0.2.1"),
        lambda line: socket.getnameinfo(FAR, 0),
        lambda line: line.connect(FAR),
        lambda line: line.connect_ex(FAR),
        lambda line: line.sendto(b"x", FAR),
        lambda line: line.sendmsg([b"x"], [], 0, FAR),
    ],
    ids=[
        "ask the address",
        "ask the name",
        "ask all names",
        "ask who it is",
        "ask its name",
        "call",
        "call quietly",
        "send",
        "send in parts",
    ],
)
def test_FEAT009_XC45_TC197_no_test_can_reach_a_real_website(way_out):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line, pytest.raises(RuntimeError, match="real website"):
        way_out(line)


def test_FEAT009_XC45_TC197_a_test_still_reaches_its_own_computer():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
        line.bind(("127.0.0.1", 0))
        line.sendto(b"x", line.getsockname())
        assert line.recv(1) == b"x"
        assert socket.gethostbyname("127.0.0.1") == "127.0.0.1"


def test_FEAT009_two_first_lookups_load_the_websites_once(monkeypatch):
    loads = []

    def load(self):
        loads.append(1)
        time.sleep(0.1)
        return SimpleNamespace(look_up=lambda isin, trigger, turn: isin)

    monkeypatch.setattr(engine_app.Websites, "_load", load)
    websites, found = engine_app.Websites(None, None), []
    asks = [threading.Thread(target=lambda: found.append(websites.look_up(MONTHLY))) for _ in range(4)]
    for one in asks:
        one.start()
    for one in asks:
        one.join(5)
    assert (len(loads), found) == (1, [MONTHLY] * 4)
