"""FEAT-009 ISIN lookup + Fetch — the engine half of the acceptance tests (docs/specs/FEAT-009.json §8).

Written first (kit step 7.4), before the engine had the lookupIsin route. These cases follow ONE website, NSDL, from the
request to the answer: the other sixteen are switched off here. test_feat009_combine.py tests the seventeen together.

The fake sources are an web_double.MockTransport handed to build(); nothing leaves the computer. The screen half of the
cases (the app's states, chips, field message, wait message, one lookup at a time, the 401 resend) is in
apps/frontend/test/features/watchlist/feat009_fetch_test.dart.
"""

import gzip
import json
import sqlite3
import sys
import threading
import time
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import web_double
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src.app import build
from backend.src.features.sync.gateways import Engines, load_engines
from backend.src.shared import logging as log
from backend.src.shared.config import Settings
from contract_help import assert_schema

CHANGELOG = ROOT / "db/on-device"
FIXTURE = ROOT / "design/integration/fixtures/nsdl/nsdl_web_api_ine002z08143.json"
FOUND, UNKNOWN = "INE002Z08143", "INE000A00006"
FACTS = (
    "company",
    "rating",
    "agency",
    "issuerType",
    "couponPercent",
    "faceValue",
    "payoutCycle",
    "secured",
    "maturityDate",
    "creditDay",
    "listingStatus",
    "unrated",
    "agencyRatings",
    "nextInterestDate",
    "nextInterestEstimated",
)


@pytest.fixture(autouse=True)
def only_nsdl(monkeypatch):
    ready = {"nsdl": load_engines().ready["nsdl"]}
    monkeypatch.setattr("backend.src.features.sync.gateways.load_engines", lambda: Engines(ready, {}))
    return ready["nsdl"]


def move_nsdl(monkeypatch, only_nsdl, base_url):
    pages = {name: replace(page, base_url=base_url) for name, page in only_nsdl.config.pages.items()}
    moved = replace(only_nsdl, config=replace(only_nsdl.config, pages=pages))
    monkeypatch.setattr("backend.src.features.sync.gateways.load_engines", lambda: Engines({"nsdl": moved}, {}))


class Sources:
    """A fake of the public sources: answers by ISIN and counts every call."""

    def __init__(self, answer=None):
        self.calls: list[web_double.Request] = []
        self.answer = answer or self.saved

    def saved(self, request: web_double.Request) -> web_double.Response:
        if request.url.params.get("isin", request.url.params.get("search", "")).upper().find(FOUND) >= 0:
            return web_double.Response(200, content=FIXTURE.read_bytes(), headers={"Content-Type": "application/json"})
        return web_double.Response(200, json={"data": [], "count": "0", "status_code": 200})

    def __call__(self, request: web_double.Request) -> web_double.Response:
        self.calls.append(request)
        return self.answer(request)


@contextmanager
def started(folder):
    sources = Sources()
    log.start(folder, "INFO")
    app = build(
        Settings.from_env({"DKBT_DATA_DIR": str(folder)}),
        CHANGELOG,
        transport=web_double.MockTransport(sources),
    )
    nonce = (folder / "run/nonce").read_text()
    try:
        yield app.test_client(), {"X-DKBT-Nonce": nonce}, sources, folder
    finally:
        log.stop()


@pytest.fixture
def engine(tmp_path, only_nsdl):
    """The engine with this test's fake sources; yields (client, headers, sources, folder)."""
    with started(tmp_path) as running:
        yield running


