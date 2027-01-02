"""Every built address asks for the key first, and no kind of error tells anything of the inside (kit audit, line 22)."""

import ast
import http.client
import json
import re
import sqlite3
import threading

import identity_help
import pytest
import yaml
from backend.src.app import build
from backend.src.shared import logging as log
from backend.src.shared.config import Serving, Settings
from backend.src.shared.errors import AppError, RateLimited, Refused, ValidationFailed
from backend.src.shared.http.identity import read_identity
from backend.src.shared.http.unread import refused_by_the_server
from backend.src.shared.web_server import create_server
from request_double import HTTPException, default_exceptions
from stored import CHANGELOG, ROOT, copy_ready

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


INSIDE = {"format_exc", "exc_info", "format_exception", "format_tb", "print_exc", "exception"}


def tells(node, names):
    """The expression holds one of the names, or asks Python for the text of the error."""
    return any(
        (isinstance(one, ast.Name) and one.id in names)
        or (isinstance(one, ast.Call) and getattr(one.func, "attr", getattr(one.func, "id", "")) in INSIDE)
        for one in ast.walk(node)
    )


def details_from_an_error(code):
    """Each error of ours whose sentence is made of another error, also on a way over other names."""
    ours = {kind.__name__ for kind in NAMED}
    tree = ast.parse(code)
    functions = [one for one in ast.walk(tree) if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for part in [*functions, tree]:
        inside = list(ast.walk(part))
        caught = {one.name for one in inside if isinstance(one, ast.ExceptHandler) and one.name}
        names, before = set(caught), None
        while names != before:
            before = set(names)
            for one in inside:
                if isinstance(one, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.NamedExpr)) and one.value:
                    if tells(one.value, names):
                        targets = one.targets if isinstance(one, ast.Assign) else [one.target]
                        names |= {sub.id for each in targets for sub in ast.walk(each) if isinstance(sub, ast.Name)}
        for one in inside:
            if isinstance(one, ast.Call) and getattr(one.func, "attr", getattr(one.func, "id", "")) in ours:
                if any(tells(given, names) for given in [*one.args, *(word.value for word in one.keywords)]):
                    yield one.lineno


@pytest.mark.parametrize(
    "lines",
    [
        ["raise Conflict(f'{e}') from e"],
        ["text = str(e)", "raise Conflict(text)"],
        ["text = str(e)", "more = 'so: ' + text", "raise Conflict(detail=more)"],
        ["raise errors.Conflict(str(e))"],
        ["raise Conflict(traceback.format_exc())"],
        ["fault = Conflict(repr(e.args))", "raise fault"],
    ],
)
def test_FEAT118_XC3_TC23_a_sentence_made_of_another_error_is_found(lines):
    body = "".join(f"        {line}\n" for line in lines)
    planted = f"def one():\n    try:\n        pass\n    except ValueError as e:\n{body}"
    assert list(details_from_an_error(planted))
    assert not list(
        details_from_an_error(
            planted.replace("(e", "(None").replace("{e}", "").replace("format_exc", "x").replace("e.args", "0")
        )
    )


def test_FEAT118_XC3_TC23_no_sentence_for_the_app_is_made_of_another_error():
    for file in sorted(SOURCE.rglob("*.py")):
        assert not list(details_from_an_error(file.read_text(encoding="utf-8"))), file


HEAD = b"GET /health HTTP/1.1\r\nHost: x\r\n"
BROKEN = {
    "length": (400, b"POST /bonds HTTP/1.1\r\nHost: x\r\nContent-Length: abc\r\n\r\n"),
    "chunk": (400, b"POST /bonds HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\nzz\r\n\r\n"),
    "coding": (400, b"POST /bonds HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: gzip\r\n\r\n"),
    "long head": (400, HEAD + b"X-A: " + b"a" * 263_000 + b"\r\n\r\n"),
    "too much": (413, b"POST /bonds HTTP/1.1\r\nHost: x\r\nContent-Length: 2000000000\r\n\r\n"),
    "no colon": (400, HEAD + b"nonsense\r\n\r\n"),
    "method": (400, b"get /health HTTP/1.1\r\nHost: x\r\n\r\n"),
}


@pytest.fixture
def door(app, tmp_path):
    trust = identity_help.give(tmp_path)
    server = create_server(app, refused_by_the_server, 0, Serving(threads=1), read_identity(tmp_path))
    threading.Thread(target=server.run, daemon=True).start()
    yield lambda: identity_help.line(trust, server.effective_port)
    server.close()


@pytest.mark.parametrize("name", BROKEN)
def test_FEAT118_XC3_TC24_a_request_that_the_app_never_sees_gets_the_same_form(door, tmp_path, name):
    status, sent = BROKEN[name]
    with door() as line:
        line.sendall(sent)
        answer = http.client.HTTPResponse(line)
        answer.begin()
        said = answer.read().decode()
    body = json.loads(said)
    codes = {one["code"]: one["status"] for one in json.loads((ROOT / "contracts/errors.json").read_text())["errors"]}
    assert status in codes[body["code"]]
    assert (answer.status, body["status"], answer.headers["Content-Type"]) == (
        status,
        status,
        "application/problem+json",
    )
    assert re.fullmatch("[0-9A-HJKMNP-TV-Z]{26}", body["correlationId"])
    assert set(body) == {"type", "code", "title", "status", "detail", "correlationId"}
    for word in ("generated by", "tornado", "Tornado", "1073741824", "262144", "max_", "Traceback"):
        assert word not in said
    assert body["correlationId"] in (tmp_path / "logs/engine.jsonl").read_text(encoding="utf-8")


def test_FEAT118_XC9_TC53_the_free_port_itself_refuses_every_call_without_the_right_key(door, tmp_path):
    """Any app on the phone can find an open port. On the real port only the key of this start leads inside."""
    key = (tmp_path / "run/nonce").read_text(encoding="ascii")

    def asked(headers):
        with door() as line:
            lines = "".join(f"{name}: {value}\r\n" for name, value in headers.items())
            line.sendall(f"GET /health HTTP/1.1\r\nHost: x\r\n{lines}Connection: close\r\n\r\n".encode())
            answer = http.client.HTTPResponse(line)
            answer.begin()
            return answer.status, json.loads(answer.read()).get("code")

    for headers in [*WRONG, {"X-DKBT-Nonce": key[:-1]}, {"X-DKBT-Nonce": key + "x"}]:
        assert asked(headers) == (401, "authRequired")
    assert asked({"X-DKBT-Nonce": key}) == (200, None)
