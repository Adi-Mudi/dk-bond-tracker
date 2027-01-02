"""The engine starts in the designed order and getHealth tells the truth."""

import json
import logging
import os
import re
import socket
import sqlite3
import stat
import sys
import time
from pathlib import Path

import identity_help
import jsonschema
import pytest
import yaml
from request_double import BadRequest, NotAcceptable, UnsupportedMediaType, request

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

import migrate
from backend.src.app import build, main
from backend.src.shared import logging as log
from backend.src.shared import web_server
from backend.src.shared.config import ConfigError, Settings
from backend.src.shared.errors import (
    AppError,
    AuthRequired,
    Conflict,
    NotFound,
    RateLimited,
    UpstreamFailed,
    ValidationFailed,
)
from backend.src.shared.http.errors import BAD_REQUEST, EDGE, INTERNAL

CHANGELOG = ROOT / "db/on-device"


@pytest.fixture
def engine(tmp_path):
    log.start(tmp_path, "INFO")
    app = build(Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}), CHANGELOG)
    nonce = (tmp_path / "run/nonce").read_text()
    yield app.test_client(), {"X-DKBT-Nonce": nonce}, tmp_path
    log.stop()


def log_text(folder):
    return (folder / "logs/engine.jsonl").read_text(encoding="utf-8")


def test_health_answers_as_the_contract_says(engine):
    client, headers, _ = engine
    r = client.get("/health", headers=headers)
    contract = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))
    released = re.sub(r"-dev\.\d+", "", contract["info"]["version"])
    assert "-dev" not in r.json["version"], "a release changes the contract, never this line of the engine"
    assert (r.status_code, r.json) == (200, {"status": "ok", "version": released})
    assert r.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("sent", [{}, {"X-DKBT-Nonce": "wrong"}, {"X-DKBT-Nonce": ""}])
@pytest.mark.parametrize("path", ["/health", "/unknown"])
def test_no_answer_without_the_nonce(engine, sent, path):
    r = engine[0].get(path, headers=sent)
    assert r.status_code == 401 and r.json["code"] == "authRequired"
    assert r.headers["WWW-Authenticate"] == "DKBT-Nonce" and r.mimetype == "application/problem+json"


def test_unknown_address_is_a_problem(engine):
    client, headers, _ = engine
    assert client.get("/unknown", headers=headers).json["code"] == "notFound"


def check_problem(response, path):
    """The answer has the contract's error form, and its status belongs to its code."""
    conventions = json.loads((ROOT / "contracts/shared-conventions.json").read_text(encoding="utf-8"))
    jsonschema.validate(response.json, {"$ref": "#/$defs/Problem", "$defs": conventions["$defs"]})
    assert response.mimetype == "application/problem+json"
    assert response.json["status"] == response.status_code and response.json.get("instance") in (None, path)


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (
            ValidationFailed("month must match YYYY-MM.", errors=[("/month", "must match YYYY-MM")]),
            400,
            "validationError",
        ),
        (AuthRequired(), 401, "authRequired"),
        (NotFound(), 404, "notFound"),
        (Conflict(), 409, "conflict"),
        (RateLimited(30), 429, "rateLimited"),
        (UpstreamFailed(), 502, "fetchFailed"),
        (BadRequest(), 400, "validationError"),
        (NotAcceptable(), 406, "validationError"),
        (UnsupportedMediaType(), 415, "validationError"),
        (ValueError("INE0007070001"), 500, "internalError"),
    ],
)
def test_every_error_has_the_contract_form(engine, error, status, code):
    client, headers, folder = engine

    def fail():
        raise error

    client.application.add_url_rule("/fail", "fail", fail)
    r = client.get("/fail?isin=INE0007070001", headers=headers)
    assert (r.status_code, r.json["code"]) == (status, code)
    check_problem(r, "/fail")
    assert "INE0007070001" not in r.text + log_text(folder)
    assert r.headers.get("Retry-After") == ("30" if status == 429 else None)
    assert ("RateLimit" in r.headers, "RateLimit-Policy" in r.headers) == (status == 429, status == 429)
    if status == 429:
        assert r.headers["RateLimit"] == '"websites";r=0;t=30'
        assert r.headers["RateLimit-Policy"].startswith('"websites";q=')
    assert ("errors" in r.json) == bool(getattr(error, "errors", None))
    lines = {row["event"]: row for row in map(json.loads, log_text(folder).splitlines())}
    assert lines["request_summary"]["code"] == code
    assert ("validation_rejected" in lines) == ("errors" in r.json)
    assert ("internal_error" in lines) == (status == 500)
    assert status != 500 or len(lines["internal_error"]["fingerprint"]) == 12


