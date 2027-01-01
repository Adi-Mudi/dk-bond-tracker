"""Every request is checked without the library, by the same rules, in the same order and with the same words (FEAT-242 XC-30)."""

import json
import random
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from backend.src.shared.http import contract, create_app
from jsonschema import Draft202012Validator
from watchlist_help import NO_OWN, TYPED, running

ROOT = Path(__file__).resolve().parents[3]
TEXTS = (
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
    "2026-12-29\n",
    "true",
    "AA+",
    "INE002Z08143",
    "INE002Z0814A",
    "ine002z08143",
    *(sign * number for sign in ("x", "₹") for number in (11, 13, 60, 61, 120, 121, 200, 201)),
)
NUMBERS = (0, 1, -1, 31, 32, 99, 100, 101, 200, 201, 1000, 1001, 10**17, 0.0, 0.5, 100.0, 100.5, True, False, None)
SIMPLE = (*TEXTS, *NUMBERS, [], ["INR"], {}, {"amountMinor": 1})
PARTS = {(name, part): rules for name, parts in contract.operations().items() for part, rules in parts.items()}
KINDS = sorted({*contract.BREAKS, "items", "properties", "required"})


def exact(rules):
    """The same rules, but the end of a pattern is the end of the text: for the library a line break may follow."""
    if isinstance(rules, dict):
        found = {name: exact(one) for name, one in rules.items()}
        if isinstance(found.get("pattern"), str) and contract.whole_text(found["pattern"]):
            found["pattern"] = found["pattern"][:-1] + r"\Z"
        return found
    return [exact(one) for one in rules] if isinstance(rules, list) else rules


def by_library(rules, value):
    return by_the_plain_library(exact(rules), value)


def by_the_plain_library(rules, value):
    return [
        ("".join(f"/{step}" for step in error.absolute_path), error.validator)
        for error in Draft202012Validator(rules).iter_errors(value)
    ]


def by_us(rules, value):
    return list(contract.broken_here(rules, value))


def right(rules):
    """One value that the library lets through, with every name of an object."""
    words = (*rules.get("enum", ()), *((rules["const"],) if "const" in rules else ()))
    objects = [{name: right(one) for name, one in rules["properties"].items()}] if "properties" in rules else []
    inside = [right(one) for one in rules.get("oneOf", ())]
    return next(one for one in (*words, *objects, *inside, *SIMPLE) if not by_library(rules, one))


def values_of(rules):
    """Right and wrong ones, with one fault at a time."""
    yield from (*rules.get("enum", ()), *SIMPLE)
    for one in rules.get("oneOf", ()):
        if "properties" in one:
            yield from values_of(one)
    if "properties" in rules:
        good = right(rules)
        yield from (good, good | {"other": 1}, {"other": 1, "more": 2})
        for name, one in rules["properties"].items():
            yield {key: value for key, value in good.items() if key != name}
            for value in values_of(one):
                yield good | {name: value}
    if "items" in rules:
        good = right(rules["items"])
        yield from ([good], [good, 1], [good] * rules["maxItems"], [good] * (rules["maxItems"] + 1))
        yield from ([good, value] for value in values_of(rules["items"]))


def mixed(rules, chance):
    """Several faults at once, also in an object that stands in an object."""
    choice = chance.choice(rules["oneOf"]) if "oneOf" in rules else rules
    if "properties" not in choice or chance.random() < 0.1:
        return right(rules) if chance.random() < 0.5 else chance.choice((*rules.get("enum", ()), *SIMPLE))
    found = {name: mixed(one, chance) for name, one in choice["properties"].items() if chance.random() < 0.8}
    return found | ({"other": 1} if chance.random() < 0.2 else {})


def cases(rules):
    yield from values_of(rules)
    chance = random.Random(242)  # noqa: S311 - the same cases in every run
    yield from (mixed(rules, chance) for _ in range(100))


def test_FEAT242_XC30_TC136_every_request_is_refused_like_by_the_library():
    let_through = refused = most = 0
    for name, rules in PARTS.items():
        for value in cases(rules):
            library = by_library(rules, value)
            assert by_us(rules, value) == library, (name, value)
            let_through, refused, most = let_through + (not library), refused + bool(library), max(most, len(library))
    assert (let_through > 1000, refused > 10_000, most > 10) == (True, True, True), (let_through, refused, most)


