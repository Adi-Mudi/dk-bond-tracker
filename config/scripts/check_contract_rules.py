"""Does the contract check still stop every mistake it should? Plants one mistake for each rule and looks who finds it.

Each plant changes one thing in a small good contract. The rules are the ones of contracts/.spectral.yaml: our seven own
rules and the standard rules that stop a change (all others of the standard set only warn). A new tool in place of
Spectral must find the same list.

Usage: check_contract_rules.py                   offline: every own rule has a planted mistake
       check_contract_rules.py --spectral FILE   the real program must find each mistake and leave the good contract alone
"""

import argparse
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "contracts/.spectral.yaml"
STOPS = 0  # Spectral's number for an error; contract-lint fails on it, never on a warning
STANDARD = {
    "array-items",
    "invalid-ref",
    "oas3-schema",
    "oas3-server-variables",
    "oas3-valid-schema-example",
    "openapi-tags-uniqueness",
    "operation-operationId-unique",
    "parser",
    "path-params",
}
KEY = {"name": "Idempotency-Key", "in": "header", "required": True, "schema": {"type": "string"}}
PROBLEM = {"description": "Wrong", "content": {"application/problem+json": {"schema": {"type": "object"}}}}
TEXT = {"type": "string"}


def closed(**fields):
    return {"type": "object", "additionalProperties": False, "properties": fields}


def page(schema):
    return {"description": "Good", "content": {"application/json": {"schema": schema}}}


def query(name):
    return {"name": name, "in": "query", "schema": TEXT}


def write(name, schema):
    body = {"content": {"application/json": {"schema": schema}}}
    return {
        "operationId": name,
        "tags": ["bonds"],
        "description": "Writes",
        "parameters": [copy.deepcopy(KEY)],
        "requestBody": body,
        "responses": {"200": page(closed(isin=TEXT)), "400": copy.deepcopy(PROBLEM)},
    }


def good():
    """A small contract that keeps every rule."""
    listed = {
        "type": "object",
        "required": ["items", "nextCursor"],
        "properties": {"items": {"type": "array", "items": {"$ref": "#/components/schemas/Bond"}}, "nextCursor": TEXT},
    }
    return copy.deepcopy(
        {
            "openapi": "3.1.0",
            "info": {"title": "Small", "version": "1.0.0", "description": "Small", "contact": {"name": "Us"}},
            "servers": [{"url": "http://127.0.0.1:{port}", "variables": {"port": {"default": "5000"}}}],
            "tags": [{"name": "bonds"}],
            "paths": {
                "/saved-bonds": {
                    "get": {
                        "operationId": "listBonds",
                        "tags": ["bonds"],
                        "description": "Lists",
                        "parameters": [query("cursor"), query("limit")],
                        "responses": {"200": page(listed), "400": PROBLEM},
                    },
                    "post": write("addBond", closed(isin=TEXT, more=closed(note=TEXT))),
                },
                "/saved-bonds/{isin}": {
                    "parameters": [{"name": "isin", "in": "path", "required": True, "schema": TEXT}],
                    "patch": write("changeBond", closed(note=TEXT)),
                },
            },
            "components": {
                "schemas": {
                    "Bond": closed(
                        isin=TEXT, couponPercent={"type": "number", "examples": [9.5]}, faceValue=closed(currency=TEXT)
                    )
                }
            },
        }
    )


def put(*way):
    """A plant: the last word is the new value, the words before it are the way to it."""
    *steps, last, value = way

    def plant(doc):
        for step in steps:
            doc = doc[step]
        doc[last] = value

    return plant


def drop(*way):
    *steps, last = way

    def plant(doc):
        for step in steps:
            doc = doc[step]
        del doc[last]

    return plant


def rename_path(new):
    def plant(doc):
        doc["paths"][new] = doc["paths"].pop("/saved-bonds")

    return plant


LIST = ("paths", "/saved-bonds", "get")
POST = ("paths", "/saved-bonds", "post")
PATCH = ("paths", "/saved-bonds/{isin}", "patch")
BODY = ("requestBody", "content", "application/json", "schema")
BOND = ("components", "schemas", "Bond", "properties")
RESULT = (*LIST, "responses", "200", "content", "application/json", "schema")