def test_wrong_method_and_too_large_body_have_the_contract_form(engine):
    client, headers, _ = engine
    client.application.add_url_rule("/body", "body", lambda: request.get_data(), methods=["POST"])
    r = client.post("/health", headers=headers)
    assert r.status_code == 405 and r.json["code"] == "validationError" and "GET" in r.headers["Allow"]
    check_problem(r, "/health")
    r = client.post("/body", headers=headers, data=b"x" * (64 * 1024 + 1))
    assert r.status_code == 413 and r.json["code"] == "validationError"
    check_problem(r, "/body")


@pytest.mark.parametrize(
    ("method", "sent", "status"),
    [("HEAD", {}, 405), ("OPTIONS", {}, 405), ("GET", {"Accept": "text/xml"}, 406), ("GET", {"Accept": "*/*"}, 200)],
)
def test_the_edge_keeps_to_the_contract(engine, method, sent, status):
    client, headers, _ = engine
    r = client.open("/health", method=method, headers=headers | sent)
    assert (r.status_code, r.headers["X-Frame-Options"]) == (status, "DENY")
    assert r.headers.get("Allow") == ("GET" if status == 405 else None)


@pytest.mark.parametrize("damage", ["gone", "other_version", "locked"])
def test_health_fails_safely_when_the_database_is_not_ready(engine, damage):
    client, headers, folder = engine
    file, other = folder / "bonds.db", None
    if damage == "gone":
        file.unlink()
    else:
        other = sqlite3.connect(file, isolation_level=None)
        other.execute("PRAGMA user_version = 99" if damage == "other_version" else "BEGIN IMMEDIATE")
    r = client.get("/health", headers=headers)
    if other:
        other.close()
    assert r.status_code == 500 and r.json["code"] == "internalError"
    assert "bonds.db" not in r.text and str(folder) not in r.text
    assert '"HealthCheckFailed"' in log_text(folder)
    assert damage != "gone" or not file.exists()


def test_nonce_file_is_private_and_new_at_each_start(engine):
    _, headers, folder = engine
    file = folder / "run/nonce"
    assert stat.S_IMODE(file.stat().st_mode) == 0o600
    build(Settings.from_env({"DKBT_DATA_DIR": str(folder)}), CHANGELOG)
    assert file.read_text() != headers["X-DKBT-Nonce"]
    assert headers["X-DKBT-Nonce"] not in log_text(folder)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("DKBT_DATA_DIR", "/none"),
        ("DKBT_DATA_DIR", ""),
        ("DKBT_PORT", "80"),
        ("DKBT_PORT", "x"),
        ("DKBT_BUILD", "test"),
        ("DKBT_SECRETS_PORT", "x"),
        ("ENGINE_LOG_LEVEL", "LOUD"),
    ],
)
def test_wrong_setting_stops_the_start_and_names_only_the_key(tmp_path, monkeypatch, capsys, key, value):
    env = {"DKBT_DATA_DIR": str(tmp_path), "DKBT_BUILD": "debug", key: value}
    with pytest.raises(ConfigError) as e:
        Settings.from_env(env)
    assert e.value.key == key
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    assert main(CHANGELOG) == 2
    assert json.loads(capsys.readouterr().err)["key"] == key


def test_release_ignores_the_log_level(tmp_path):
    s = Settings.from_env({"DKBT_DATA_DIR": str(tmp_path), "ENGINE_LOG_LEVEL": "DEBUG"})
    assert (s.log_level, s.DEBUG_TOOLS) == ("INFO", False)