def test_FEAT242_XC30_TC136_nothing_passes_that_the_plain_library_refuses():
    stricter = set()
    for name, rules in PARTS.items():
        for value in cases(rules):
            library, ours = by_the_plain_library(rules, value), by_us(rules, value)
            if library != ours:
                assert ours and len(ours) >= len(library), (name, value)
                stricter.add(name[0])
                assert "\\n" in json.dumps(value), (name, value)
    assert "createBond" in stricter


@pytest.mark.parametrize(
    ("value", "whole"),
    [("0.99999999999999999999", False), ("5.0", True), ("5.5", False), ("1E+999999", True), ("1E-999999", False)],
)
def test_FEAT242_XC30_TC145_an_exact_number_is_whole_or_not(value, whole):
    assert contract.is_type(Decimal(value), "integer") is whole
    assert contract.is_type(Decimal(value), "number")
    assert not contract.is_type(Decimal(value), "string")


def without(rules, kind):
    """The rules with one kind less, at every depth."""
    kept = {name: wanted for name, wanted in rules.items() if name != kind}
    if "properties" in kept:
        kept["properties"] = {name: without(one, kind) for name, one in kept["properties"].items()}
    if "oneOf" in kept:
        kept["oneOf"] = [without(one, kind) for one in kept["oneOf"]]
    if "items" in kept:
        kept["items"] = without(kept["items"], kind)
    return kept


@pytest.mark.parametrize("kind", KINDS)
def test_FEAT242_XC30_TC137_a_kind_of_rule_that_is_left_out_is_found(kind):
    changed = ((rules, without(rules, kind)) for rules in PARTS.values())
    assert any(
        by_us(less, value) != by_library(rules, value)
        for rules, less in changed
        if less != rules
        for value in cases(rules)
    )


TEXT, MULTIPLE = {"type": "string"}, {"type": "integer", "multipleOf": 10}
UNKNOWN = {
    "in a value": ({"properties": {"a": MULTIPLE}}, {"a": 25}),
    "in an object in an object": ({"properties": {"a": {"properties": {"b": MULTIPLE}}}}, {"a": {"b": 25}}),
    "in one of": ({"properties": {"a": {"oneOf": [MULTIPLE, {"type": "null"}]}}}, {"a": 25}),
    "in a list": ({"properties": {"a": {"type": "array", "items": MULTIPLE}}}, {"a": [25]}),
    "a list with every value once": ({"properties": {"a": {"uniqueItems": True}}}, {"a": [1, 1]}),
    "a number as word": ({"properties": {"a": {"enum": [1, "1"]}}}, {"a": True}),
    "a number as fixed value": ({"properties": {"a": {"const": 1}}}, {"a": True}),
    "a rule for other names": ({"additionalProperties": TEXT}, {"a": 1}),
    "names by a pattern": ({"patternProperties": {"^a": TEXT}}, {"a": 1}),
    "another name of a rule": ({"properties": {"a": {"exclusiveMinimum": 0}}}, {"a": 0}),
    "a pattern for a part of the text": ({"properties": {"a": {"pattern": "^a"}}}, {"a": "ba"}),
    "nothing is right": ({"properties": {"a": False}}, {"a": 0}),
}


@pytest.mark.parametrize("case", UNKNOWN)
def test_FEAT242_XC30_TC138_a_rule_that_is_not_known_stops_the_start(case, monkeypatch):
    rules, wrong = UNKNOWN[case]
    assert by_library(rules, wrong) and not contract.is_known(rules)
    monkeypatch.setattr(contract, "operations", lambda: {"old": {"query": {}}, "newOne": {"body": rules}})
    with pytest.raises(RuntimeError, match="does not know: newOne body$"):
        create_app("key")


