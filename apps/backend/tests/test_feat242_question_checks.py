"""A flat request is checked without the library, by the same rules and with the same words (FEAT-242 XC-30)."""

import itertools
import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from backend.src.shared.errors import ValidationFailed
from backend.src.shared.http import contract
from watchlist_help import running

ROOT = Path(__file__).resolve().parents[3]
LOAD_LATER = contract.load_later
SIGNS = (
    "",
    "a",
    "é",
    "₹",
    "0",
    " ",
    "\n",
    "2026",
    "2026\n",
    "2026-02",
    "2026-02-30",
    "2026-12-29",
    "true",
    "INE002Z08143",
)
VALUES = (*SIGNS, "INE002Z0814A", "ine002z08143", "X" * 11, "X" * 13, "x" * 200, "x" * 201, "₹" * 200, "₹" * 201)
NUMBERS = (
    [],
    {},
    0,
    1,
    -1,
    31,
    32,
    99,
    100,
    101,
    200,
    201,
    1000,
    1001,
    10**17,
    0.0,
    0.5,
    100.0,
    100.5,
    True,
    False,
    None,
)
QUESTIONS = {(name, "query"): rules["query"] for name, rules in contract.operations().items()}
BODIES = {(name, "body"): rules["body"] for name, rules in contract.operations().items() if "body" in rules}
FLAT = QUESTIONS | {name: rules for name, rules in BODIES.items() if contract.is_flat(rules)}


def same(name, rules, values):
    ours = sorted(contract.broken_here(rules, values))
    library = sorted(contract.broken_by_library(*name, values))
    return ours == library, bool(library)


def right(rule):
    """One value that fits."""
    kept = [one for one in (*rule.get("enum", ()), *VALUES, *NUMBERS) if not contract.broken_by_value(rule, one)]
    return kept[0]


def cases(rules):
    known = rules.get("properties", {})
    good = {name: right(rule) for name, rule in known.items()}
    yield from ({}, good, good | {"other": "1"}, {"other": [1]}, {"other": "1", "more": 2})
    for name, rule in known.items():
        yield {one: value for one, value in good.items() if one != name}
        for value in (*rule.get("enum", ()), *VALUES, *NUMBERS):
            yield {name: value}
            yield good | {name: value}
    for one, two in itertools.combinations(known, 2):
        yield from ({one: a, two: b} for a, b in itertools.product((*VALUES[::5], *NUMBERS[::4]), repeat=2))


def test_FEAT242_XC30_TC136_every_question_is_refused_like_by_the_library():
    assert ("setWatchSort", "body") in FLAT
    assert ("createBond", "body") not in FLAT
    assert [name for name, rules in QUESTIONS.items() if not contract.is_flat(rules)] == []
    seen = {}
    for name, rules in FLAT.items():
        for values in cases(rules):
            is_same, is_refused = same(name, rules, values)
            assert is_same, (name, values)
            seen[is_refused] = seen.get(is_refused, 0) + 1
    assert min(seen[True], seen[False]) > 300, seen


@pytest.mark.parametrize("rule", ["maximum", "minimum", "maxLength", "minLength", "pattern", "enum", "type"])
def test_FEAT242_XC30_TC137_a_planted_difference_is_found(rule):
    """The small check with one rule less must differ from the library somewhere."""

    def without(rules):
        of_values = {
            name: {k: v for k, v in one.items() if k != rule} for name, one in rules.get("properties", {}).items()
        }
        return rules | {"properties": of_values}

    assert any(not same(name, without(rules), values)[0] for name, rules in FLAT.items() for values in cases(rules))


def test_FEAT242_XC30_TC138_a_rule_that_is_not_known_goes_to_the_library(monkeypatch):
    rules = {"type": "object", "additionalProperties": False, "required": []}
    rules["properties"] = {"limit": {"type": "integer", "multipleOf": 10}}
    monkeypatch.setattr(contract, "operations", lambda: {"newOne": {"query": rules}})
    contract.check("newOne", "query", {"limit": 20})
    with pytest.raises(ValidationFailed) as refused:
        contract.check("newOne", "query", {"limit": 25})
    assert refused.value.errors == [{"field": "query:/limit", "message": "does not meet the rule: multipleOf"}]