def test_a_foreign_file_is_refused_and_left_alone(tmp_path, monkeypatch):
    (tmp_path / "bonds.db").write_bytes(b"not a database" * 100)
    running = identity_help.app_starts(tmp_path)
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    assert main(CHANGELOG) == 3
    assert (tmp_path / "bonds.db").read_bytes() == b"not a database" * 100
    assert not running.exists()
    assert not (tmp_path / "run/nonce").exists() and "db_open_failed" in log_text(tmp_path)
    log.stop()


def test_log_forgets_files_older_than_seven_days(tmp_path):
    folder = tmp_path / "logs"
    folder.mkdir()
    for name, days in (("engine.jsonl.2", 8), ("engine.jsonl.1", 6)):
        (folder / name).write_text("{}\n")
        os.utime(folder / name, (time.time() - days * 86400,) * 2)
    log.start(tmp_path, "INFO")
    log.event("engine_started")
    log.stop()
    assert sorted(f.name for f in folder.iterdir()) == ["engine.jsonl", "engine.jsonl.1"]
    assert json.loads((folder / "engine.jsonl").read_text())["logSchema"] == 1


def test_log_hides_private_values(tmp_path):
    log.start(tmp_path, "INFO")
    never = {k: "secret-1" for k in log.NEVER}
    log.event("validation_rejected", operationId="INE002A01018 a.b@mail.com ya29.abc 1//0abc", fields=[never], **never)
    log.event("engine_started", surprise="secret-2", Authorization="secret-3")
    log.event("no_such_event", stack="secret-4")
    try:
        raise ValueError("amount 1,25,000.50 for INE002A01018")
    except ValueError as e:
        log.event("internal_error", **log.error_fields(e))
    log.stop()
    text = log_text(tmp_path)
    assert (
        "secret" not in text
        and "INE002A01018" not in text
        and "@mail" not in text
        and "ya29" not in text
        and "1//0" not in text
    )
    assert "25,000" not in text and "amount # for ***" in text and "surprise" not in text
    assert {"password", "authorization"} <= log.NEVER
    assert "ValueError" in text and logging.getLogger("engine").handlers == []


def test_schema_version_is_the_newest_folder():
    assert migrate.versions(str(CHANGELOG))[-1] >= 1


def test_entry_point_runs_as_the_phone_runs_it(tmp_path, monkeypatch):
    """The phone executes main.py without __file__, with migrate.py and on-device/ in the same folder."""
    import shutil

    from backend.src import app as start

    shutil.copy(migrate.__file__, tmp_path / "migrate.py")
    monkeypatch.setattr(migrate, "__file__", str(tmp_path / "migrate.py"))
    used = []
    monkeypatch.setattr(start, "main", lambda folder: used.append(folder) or 0)
    exec(  # noqa: S102 - our own start file, run the way Android runs it
        compile((ROOT / "apps/backend/src/main.py").read_text(encoding="utf-8"), "main.py", "exec"),
        {"__name__": "__main__"},
    )
    assert used == [tmp_path / "on-device"]


def test_the_app_hears_of_the_end_also_after_an_unexpected_error(tmp_path, monkeypatch):
    from backend.src import app as start

    def broken(_):
        raise RuntimeError("unexpected")

    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(start, "run", broken)
    running = identity_help.app_starts(tmp_path)
    with pytest.raises(RuntimeError):
        start.main(CHANGELOG)
    assert not running.exists()


def test_error_codes_are_those_of_the_contract_catalog():
    rows = json.loads((ROOT / "contracts/shared-conventions.json").read_text(encoding="utf-8"))["$defs"]["ErrorCode"][
        "x-catalog"
    ]
    catalog = {r["code"]: r for r in rows}
    ours = [
        (c.code, c.status, c.title) for c in AppError.__subclasses__() if c.__module__ == "backend.src.shared.errors"
    ]
    assert len(ours) == 8
    examples = {}
    for answer in yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))["components"][
        "responses"
    ].values():
        for media in answer.get("content", {}).values():
            for e in [media.get("example"), *(x.get("value") for x in media.get("examples", {}).values())]:
                if isinstance(e, dict) and "code" in e:
                    examples.setdefault(e.get("status"), set()).add(e["title"])
    for code, status, title in [*ours, INTERNAL[:3], BAD_REQUEST[:3], *(e[:3] for e in EDGE.values())]:
        assert status in catalog[code]["status"], code
        # 405, 406, 413 and 415 share a code; their own titles stand in the examples of the contract
        assert title == catalog[code]["title"] or title in examples[status], (status, title)


