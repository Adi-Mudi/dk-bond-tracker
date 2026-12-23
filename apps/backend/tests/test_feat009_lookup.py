"""FEAT-009 ISIN lookup + Fetch — the engine half of the acceptance tests (docs/specs/FEAT-009.md §8).

Written first (kit step 7.4): every test fails today under xfail(strict=True) because the engine has no lookupIsin
route and no source gateway yet. The build (steps 10-13) removes the marks one slice at a time.

The fake sources are an httpx.MockTransport handed to build(); nothing leaves the computer. The screen half of the
cases (the app's states, chips, field message, wait message, one lookup at a time, the 401 resend) is in
apps/frontend/test/features/watchlist/feat009_fetch_test.dart.
"""

import json
import sys
import time
from pathlib import Path

import httpx
import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src.app import build
from backend.src.shared import logging as log
from backend.src.shared.config import Settings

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
)
NOT_BUILT = pytest.mark.xfail(strict=True, reason="FEAT-009 is not built yet: no lookupIsin route, no source gateway")
pytestmark = NOT_BUILT


class Sources:
    """A fake of the public sources: answers by ISIN and counts every call."""

    def __init__(self, answer=None):
        self.calls: list[httpx.Request] = []
        self.answer = answer or self.saved

    def saved(self, request: httpx.Request) -> httpx.Response:
        if request.url.params.get("isin", request.url.params.get("search", "")).upper().find(FOUND) >= 0:
            return httpx.Response(200, content=FIXTURE.read_bytes(), headers={"Content-Type": "application/json"})
        return httpx.Response(200, json={"data": [], "count": "0", "status_code": 200})

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        return self.answer(request)


@pytest.fixture
def engine(tmp_path):
    """The engine with this test's fake sources; yields (client, headers, sources, folder)."""
    sources = Sources()
    log.start(tmp_path, "INFO")
    app = build(
        Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}),
        CHANGELOG,
        transport=httpx.MockTransport(sources),
    )
    nonce = (tmp_path / "run/nonce").read_text()
    yield app.test_client(), {"X-DKBT-Nonce": nonce}, sources, tmp_path
    log.stop()


