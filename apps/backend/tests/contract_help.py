"""Checks an answer or a request against the files of the contract folder, with every reference between them."""

import json
from functools import cache
from pathlib import Path

import jsonschema
import yaml
from sources import ROOT

CONTRACTS = ROOT / "contracts"


@cache
def page(file):
    text = file.read_text(encoding="utf-8")
    return json.loads(text) if file.suffix == ".json" else yaml.safe_load(text)


def follow(file, reference):
    """The file and the part of it that a reference names."""
    name, _, place = reference.partition("#")
    target = (file.parent / name).resolve() if name else file
    found = page(target)
    for step in place.strip("/").split("/") if place.strip("/") else ():
        found = found[step.replace("~1", "/").replace("~0", "~")]
    return target, found


def whole(file, node):
    """The schema with the text of every reference in its place."""
    if isinstance(node, list):
        return [whole(file, one) for one in node]
    if not isinstance(node, dict):
        return node
    rest = {name: whole(file, one) for name, one in node.items() if name not in ("$ref", "example", "$id")}
    if "$ref" not in node:
        return rest
    target, found = follow(file, node["$ref"])
    return {"allOf": [whole(target, found)], **rest} if rest else whole(target, found)


@cache
def checker(file, place=""):
    return jsonschema.Draft202012Validator(whole(*follow(file, f"#{place}")))


@cache
def answer_place(operation, status):
    file = CONTRACTS / "openapi.yaml"
    for path, item in page(file)["paths"].items():
        for verb, op in item.items():
            if isinstance(op, dict) and op.get("operationId") == operation:
                answer = op["responses"][str(status)]
                place = (
                    answer.get("$ref", "#").lstrip("#") or f"/paths/{path.replace('/', '~1')}/{verb}/responses/{status}"
                )
                kinds = follow(file, f"#{place}")[1].get("content", {})
                return f"{place}/content/{next(iter(kinds)).replace('/', '~1')}/schema" if kinds else None
    raise LookupError(operation)


def assert_answer(operation, response):
    """The answer has a status of the contract, and its body the shape of that status."""
    place = answer_place(operation, response.status_code)
    if place is None:
        assert response.data == b""
    else:
        checker(CONTRACTS / "openapi.yaml", place).validate(response.json)


def assert_schema(name, body):
    checker(Path(CONTRACTS / "schemas" / name)).validate(body)
