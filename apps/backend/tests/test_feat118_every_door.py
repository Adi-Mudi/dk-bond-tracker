"""Every built address asks for the key first, and no kind of error tells anything of the inside (kit audit, line 22)."""

import ast
import json
import re
import sqlite3
from pathlib import Path

import pytest
import yaml
from backend.src.app import build
from backend.src.shared import logging as log
from backend.src.shared.config import Settings
from backend.src.shared.errors import AppError, RateLimited, Refused, ValidationFailed
from stored import CHANGELOG, ROOT, copy_ready
from werkzeug.exceptions import HTTPException, default_exceptions

SOURCE = ROOT / "apps/backend/src"
WRONG = [{}, {"X-DKBT-Nonce": ""}, {"X-DKBT-Nonce": "x" * 43}]
METHODS = ("get", "post", "patch", "put", "delete")


@pytest.fixture
def app(tmp_path):
    copy_ready(tmp_path / "bonds.db")
    log.start(tmp_path, "INFO")
    made = build(Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}), CHANGELOG)
    yield made
    log.stop()


def written_operations():
    contract = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))
    for path, item in contract["paths"].items():
        if "$ref" in item:
            item = yaml.safe_load((ROOT / "contracts" / item["$ref"].split("#")[0]).read_text(encoding="utf-8"))
        for method in METHODS:
            if method in item:
                yield item[method]["operationId"], method.upper(), path


def built(app):
    """Each address the engine answers, with a value for every part of it that changes."""
    for rule in app.url_map.iter_rules():
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            yield rule.endpoint, method, re.sub("<[^>]+>", "INE002Z08143", rule.rule), rule.rule


def test_FEAT118_XC3_TC19_every_built_address_refuses_a_missing_or_wrong_key_before_it_does_anything(app, tmp_path):
    reached = []
    for name in list(app.view_functions):
        app.view_functions[name] = lambda name=name, **_: reached.append(name)
    before = (tmp_path / "bonds.db").read_bytes()
    client, asked = app.test_client(), 0
    for _, method, address, _ in built(app):
        for headers in WRONG:
            answer = client.open(address, method=method, headers=headers, json={} if method != "GET" else None)
            assert (answer.status_code, answer.json["code"]) == (401, "authRequired"), f"{method} {address}"
            asked += 1
    assert not reached and (tmp_path / "bonds.db").read_bytes() == before
    assert asked >= 3 * 15
    key = {"X-DKBT-Nonce": (tmp_path / "run/nonce").read_text()}
    client.get("/health", headers=key)
    assert reached == ["getHealth"]  # with the right key the same way leads inside


def test_FEAT118_XC3_TC20_every_built_address_stands_in_the_contract(app):
    def shape(path):
        return re.sub("<[^>]+>|{[^}]+}", "{}", path)

    written = {(name, method, shape(path)) for name, method, path in written_operations()}
    assert {(name, method, shape(rule)) for name, method, _, rule in built(app)} <= written


def kinds(base=AppError):
    found = [base]
    for one in base.__subclasses__():
        if one.__module__.startswith("backend.src"):
            found += kinds(one)
    return found


def an_error(kind):
    if kind is RateLimited:
        return kind(30)
    if kind is Refused:
        return kind({"reason": "company"}, "The company is on the Watchlist.")
    if kind is ValidationFailed:
        return kind(errors=[("/isin", "must be 12 characters")])
    return kind()


NAMED = [kind for kind in dict.fromkeys(kinds()) if kind is not AppError]
OF_THE_LIBRARY = [kind for code, kind in sorted(default_exceptions.items()) if 400 <= code < 600]


def test_FEAT118_XC3_TC21_the_test_below_knows_every_kind_of_error():
    written = {
        node.name
        for node in ast.parse((SOURCE / "shared/errors/__init__.py").read_text(encoding="utf-8")).body
        if isinstance(node, ast.ClassDef)
    }
    assert written - {"AppError"} <= {kind.__name__ for kind in NAMED}
    assert len(NAMED) >= 10


@pytest.mark.parametrize("kind", [*NAMED, *OF_THE_LIBRARY, sqlite3.OperationalError, KeyError, OSError, MemoryError])
def test_FEAT118_XC3_TC22_no_kind_of_error_tells_anything_of_the_inside(app, tmp_path, kind):
    key = (tmp_path / "run/nonce").read_text()
    sql = "SELECT secret_column FROM bond_position WHERE isin = 'INE0007070001'"
    inner = f"{sql} failed in {tmp_path}/bonds.db with key {key}"

    def fail():
        try:
            raise sqlite3.OperationalError(inner)
        except sqlite3.OperationalError as cause:
            if issubclass(kind, AppError):
                raise an_error(kind) from cause
            if issubclass(kind, HTTPException):
                raise kind(description=inner) from cause
            raise kind(inner) from cause

    app.add_url_rule("/fail", "fail", fail)
    answer = app.test_client().get("/fail", headers={"X-DKBT-Nonce": key})
    said = answer.get_data(as_text=True)
    assert answer.status_code >= 400 and answer.mimetype == "application/problem+json"
    assert re.fullmatch("[0-9A-HJKMNP-TV-Z]{26}", answer.json["correlationId"])
    for word in (key, "SELECT", "secret_column", "bond_position", "INE0007070001", "bonds.db", str(tmp_path)):
        assert word not in said, word
    for word in ("Traceback", "File ", ".py", "sqlite", "Error("):
        assert word not in said, word
    lines = [json.loads(line) for line in (tmp_path / "logs/engine.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(line.get("requestId") == answer.json["correlationId"] for line in lines)
    assert "INE0007070001" not in json.dumps(lines)


def caught_names_in_details(code):
    """Each error of ours whose sentence is made of another error: that sentence could tell of the inside."""
    ours = {kind.__name__ for kind in NAMED}
    for handler in (node for node in ast.walk(ast.parse(code)) if isinstance(node, ast.ExceptHandler) and node.name):
        for raised in (node.exc for node in ast.walk(handler) if isinstance(node, ast.Raise)):
            if isinstance(raised, ast.Call) and isinstance(raised.func, ast.Name) and raised.func.id in ours:
                parts = [part for one in [*raised.args, *raised.keywords] for part in ast.walk(one)]
                if any(isinstance(part, ast.Name) and part.id == handler.name for part in parts):
                    yield raised.lineno


def test_FEAT118_XC3_TC23_no_sentence_for_the_app_is_made_of_another_error():
    planted = "try:\n    pass\nexcept ValueError as e:\n    raise Conflict(f'{e}') from e\n"
    assert list(caught_names_in_details(planted)) == [4]
    for file in sorted(Path(SOURCE).rglob("*.py")):
        assert not list(caught_names_in_details(file.read_text(encoding="utf-8"))), file