ENGINE = """
import json, sys
from pathlib import Path
folder = Path(sys.argv[1])
given = json.loads((folder / "given.json").read_text())
sys.path[:0] = given["paths"]
from backend.src.app import build
from backend.src.shared.config import Settings
from backend.src.shared.errors import ValidationFailed
from backend.src.shared.http import contract, create_app
app = build(Settings.from_env({"DKBT_DATA_DIR": str(folder)}), Path(given["changelog"]))
nonce, number = {"X-DKBT-Nonce": (folder / "run/nonce").read_text()}, iter(range(1000, 10000))
def ask(method, path, body=None, version=None):
    key = {"Idempotency-Key": f"00000000-0000-4000-8000-00000000{next(number)}"} if method in ("POST", "PATCH") else {}
    seen = {"If-Match": version} if version else {}
    return app.test_client().open(path, method=method, json=body, headers=nonce | key | seen)
wrong = {}
for rule in app.url_map.iter_rules():
    path = rule.rule.replace("<", "").replace(">", "")
    for method in rule.methods - {"HEAD", "OPTIONS"}:
        wrong[f"{rule.endpoint} query"] = ask(method, path + "?other=1").status_code
        if "body" in contract.operations()[rule.endpoint]:
            wrong[f"{rule.endpoint} body"] = ask(method, path, {"other": 1}).status_code
refused = []
for name, part, value in given["requests"]:
    try:
        contract.check(name, part, value)
    except ValidationFailed:
        refused.append([name, part])
bond = ask("POST", "/bonds", given["bond"])
used = [bond.status_code] + [
    ask(*one).status_code
    for one in (
        ("PATCH", f"/bonds/{bond.json.get('id')}", {"qty": 3}, bond.headers["ETag"]),
        ("POST", "/watch/sort", {"sort": "company"}),
        *(("GET", path) for path in given["asked"]),
    )
]
print(json.dumps({"wrong": wrong, "refused": refused, "used": used, "loaded": "jsonschema" in sys.modules}))
"""