PLANTS = [  # rule, what is wrong, the change
    ("house-camel-case-properties", "snake_case in a shared part", put(*BOND, "face_value", TEXT)),
    (
        "house-camel-case-properties",
        "a capital first letter in a request",
        put(*POST, *BODY, "properties", "Isin", TEXT),
    ),
    ("house-kebab-paths", "a capital letter", rename_path("/savedBonds")),
    ("house-kebab-paths", "an underscore", rename_path("/saved_bonds")),
    ("house-problem-json-errors", "plain JSON", put(*LIST, "responses", "400", page(closed()))),
    (
        "house-problem-json-errors",
        "plain JSON beside it",
        put(*POST, "responses", "400", "content", "application/json", {}),
    ),
    (
        "house-problem-json-errors",
        "an error of the engine without a form",
        put(*LIST, "responses", "500", {"description": "x"}),
    ),
    ("house-idempotency-key-on-writes", "none on POST", put(*POST, "parameters", [])),
    ("house-idempotency-key-on-writes", "none on PATCH", put(*PATCH, "parameters", [])),
    ("house-idempotency-key-on-writes", "only allowed, not required", put(*POST, "parameters", 0, "required", False)),
    ("house-cursor-pagination", "no limit", drop(*LIST, "parameters", 1)),
    ("house-cursor-pagination", "no cursor", drop(*LIST, "parameters", 0)),
    ("house-cursor-pagination", "no nextCursor in the answer", drop(*RESULT, "properties", "nextCursor")),
    ("house-cursor-pagination", "nextCursor may be missing", put(*RESULT, "required", ["items"])),
    ("house-no-float-money", "a number", put(*BOND, "faceValue", {"type": "number"})),
    ("house-no-float-money", "a number or nothing", put(*BOND, "totalAmount", {"type": ["number", "null"]})),
    ("house-closed-request-objects", "an open request", drop(*POST, *BODY, "additionalProperties")),
    (
        "house-closed-request-objects",
        "an open part inside",
        put(*POST, *BODY, "properties", "more", "additionalProperties", True),
    ),
    ("array-items", "a list without its kind", put(*BOND, "marks", {"type": "array"})),
    ("invalid-ref", "a link to nothing", put(*BOND, "agency", {"$ref": "#/components/schemas/Nobody"})),
    ("oas3-schema", "no title", drop("info", "title")),
    (
        "oas3-server-variables",
        "a variable that nobody explains",
        put("servers", 0, "variables", {"door": {"default": "1"}}),
    ),
    (
        "oas3-valid-schema-example",
        "a word as the example of a number",
        put(*BOND, "couponPercent", "examples", ["nine"]),
    ),
    ("openapi-tags-uniqueness", "one tag twice", put("tags", [{"name": "bonds"}, {"name": "bonds"}])),
    ("operation-operationId-unique", "one name for two calls", put(*PATCH, "operationId", "addBond")),
    ("path-params", "a part of the path that nobody explains", drop("paths", "/saved-bonds/{isin}", "parameters")),
    ("parser", "the same word twice", None),
]


def files():
    """file name -> text; the good contract first, then one file for each plant."""
    out = {"good.json": json.dumps(good(), indent=1)}
    for number, (_, _, plant) in enumerate(PLANTS):
        doc = good()
        if plant:
            plant(doc)
        text = json.dumps(doc, indent=1)
        out[f"plant-{number:02}.json"] = (
            text if plant else text.replace('"openapi"', '"openapi": "3.1.0",\n "openapi"', 1)
        )
    return out


def own_rules(text):
    rules = yaml.safe_load(text)["rules"]
    return {name for name, rule in rules.items() if rule not in (False, "off")}  # YAML reads off as false


def list_gaps(own, plants):
    """Every own rule and every standard rule that stops a change has its planted mistake, and no plant is for nothing."""
    planted = {rule for rule, _, _ in plants}
    out = [f"{rule} has no planted mistake" for rule in sorted((own | STANDARD) - planted)]
    return out + [f"{rule} is no rule of ours any more" for rule in sorted(planted - own - STANDARD)]


def missed(found):
    """found: file name -> the rules that stopped it."""
    out = [f"the good contract is stopped by {rule}" for rule in sorted(found.get("good.json", set()))]
    return out + [
        f"{rule} does not stop: {what}"
        for number, (rule, what, _) in enumerate(PLANTS)
        if rule not in found.get(f"plant-{number:02}.json", set())
    ]


def lint(program):
    """One run of the real program over all files."""
    with tempfile.TemporaryDirectory(prefix="rules-") as folder:
        for name, text in files().items():
            (Path(folder) / name).write_text(text, encoding="utf-8")
        call = [str(Path(program).resolve()), "lint", f"{folder}/*.json", "--ruleset", str(RULES), "--format", "json"]
        done = subprocess.run(call, cwd=ROOT, capture_output=True, text=True, timeout=300, check=False)
    start, end = done.stdout.find("["), done.stdout.rfind("]")
    if start < 0 or done.returncode not in (0, 1):
        raise SystemExit(f"{program} ended with {done.returncode}:\n{done.stdout[-1500:]}{done.stderr[-1500:]}")
    found = {}
    for one in json.loads(done.stdout[start : end + 1]):
        if one["severity"] == STOPS:
            found.setdefault(Path(one["source"]).name, set()).add(one["code"])
    return found


def main(argv):
    parser = argparse.ArgumentParser(description="Every rule of the contract check stops its planted mistake.")
    parser.add_argument("--spectral", help="the program to try")
    args = parser.parse_args(argv)
    gaps = list_gaps(own_rules(RULES.read_text(encoding="utf-8")), PLANTS)
    if args.spectral and not gaps:
        gaps = missed(lint(args.spectral))
    for one in gaps:
        print(f"ERROR {one}")
    print(
        f"contract rules: {len({rule for rule, *_ in PLANTS})} rules, {len(PLANTS)} planted mistakes, {len(gaps)} problem(s)"
    )
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