def lines(folder: Path) -> list[dict]:
    text = (folder / "logs/engine.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def events(folder: Path, name: str) -> list[dict]:
    return [line for line in lines(folder) if line.get("event") == name]


def lookup(client, headers, isin):
    return client.get("/watch/lookup", query_string={} if isin is None else {"isin": isin}, headers=headers)


def assert_contract(body: dict) -> None:
    assert_schema("lookup.json", body)


def test_FEAT009_AC1_TC1_found(engine):
    client, headers, sources, _ = engine
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 200
    body = answer.get_json()
    assert_contract(body)
    # isinLocked turns true only when the form applies the answer (applyLookup, FEAT-012); the app shows the
    # locked ISIN chip on Found by itself (FR-008)
    assert (body["isin"], body["state"], body["isinLocked"], body["identitySource"]) == (FOUND, "found", False, "fetch")
    assert body["company"] == "WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED"
    assert body["faceValue"] == {"amountMinor": 10000, "currency": "INR"}  # FVRS100 in the description
    assert body["maturityDate"] == "2028-09-30"  # 30SP28 in the description
    assert body["staleData"] is False
    assert len(sources.calls) == 1


def test_FEAT009_AC1_TC2_engine_turns_letters_to_capitals(engine):
    client, headers, _, _ = engine
    body = lookup(client, headers, FOUND.lower()).get_json()
    assert (body["isin"], body["state"]) == (FOUND, "found")


def test_FEAT009_AC1_TC3_a_fact_the_source_lacks_is_null(engine):
    client, headers, _, _ = engine
    body = lookup(client, headers, FOUND).get_json()
    assert body["rating"] is None and body["agency"] is None and body["couponPercent"] is None


def test_FEAT009_AC2_TC4_not_found(engine):
    client, headers, _, _ = engine
    answer = lookup(client, headers, UNKNOWN)
    body = answer.get_json()
    assert answer.status_code == 200
    assert_contract(body)
    assert (body["isin"], body["state"], body["isinLocked"]) == (UNKNOWN, "notFound", False)
    lists = ("agencyRatings", "ratingSignals", "ratingHistory", "negativeWatches")
    assert [body[name] for name in lists] == [[]] * 4
    assert (body["noEndDate"], body["agenciesDiffer"]) == (False, False)
    assert all(body[name] is None for name in (*FACTS, "agencyName", "assetCover") if name != "agencyRatings")


def test_FEAT009_AC3_TC6_no_network_is_502(engine):
    client, headers, sources, folder = engine
    sources.answer = lambda request: (_ for _ in ()).throw(web_double.ConnectError("no network", request=request))
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 502
    assert answer.get_json()["code"] == "fetchFailed"
    assert len(sources.calls) == 3  # a connect failure is retried, at most 3 attempts (integration-detail 3.11)


def test_FEAT009_AC3_edge4_502_three_times_is_502(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: web_double.Response(502)
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 3


def test_FEAT009_AC3_TC8_a_source_500_is_not_retried(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: web_double.Response(500)
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 1  # 500 is not retried (integration-detail 3.11)


def test_FEAT009_AC3_TC7_the_deadline_ends_a_late_source(engine, monkeypatch):
    from backend.src.features.sync.gateways import client as gateway

    monkeypatch.setattr(gateway, "DEADLINE_S", 1.0)
    client, headers, sources, _ = engine
    sources.answer = lambda request: (time.sleep(2.5), web_double.Response(200, content=FIXTURE.read_bytes()))[1]
    started = time.monotonic()
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 502
    assert time.monotonic() - started < 2.0


def test_FEAT009_AC4_TC9_retry_after_offline_finds_the_bond(engine):
    client, headers, sources, folder = engine
    sources.answer = lambda request: web_double.Response(503)
    assert lookup(client, headers, FOUND).status_code == 502
    sources.answer = sources.saved
    assert lookup(client, headers, FOUND).get_json()["state"] == "found"
    assert [e["status"] for e in events(folder, "request_summary")] == [502, 200]


def test_FEAT009_XC3_TC24_a_page_over_the_size_cap_shows_nothing(engine):
    from backend.src.features.sync.gateways import client as gateway

    client, headers, sources, _ = engine
    big = b'{"data":[],"count":"0","pad":"' + b"x" * gateway.MAX_BYTES + b'"}'
    sources.answer = lambda request: web_double.Response(200, content=big, headers={"Content-Type": "application/json"})
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 502
    assert "WELSPUN" not in answer.get_data(as_text=True)


def test_FEAT009_XC3_edge7_a_page_of_another_shape_is_502(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: web_double.Response(200, json={"rows": "changed"})
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 1  # a parse failure is not retried (integration-detail 3.11)


def test_FEAT009_XC4_TC25_the_problem_never_names_the_isin_or_the_host(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: web_double.Response(504)
    text = lookup(client, headers, FOUND).get_data(as_text=True)
    assert FOUND not in text and "nsdl" not in text.lower()


def test_FEAT009_XC5_TC26_a_plain_http_address_is_refused(tmp_path, monkeypatch, only_nsdl):
    move_nsdl(monkeypatch, only_nsdl, "http://nsdl.com")
    with started(tmp_path) as (client, headers, sources, folder):
        assert lookup(client, headers, FOUND).status_code == 502
        assert sources.calls == []
        assert events(folder, "source_blocked")[0]["source"] == "nsdl"


def test_FEAT009_XC5_TC26_a_host_outside_the_allow_list_is_refused(tmp_path, monkeypatch, only_nsdl):
    move_nsdl(monkeypatch, only_nsdl, "https://example.org")
    with started(tmp_path) as (client, headers, sources, folder):
        assert lookup(client, headers, FOUND).status_code == 502
        assert sources.calls == []
        assert events(folder, "source_blocked")[0]["source"] == "nsdl"


def test_FEAT009_XC6_TC27_no_nonce_is_401_and_no_source_call(engine):
    client, _, sources, folder = engine
    answer = client.get("/watch/lookup", query_string={"isin": FOUND})
    assert answer.status_code == 401
    assert events(folder, "auth_failed") and not events(folder, "outbound_call")
    assert sources.calls == []
    assert events(folder, "request_summary")[0]["operationId"] == "lookupIsin"


def test_FEAT240_XC30_TC107_a_stored_bond_without_the_nonce_is_401(engine):
    client, headers, sources, _ = engine
    assert lookup(client, headers, FOUND).status_code == 200
    asked = len(sources.calls)
    answer = client.get("/watch/lookup", query_string={"isin": FOUND})
    assert answer.status_code == 401
    assert not {"assetCover", "rating", "agencyRatings", "ratingSignals", "ratingHistory"} & set(answer.get_json())
    assert len(sources.calls) == asked


def test_FEAT009_XC7_TC28_a_save_with_an_official_fact_is_refused():
    from backend.src.shared.errors import ValidationFailed
    from backend.src.shared.http.contract import check_body

    body = {"isin": FOUND, "watchState": "watching", "couponPercent": 9.5}
    with pytest.raises(ValidationFailed) as refused:
        check_body("createBond", body)
    assert refused.value.status == 400


@pytest.mark.parametrize("isin", ["INE002Z0814", "INE002Z081433", "INE002Z0814A", "", "INE002Z08 43", None])
def test_FEAT009_XC8_TC29_a_wrong_isin_is_400_and_no_source_call(engine, isin):
    client, headers, sources, folder = engine
    answer = lookup(client, headers, isin)
    assert answer.status_code == 400
    assert answer.get_json()["code"] == "validationError"
    assert sources.calls == [] and not events(folder, "outbound_call")


def test_FEAT009_XC13_TC33_log_lines_and_no_isin(engine):
    client, headers, sources, folder = engine
    lookup(client, headers, FOUND)
    summary = events(folder, "request_summary")
    assert [(s["operationId"], s["status"]) for s in summary] == [("lookupIsin", 200)]
    calls = events(folder, "outbound_call")
    assert len(calls) == len(sources.calls) == 1
    assert {"source", "host", "pathTemplate", "status", "durationMs", "attempt"} <= set(calls[0])
    text = (folder / "logs/engine.jsonl").read_text(encoding="utf-8")
    assert FOUND not in text and FOUND.lower() not in text
    assert "?" not in calls[0]["pathTemplate"] and "isin" not in calls[0]["pathTemplate"].lower()


def note_time(monkeypatch, owner, name, spent):
    """Keeps the seconds of the last call, so that a late answer names the part that was late."""
    work = getattr(owner, name)

    def timed(*args, **more):
        started = time.monotonic()
        try:
            return work(*args, **more)
        finally:
            spent[name] = round(time.monotonic() - started, 3)

    monkeypatch.setattr(owner, name, timed)


@contextmanager
def ticking(every=0.01):
    """The longest gap between ticks: long when the whole computer paused, short when only one call waited."""
    gap, ended = [0.0], threading.Event()

    def tick():
        last = time.monotonic()
        while not ended.wait(every):
            now = time.monotonic()
            gap[0], last = max(gap[0], now - last), now

    clock = threading.Thread(target=tick, daemon=True)
    clock.start()
    try:
        yield gap
    finally:
        ended.set()
        clock.join()


def test_FEAT009_XC14_TC34_the_answer_never_waits_past_the_deadline(engine, monkeypatch):
    """The 30-second deadline at 0.4 s here; the full 30 s is measured on the phone at step 17."""
    from backend.src.features.sync import service, storing
    from backend.src.features.sync.gateways import client as gateway

    monkeypatch.setattr(gateway, "DEADLINE_S", 0.4)
    spent = {}
    note_time(monkeypatch, service.Round, "run", spent)
    note_time(monkeypatch, storing.FetchStore, "keep_run", spent)
    client, headers, sources, _ = engine
    sources.answer = lambda request: (time.sleep(1.0), web_double.Response(502))[1]
    with ticking() as gap:
        for number in range(20):
            gap[0], started, worked = 0.0, time.monotonic(), time.process_time()
            assert lookup(client, headers, FOUND).status_code == 502
            took, worked = time.monotonic() - started, time.process_time() - worked
            why = f"processor {worked:.3f} s, longest gap between ticks {gap[0]:.3f} s"
            assert took < 0.9, f"lookup {number}: {took:.3f} s, of it the websites and the database {spent}; {why}"


def test_FEAT009_AC7_edge16_the_31st_lookup_in_a_minute_waits(engine):
    client, headers, sources, folder = engine
    for _ in range(30):
        assert lookup(client, headers, FOUND).status_code == 200
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 429
    assert answer.get_json()["code"] == "rateLimited"
    assert 0 < int(answer.headers["Retry-After"]) <= 60
    assert len(sources.calls) == 30


def test_FEAT009_AC7_a_source_429_passes_its_wait_to_the_app(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: web_double.Response(429, headers={"Retry-After": "45"})
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 429
    assert int(answer.headers["Retry-After"]) == 45  # 45 s does not fit the 30 s deadline, so it fails fast (3.4)
    assert len(sources.calls) == 1
    again = lookup(client, headers, FOUND)
    assert again.status_code == 429 and len(sources.calls) == 1  # no call while the wait runs (FR-010)


def test_FEAT009_edge2_no_saved_bond_no_duplicate(engine):
    client, headers, _, _ = engine
    body = lookup(client, headers, FOUND).get_json()
    assert body["duplicateInWatchlist"] is False and body["existingBroker"] is None


def watch_entry(folder: Path, isin: str, broker: str) -> None:
    """A saved watchlist entry, written straight into the file (FEAT-021 Save is not built yet)."""
    now = int(time.time() * 1000)
    with sqlite3.connect(folder / "bonds.db") as db:
        db.execute("INSERT INTO issuer_company (id, issuer_code) VALUES (?, ?)", ("0" * 26, isin[3:7]))
        db.execute(
            "INSERT INTO bond_instrument (id, isin, issuer_company_id, last_fetched_at) VALUES (?, ?, ?, ?)",
            ("1" * 26, isin, "0" * 26, now),
        )
        db.execute(
            "INSERT INTO bond_position (id, bond_instrument_id, broker_name, saved_at) VALUES (?, ?, ?, ?)",
            ("2" * 26, "1" * 26, broker, now),
        )


def test_FEAT009_edge2_a_saved_isin_carries_the_duplicate_flag_and_its_broker(engine):
    """lookupIsin has no broker input, so the flag says "this ISIN is on the watchlist" and names the broker;
    the same-broker banner is FEAT-011's (spec §9, decision of 2026-12-23)."""
    client, headers, _, folder = engine
    watch_entry(folder, FOUND, "Zerodha")
    body = lookup(client, headers, FOUND).get_json()
    assert (body["duplicateInWatchlist"], body["existingBroker"]) == (True, "Zerodha")
    other = lookup(client, headers, UNKNOWN).get_json()
    assert (other["duplicateInWatchlist"], other["existingBroker"]) == (None, None)  # notFound: no facts, no flag


def test_FEAT009_edge12_TC1_a_lookup_makes_no_watchlist_entry(engine):
    """The facts of the websites are stored since FEAT-237; the owner's tables stay as they are."""
    client, headers, _, folder = engine
    import sqlite3

    def counts():
        with sqlite3.connect(folder / "bonds.db") as db:
            return [db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLES]  # noqa: S608 - fixed names

    TABLES = ("bond_position", "watchlist_entry", "holding", "monthly_payment", "goal", "change_log")
    before = counts()
    lookup(client, headers, FOUND)
    assert counts() == before


def test_FEAT009_contract_names_the_operation():
    spec = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))
    assert spec["paths"]["/watch/lookup"]["get"]["operationId"] == "lookupIsin"
    from backend.src.features.watchlist import controller

    assert controller.OPERATIONS["lookupIsin"] == ("GET", "/watch/lookup")


def test_FEAT009_XC3_a_gzip_page_over_the_cap_after_decoding_is_502(engine):
    """The cap applies to the decoded size (integration-detail 3.13, decompression guard)."""
    from backend.src.features.sync.gateways import client as gateway

    client, headers, sources, _ = engine
    bomb = gzip.compress(b'{"data":[],"count":"0","pad":"' + b"0" * (gateway.MAX_BYTES + 1) + b'"}')
    assert len(bomb) < gateway.MAX_BYTES
    sources.answer = lambda request: web_double.Response(
        200, content=bomb, headers={"Content-Type": "application/json", "Content-Encoding": "gzip"}
    )
    assert lookup(client, headers, FOUND).status_code == 502


def test_FEAT009_XC3_a_block_page_of_another_type_is_502(engine):
    client, headers, sources, folder = engine
    sources.answer = lambda request: web_double.Response(
        200, content=b"<html>Access denied</html>", headers={"Content-Type": "text/html"}
    )
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 1  # a block page is not retried (3.11)


@pytest.mark.parametrize("target", ["http://www.nsdl.com/web/api/v1/participant/search", "https://example.org/steal"])
def test_FEAT009_XC5_a_redirect_outside_the_allow_list_is_not_followed(engine, target):
    client, headers, sources, folder = engine
    sources.answer = lambda request: web_double.Response(302, headers={"Location": target})
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 1  # the redirect target is never called
    assert events(folder, "source_blocked")


def test_FEAT009_XC5_more_than_three_redirects_are_not_followed(engine):
    client, headers, sources, _ = engine

    def answer(request):
        n = len(sources.calls)
        return web_double.Response(302, headers={"Location": f"{request.url.copy_with(query=None)}?hop={n}"})

    sources.answer = answer
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 4  # the first call and 3 redirects (3.12)


def test_FEAT009_XC6_a_wrong_nonce_is_401_with_the_scheme(engine):
    client, _, sources, folder = engine
    answer = lookup(client, {"X-DKBT-Nonce": "x" * 43}, FOUND)
    assert answer.status_code == 401
    assert answer.headers["WWW-Authenticate"] == "DKBT-Nonce"
    assert events(folder, "auth_failed")[0]["reason"] == "wrong"
    assert sources.calls == []


@pytest.mark.parametrize("status", [400, 401, 403, 404, 410, 418])
def test_FEAT009_AC3_a_source_answer_that_is_never_retried(engine, status):
    client, headers, sources, _ = engine
    sources.answer = lambda request: web_double.Response(status)
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 1  # integration-detail 3.11


def test_FEAT009_AC7_a_source_429_without_retry_after_waits_60_seconds(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: web_double.Response(429)
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 429
    assert int(answer.headers["Retry-After"]) == 60  # DS-05 cooldown


def test_FEAT009_AC7_a_wait_over_24_hours_is_a_24_hour_block(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: web_double.Response(429, headers={"Retry-After": str(3 * 86400)})
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 429
    assert int(answer.headers["Retry-After"]) == 86400  # capped at 24 h, longer is a block (3.4, 7.6)


def test_FEAT009_contract_headers(engine):
    client, headers, sources, _ = engine
    assert lookup(client, headers, FOUND).headers["Cache-Control"] == "no-store"
    sources.answer = lambda request: web_double.Response(429, headers={"Retry-After": "45"})
    answer = lookup(client, headers, FOUND)
    assert {"Retry-After", "RateLimit-Policy", "RateLimit"} <= set(answer.headers.keys())


def test_FEAT009_edge10_empty_and_absent_source_values_are_null(engine):
    """§3 row 10: Rating null, Agency absent, Coupon an empty string — each becomes null."""
    client, headers, sources, _ = engine
    record = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record["data"][0].update({"credit_rating": None, "coupon_rate": "", "face_value": "100"})
    sources.answer = lambda request: web_double.Response(200, json=record)
    body = lookup(client, headers, FOUND).get_json()
    assert (body["rating"], body["agency"], body["couponPercent"]) == (None, None, None)
    assert body["faceValue"] == {"amountMinor": 10000, "currency": "INR"}


def test_FEAT009_edge11_a_29_february_maturity(engine):
    client, headers, sources, _ = engine
    record = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record["data"][0]["isin_description__value"] = '"WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED OCD 29FB28 FVRS100"'
    sources.answer = lambda request: web_double.Response(200, json=record)
    assert lookup(client, headers, FOUND).get_json()["maturityDate"] == "2028-02-29"


def test_FEAT009_AC8_TC20_a_restarted_engine_refuses_the_old_nonce_then_answers(engine):
    """The engine half of TC-20: a new start writes a new nonce; the old one gets 401, the new one 200."""
    client, old, sources, folder = engine
    restarted = build(
        Settings.from_env({"DKBT_DATA_DIR": str(folder)}), CHANGELOG, transport=web_double.MockTransport(sources)
    ).test_client()
    new = {"X-DKBT-Nonce": (folder / "run/nonce").read_text()}
    assert new != old
    assert lookup(restarted, old, FOUND).status_code == 401
    assert len(events(folder, "auth_failed")) == 1 and not events(folder, "outbound_call")
    assert lookup(restarted, new, FOUND).get_json()["state"] == "found"
    assert len(sources.calls) == 1


def test_FEAT009_AC7_a_short_source_wait_is_waited_out(engine, quick_waits):
    """A source 429 whose Retry-After fits the deadline is waited out and asked once more (3.4)."""
    client, headers, sources, _ = engine
    sources.answer = lambda request: (
        web_double.Response(429, headers={"Retry-After": "2"})
        if len(sources.calls) == 1
        else web_double.Response(200, content=FIXTURE.read_bytes(), headers={"Content-Type": "application/json"})
    )
    assert lookup(client, headers, FOUND).get_json()["state"] == "found"
    assert 2 in quick_waits
    assert len(sources.calls) == 2