def test_FEAT242_XC30_TC139_no_request_of_the_contract_loads_the_library(tmp_path):
    good = [[name, part, right(rules)] for (name, part), rules in PARTS.items()]
    own = NO_OWN | {"company": "Typed Limited"}
    for typed in TYPED.values():
        own |= typed
    given = {
        "paths": [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")],
        "changelog": str(ROOT / "db/on-device"),
        "requests": [*good, *([name, part, {"other": 1}] for name, part, _ in good)],
        "bond": {"isin": "INE002Z08143", "watchState": "watching", "confirmedRisk": "high", "ownValues": own}
        | {"expectedYieldPercent": 9.6},
        "asked": ["/health", "/sync", "/bonds?view=watching&limit=5", "/alerts?limit=5"],
    }
    (tmp_path / "given.json").write_text(json.dumps(given), encoding="utf-8")
    found = subprocess.run(  # noqa: S603 - the text above
        [sys.executable, "-B", "-c", ENGINE, str(tmp_path)], capture_output=True, text=True, check=False
    )
    assert found.returncode == 0, found.stderr
    told = json.loads(found.stdout)
    assert {"getBonds query", "createBond body", "updateBond body"} <= told["wrong"].keys()
    assert set(told["wrong"].values()) == {400}, told["wrong"]
    assert told["refused"] == [[name, part] for name, part, _ in good]
    assert told["used"] == [201, 200, 204, 200, 200, 200, 200]
    assert told["loaded"] is False


def test_FEAT242_XC30_TC140_every_rule_of_the_contract_is_known():
    """When this fails, the contract has a new kind of rule: the engine would not start."""
    assert [name for name, rules in PARTS.items() if not contract.is_known(rules)] == []


def test_FEAT242_XC30_TC141_a_wrong_save_is_refused_and_a_right_one_kept(tmp_path, monkeypatch):
    with running(tmp_path, monkeypatch) as engine:
        assert engine.save(isin="wrong").status_code == 400
        assert engine.saved()["watchState"] == "watching"


MONEY = {
    "type": "object",
    "additionalProperties": False,
    "required": ["amountMinor", "currency"],
    "properties": {"amountMinor": {"type": "integer", "minimum": 0}, "currency": {"type": "string", "const": "INR"}},
}
OR_NOTHING = {"oneOf": [MONEY, {"type": "null"}]}
OVERLAP = {"oneOf": [{"type": "string", "maxLength": 3}, {"type": ["string", "null"], "minLength": 2}]}
INSIDE = {"type": "object", "properties": {"price": MONEY, "note": {"type": ["string", "null"], "maxLength": 2}}}
FIT = {"amountMinor": 1, "currency": "INR"}
LIST = {"type": "array", "maxItems": 2, "items": MONEY}
SIX_KINDS = {
    "one of: the first": (OR_NOTHING, FIT, []),
    "one of: the second": (OR_NOTHING, None, []),
    "one of: none, wrong type": (OR_NOTHING, "INR", [("", "oneOf")]),
    "one of: none, unknown name": (OR_NOTHING, FIT | {"other": 1}, [("", "oneOf")]),
    "one of: none, several faults": (OR_NOTHING, {"amountMinor": -1, "other": 1}, [("", "oneOf")]),
    "one of: only the first": (OVERLAP, "a", []),
    "one of: only the second": (OVERLAP, "long", []),
    "one of: both": (OVERLAP, "ab", [("", "oneOf")]),
    "one of: neither": (OVERLAP, 5, [("", "oneOf")]),
    "object in object: right": (INSIDE, {"price": FIT}, []),
    "object in object: unknown name": (INSIDE, {"price": FIT | {"x": 1}}, [("/price", "additionalProperties")]),
    "object in object: null": (INSIDE, {"price": None}, [("/price", "type")]),
    "object in object: a list": (INSIDE, {"price": [FIT]}, [("/price", "type")]),
    "object in object: several faults": (
        INSIDE,
        {"note": "long", "price": {"currency": 5, "other": 1}},
        [
            ("/price", "additionalProperties"),
            ("/price", "required"),
            ("/price/currency", "type"),
            ("/price/currency", "const"),
            ("/note", "maxLength"),
        ],
    ),
    "fixed value: right": ({"const": "INR"}, "INR", []),
    "fixed value: other letters": ({"const": "INR"}, "inr", [("", "const")]),
    "fixed value: null": ({"const": "INR"}, None, [("", "const")]),
    "fixed value: a list": ({"const": "INR"}, ["INR"], [("", "const")]),
    "several types: the first": ({"type": ["integer", "null"], "minimum": 1}, 5.0, []),
    "several types: null": ({"type": ["integer", "null"], "minimum": 1}, None, []),
    "several types: neither": ({"type": ["integer", "null"], "minimum": 1}, 0.5, [("", "type"), ("", "minimum")]),
    "several types: a flag": ({"type": ["integer", "null"], "minimum": 1}, False, [("", "type")]),
    "null among the words": ({"enum": ["listed", None]}, None, []),
    "null not among the words": ({"enum": ["listed"]}, None, [("", "enum")]),
    "at least one field: none": ({"type": "object", "minProperties": 1}, {}, [("", "minProperties")]),
    "at least one field: one": ({"type": "object", "minProperties": 1}, {"a": None}, []),
    "at least one field: no object": ({"type": "object", "minProperties": 1}, [], [("", "type")]),
    "a list: right": (LIST, [FIT, FIT], []),
    "a list: empty": (LIST, [], []),
    "a list: no list": (LIST, FIT, [("", "type")]),
    "a list: one too many": (LIST, [FIT] * 3, [("", "maxItems")]),
    "a list: the place of a fault": (
        LIST,
        [FIT, {"amountMinor": -1}],
        [("/1", "required"), ("/1/amountMinor", "minimum")],
    ),
    "write only": ({"type": "string", "writeOnly": True}, "secret", []),
}


@pytest.mark.parametrize("case", SIX_KINDS)
def test_FEAT242_XC30_TC145_the_kinds_of_rules_of_a_save(case):
    rules, value, expected = SIX_KINDS[case]
    assert contract.is_known(rules)
    assert by_us(rules, value) == by_library(rules, value) == expected


def fits(rules, value):
    return not by_us(rules, value)


PLANTED = {
    "two that fit are enough": ("oneOf", lambda rules, value: not any(fits(one, value) for one in rules["oneOf"])),
    "only the first choice": ("oneOf", lambda rules, value: not fits(rules["oneOf"][0], value)),
    "only the last choice": ("oneOf", lambda rules, value: not fits(rules["oneOf"][-1], value)),
    "only the first type": ("type", lambda rules, value: not contract.is_type(value, contract.kinds_of(rules)[0])),
    "null fits every type": ("type", lambda rules, value: value is not None and "null" not in contract.kinds_of(rules)),
    "a fixed value in any letters": ("const", lambda rules, value: str(value).upper() != rules["const"]),
    "one field too many": ("minProperties", lambda rules, value: len(value) <= rules["minProperties"]),
    "no unknown name": ("additionalProperties", lambda rules, value: False),
}


@pytest.mark.parametrize("fault", PLANTED)
def test_FEAT242_XC30_TC146_a_planted_fault_in_the_check_is_found(fault, monkeypatch):
    kind, check = PLANTED[fault]
    monkeypatch.setitem(contract.BREAKS, kind, check)
    assert any(by_us(rules, value) != expected for rules, value, expected in SIX_KINDS.values())


def test_FEAT242_XC30_TC147_no_library_for_rules_is_in_the_app():
    lock = (ROOT / "apps/backend/requirements-android.lock").read_text(encoding="utf-8").replace("_", "-").lower()
    names = set(re.findall(r"(?m)^([a-z0-9.-]+)==", lock))
    assert "flask" in names
    assert names & {"openapi-schema-validator", "jsonschema", "pydantic", "pydantic-core", "rpds-py"} == set()