def lines(folder: Path) -> list[dict]:
    text = (folder / "logs/engine.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def events(folder: Path, name: str) -> list[dict]:
    return [line for line in lines(folder) if line.get("event") == name]


def lookup(client, headers, isin):
    return client.get("/watch/lookup", query_string={"isin": isin}, headers=headers)


def lookup_schema() -> dict:
    """lookup.json with the shared types of the contract folder put inside it."""
    folder = ROOT / "contracts"
    shared = json.loads((folder / "shared-conventions.json").read_text(encoding="utf-8"))
    text = (folder / "schemas/lookup.json").read_text(encoding="utf-8").replace("../shared-conventions.json#", "#")
    return {**json.loads(text), "$defs": shared["$defs"]}


def assert_contract(body: dict) -> None:
    jsonschema.Draft202012Validator(lookup_schema()).validate(body)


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
    assert all(body[name] is None for name in FACTS)


def test_FEAT009_AC3_TC6_no_network_is_502(engine):
    client, headers, sources, folder = engine
    sources.answer = lambda request: (_ for _ in ()).throw(httpx.ConnectError("no network", request=request))
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 502
    assert answer.get_json()["code"] == "fetchFailed"
    assert len(sources.calls) == 3  # a connect failure is retried, at most 3 attempts (integration-detail 3.11)


def test_FEAT009_AC3_edge4_502_three_times_is_502(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: httpx.Response(502)
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 3


def test_FEAT009_AC3_TC8_a_source_500_is_not_retried(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: httpx.Response(500)
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 1  # 500 is not retried (integration-detail 3.11)


def test_FEAT009_AC3_TC7_the_deadline_ends_a_late_source(engine, monkeypatch):
    from backend.src.features.sync.gateways import client as gateway

    monkeypatch.setattr(gateway, "DEADLINE_S", 1.0)
    client, headers, sources, _ = engine
    sources.answer = lambda request: (time.sleep(2.5), httpx.Response(200, content=FIXTURE.read_bytes()))[1]
    started = time.monotonic()
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 502
    assert time.monotonic() - started < 2.0


def test_FEAT009_AC4_TC9_retry_after_offline_finds_the_bond(engine):
    client, headers, sources, folder = engine
    sources.answer = lambda request: httpx.Response(503)
    assert lookup(client, headers, FOUND).status_code == 502
    sources.answer = sources.saved
    assert lookup(client, headers, FOUND).get_json()["state"] == "found"
    assert [e["status"] for e in events(folder, "request_summary")] == [502, 200]


def test_FEAT009_XC3_TC24_a_page_over_the_size_cap_shows_nothing(engine):
    from backend.src.features.sync.gateways import client as gateway

    client, headers, sources, _ = engine
    big = b'{"data":[],"count":"0","pad":"' + b"x" * gateway.MAX_BYTES + b'"}'
    sources.answer = lambda request: httpx.Response(200, content=big, headers={"Content-Type": "application/json"})
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 502
    assert "WELSPUN" not in answer.get_data(as_text=True)


def test_FEAT009_XC3_edge7_a_page_of_another_shape_is_502(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: httpx.Response(200, json={"rows": "changed"})
    assert lookup(client, headers, FOUND).status_code == 502
    assert len(sources.calls) == 1  # a parse failure is not retried (integration-detail 3.11)


def test_FEAT009_XC4_TC25_the_problem_never_names_the_isin_or_the_host(engine):
    client, headers, sources, _ = engine
    sources.answer = lambda request: httpx.Response(504)
    text = lookup(client, headers, FOUND).get_data(as_text=True)
    assert FOUND not in text and "nsdl" not in text.lower()


def test_FEAT009_XC5_TC26_a_plain_http_address_is_refused(engine, monkeypatch):
    from backend.src.features.sync.gateways import nsdl

    monkeypatch.setattr(nsdl, "ENDPOINT", nsdl.ENDPOINT.replace("https://", "http://", 1))
    client, headers, sources, folder = engine
    assert lookup(client, headers, FOUND).status_code == 502
    assert sources.calls == []
    assert events(folder, "source_blocked")[0]["source"] == "NSDL"


def test_FEAT009_XC5_TC26_a_host_outside_the_allow_list_is_refused(engine, monkeypatch):
    from backend.src.features.sync.gateways import nsdl

    monkeypatch.setattr(nsdl, "ENDPOINT", "https://example.org/web/api/v1/participant/search")
    client, headers, sources, folder = engine
    assert lookup(client, headers, FOUND).status_code == 502
    assert sources.calls == []
    assert events(folder, "source_blocked")


def test_FEAT009_XC6_TC27_no_nonce_is_401_and_no_source_call(engine):
    client, _, sources, folder = engine
    answer = client.get("/watch/lookup", query_string={"isin": FOUND})
    assert answer.status_code == 401
    assert events(folder, "auth_failed") and not events(folder, "outbound_call")
    assert sources.calls == []
    assert events(folder, "request_summary")[0]["operationId"] == "lookupIsin"


def test_FEAT009_XC7_TC28_a_save_with_an_official_fact_is_refused():
    from backend.src.shared.errors import ValidationFailed
    from backend.src.shared.http.contract import check_body

    body = {"isin": FOUND, "watchState": "watching", "couponPercent": 9.5}
    with pytest.raises(ValidationFailed) as refused:
        check_body("createBond", body)
    assert refused.value.status == 400


@pytest.mark.parametrize("isin", ["INE002Z0814", "INE002Z081433", "INE002Z0814A", "", "INE002Z08 43"])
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
    assert FOUND not in (folder / "logs/engine.jsonl").read_text(encoding="utf-8")


def test_FEAT009_XC14_TC34_the_answer_never_waits_past_the_deadline(engine, monkeypatch):
    """The 30-second deadline at 0.4 s here; the full 30 s is measured on the phone at step 17."""
    from backend.src.features.sync.gateways import client as gateway

    monkeypatch.setattr(gateway, "DEADLINE_S", 0.4)
    client, headers, sources, _ = engine
    sources.answer = lambda request: (time.sleep(1.0), httpx.Response(502))[1]
    for _ in range(20):
        started = time.monotonic()
        assert lookup(client, headers, FOUND).status_code == 502
        assert time.monotonic() - started < 0.9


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
    sources.answer = lambda request: httpx.Response(429, headers={"Retry-After": "45"})
    answer = lookup(client, headers, FOUND)
    assert answer.status_code == 429
    assert int(answer.headers["Retry-After"]) == 45  # 45 s does not fit the 30 s deadline, so it fails fast (3.4)
    assert len(sources.calls) == 1
    again = lookup(client, headers, FOUND)
    assert again.status_code == 429 and len(sources.calls) == 1  # no call while the wait runs (FR-010)


def test_FEAT009_edge2_the_answer_carries_the_duplicate_flag(engine):
    client, headers, _, _ = engine
    body = lookup(client, headers, FOUND).get_json()
    assert body["duplicateInWatchlist"] is False and body["existingBroker"] is None


def test_FEAT009_edge12_a_lookup_stores_nothing(engine):
    client, headers, _, folder = engine
    import sqlite3

    def counts():
        with sqlite3.connect(folder / "bonds.db") as db:
            return [db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLES]  # noqa: S608 - fixed names

    TABLES = ("issuer_company", "bond_instrument", "fetch_run", "source_snapshot", "instrument_change")
    before = counts()
    lookup(client, headers, FOUND)
    assert counts() == before


def test_FEAT009_contract_names_the_operation():
    spec = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))
    assert spec["paths"]["/watch/lookup"]["get"]["operationId"] == "lookupIsin"
    from backend.src.features.watchlist import routes  # the route module the build adds

    assert routes.OPERATIONS == {"lookupIsin": ("GET", "/watch/lookup")}