def test_log_events_are_those_of_the_design():
    detail = json.loads((ROOT / "design/backend/errors-logs/errors-detail.json").read_text(encoding="utf-8"))
    for name, (level, fields) in log.EVENTS.items():
        want_level, text = detail["event_catalog"][name]
        words = {w.split(" (")[0].strip() for w in re.sub(r"\([^)]*\)", "", text).split(",")}
        assert (level, fields) == (want_level, words), name
    used = {
        m
        for f in (ROOT / "apps/backend/src").rglob("*.py")
        for m in re.findall(r'log\.event\(\s*"(\w+)"', f.read_text(encoding="utf-8"))
    }
    assert used == set(log.EVENTS)


def events_of_the_app():
    """Level and name of every line that the app writes into its own shell.jsonl."""
    said = {}
    for file in (ROOT / "apps/frontend/lib").rglob("*.dart"):
        text = file.read_text(encoding="utf-8")
        said |= {name: level for level, name in re.findall(r"\bevent\(\s*'([A-Z]+)',\s*'(\w+)'", text)}
        if file.name == "shell_log.dart":
            said |= dict.fromkeys(re.findall(r"\berror\(\s*'(\w+)'", text), "ERROR")
    return said


@pytest.mark.parametrize(("file", "rows"), [("semconv.json", "events"), ("telemetry-plan.json", "rows")])
def test_every_event_of_the_code_stands_in_both_files_of_observability(file, rows):
    told = {one["name"]: one for one in json.loads((ROOT / "observability" / file).read_text(encoding="utf-8"))[rows]}
    app = events_of_the_app()
    assert {"shell_started", "screen_view", "flutter_error", "platform_error"} <= set(app), "the search finds them"
    levels = {name: level for name, (level, _) in log.EVENTS.items()} | app
    assert {name: told[name]["level"] if name in told else "missing" for name in levels} == levels
    if rows == "rows":
        for name, (_, fields) in log.EVENTS.items():
            words = re.sub(r"\([^)]*\)", "", told[name]["attributes"]).split(",")
            assert {one.strip() for one in words} == fields, name


def test_an_error_never_shows_the_address_the_owner_asked_for(engine):
    client, headers, _ = engine
    client.application.add_url_rule("/facts/<isin>", "facts", lambda isin: 1 / 0)
    for sent, status in ((headers, 500), ({}, 401)):
        r = client.get("/facts/INE002A01018", headers=sent)
        assert (r.status_code, r.json["instance"]) == (status, "/facts/%7Bisin%7D")
        assert "INE002A01018" not in r.text
    assert "INE002A01018" not in client.get("/other/INE002A01018", headers=headers).text


def test_every_connection_has_the_settings_of_the_design(tmp_path):
    from backend.src.shared.db import Database

    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    conn = database.connect()
    got = [
        conn.execute(f"PRAGMA {p}").fetchone()[0]
        for p in ("foreign_keys", "secure_delete", "trusted_schema", "journal_mode", "synchronous", "busy_timeout")
    ]
    conn.close()
    assert got == [1, 1, 0, "wal", 1, 5000]


def test_a_taken_port_stops_the_start_and_names_the_reason(tmp_path, monkeypatch):
    # an engine that takes another port instead would serve for ever: here it ends at once, and the test is red
    monkeypatch.setattr(web_server.Server, "run", web_server.Server.give_up)
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
        monkeypatch.setenv("DKBT_PORT", str(other.getsockname()[1]))
        identity_help.give(tmp_path)
        running = identity_help.app_starts(tmp_path)
        assert main(CHANGELOG) == 4
    last = json.loads(log_text(tmp_path).splitlines()[-1])
    assert (last["event"], last["level"], last["key"]) == ("startup_failed", "CRITICAL", "DKBT_PORT")
    assert not running.exists()
    log.stop()