FIRST_LIST = """
import sys, os
sys.path[:0] = [r"{apps}", r"{steps}"]
from pathlib import Path
from backend.src.app import build
from backend.src.shared.config import Settings
from backend.src.shared.http import contract
contract.load_later = lambda: None
folder = Path(r"{folder}")
app = build(Settings.from_env({{"DKBT_DATA_DIR": str(folder)}}), Path(r"{changelog}"))
sent = {{"X-DKBT-Nonce": (folder / "run/nonce").read_text()}}
asked = ("/health", "/sync", "/bonds?view=watching&sort=company&limit=5", "/alerts?limit=5", "/watch/months?isin=INE002Z08143")
print([app.test_client().get(one, headers=sent).status_code for one in (*asked, "/bonds?limit=0")])
key = {{"Idempotency-Key": "00000000-0000-4000-8000-000000000001"}}
for sort in ("company", "wrong"):
    print(app.test_client().post("/watch/sort", headers=sent | key, json={{"sort": sort}}).status_code)
    key = {{"Idempotency-Key": "00000000-0000-4000-8000-000000000002"}}
print("openapi_schema_validator" in sys.modules)
"""


def test_FEAT242_XC30_TC139_the_first_list_and_its_order_do_not_load_the_library(tmp_path):
    text = FIRST_LIST.format(
        apps=ROOT / "apps", steps=ROOT / "tools/db-changelog", folder=tmp_path, changelog=ROOT / "db/on-device"
    )
    found = subprocess.run([sys.executable, "-B", "-c", text], capture_output=True, text=True, check=True)  # noqa: S603 - this file
    assert found.stdout.splitlines() == ["[200, 200, 200, 200, 200, 400]", "204", "400", "False"]


@pytest.fixture
def loading(monkeypatch):
    """The loading in the background is on again, without its pause; `timers` are those that were started."""
    timers = []

    class Timer(threading.Timer):
        def __init__(self, pause, work):
            super().__init__(0, work)
            timers.append((pause, self))

    monkeypatch.setattr(contract, "threading", type("Fake", (), {"Timer": Timer}))
    monkeypatch.setattr(contract, "_load_begun", threading.Lock())
    monkeypatch.setattr("backend.src.shared.http.load_later", LOAD_LATER)
    return timers


def of_the_loading(folder):
    lines = (folder / "logs/engine.jsonl").read_text(encoding="utf-8").splitlines()
    return [one for one in map(json.loads, lines) if one.get("jobType") == contract.LOAD_JOB]


def test_FEAT242_XC30_TC140_the_library_comes_once_after_the_first_list(tmp_path, monkeypatch, loading):
    with running(tmp_path, monkeypatch) as engine:
        engine.ask("getSyncState", "GET", "/sync")
        assert loading == [], "the start of the app comes first"
        for _ in range(3):
            engine.bonds().close()  # the answer was sent
        ((pause, timer),) = loading
        timer.join(20)
        ((name, done),) = [(one["event"], one) for one in of_the_loading(tmp_path)]
        assert (pause, name) == (2.0, "job_finished")
        assert done["durationMs"] >= 0


def test_FEAT242_XC30_TC141_a_failed_loading_is_told_and_never_lets_a_body_pass(tmp_path, monkeypatch, loading):
    def broken(name, part):
        raise ImportError("a file is damaged")

    with running(tmp_path, monkeypatch) as engine:
        with monkeypatch.context() as patch:
            patch.setattr(contract, "checker", broken)
            engine.bonds().close()  # the answer was sent
            loading[0][1].join(20)
            (told,) = of_the_loading(tmp_path)
            assert (told["event"], told["excType"]) == ("job_failed", "ImportError")
            assert engine.save(isin="wrong").status_code == 500
        assert engine.save(isin="wrong").status_code == 400
