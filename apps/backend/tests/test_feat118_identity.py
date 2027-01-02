"""App and engine talk by HTTPS only, with the certificate of this start (FEAT-118 XC-6)."""

import json
import socket
import ssl
import threading

import identity_help
import pytest
from backend.src.app import main
from backend.src.shared import logging as log
from backend.src.shared.config import Serving
from backend.src.shared.http.identity import read_identity
from backend.src.shared.web import Flask
from backend.src.shared.web_server import create_server
from stored import CHANGELOG

ASK = b"GET /a HTTP/1.1\r\nHost: x\r\nX-DKBT-Nonce: k\r\nConnection: close\r\n\r\n"


@pytest.fixture
def engine(tmp_path):
    """The port, the trust of the app, and the ways that were really asked."""
    trust, asked = identity_help.give(tmp_path), []
    app = Flask("test", static_folder=None)
    app.add_url_rule("/a", view_func=lambda: asked.append("/a") or "ok")
    server = create_server(app, lambda *_: (400, [], b"no"), 0, Serving(), read_identity(tmp_path))
    running = threading.Thread(target=server.run, daemon=True)
    running.start()
    yield server.effective_port, trust, asked
    server.close()
    running.join(10)


def answer(line):
    line.sendall(ASK)
    got = b""
    while more := line.recv(65536):
        got += more
    return got


def test_FEAT118_XC6_TC25_the_app_gets_its_answer(engine):
    port, trust, asked = engine
    with identity_help.line(trust, port) as line:
        assert line.version() == "TLSv1.3"
        assert answer(line).startswith(b"HTTP/1.1 200 ")
    assert asked == ["/a"]


def test_FEAT118_XC6_TC26_a_question_without_a_lock_reaches_nobody(engine):
    port, _, asked = engine
    with socket.create_connection(("127.0.0.1", port), timeout=20) as line:
        try:
            got = answer(line)
        except OSError:
            got = b""
    assert b"HTTP/" not in got and asked == []


def test_FEAT118_XC6_TC26_an_older_lock_is_refused(engine):
    port, trust, asked = engine
    trust.maximum_version = ssl.TLSVersion.TLSv1_2
    with pytest.raises(OSError):
        identity_help.line(trust, port)
    assert asked == []


def test_FEAT118_XC6_TC26_the_app_refuses_a_foreign_engine(engine, tmp_path):
    port, _, asked = engine
    with pytest.raises(ssl.SSLCertVerificationError):
        identity_help.line(identity_help.give(tmp_path), port)
    assert asked == []


def test_FEAT118_XC6_TC27_the_file_is_read_once_and_deleted(tmp_path):
    identity_help.give(tmp_path)
    read_identity(tmp_path)
    assert not (tmp_path / "run/identity").exists()
    with pytest.raises(OSError):
        read_identity(tmp_path)
    (tmp_path / "run/identity").write_text("no certificate")
    with pytest.raises(OSError):
        read_identity(tmp_path)
    assert not (tmp_path / "run/identity").exists()


@pytest.mark.parametrize(
    ("name", "text"), [("no_identity", ""), ("identity", "no certificate")], ids=["the app has none", "no certificate"]
)
def test_FEAT118_XC6_TC27_without_a_certificate_no_port_opens(tmp_path, monkeypatch, name, text):
    running = identity_help.app_starts(tmp_path)
    (tmp_path / "run" / name).write_text(text)
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DKBT_PORT", str(port))
    try:
        assert main(CHANGELOG) == 4
    finally:
        log.stop()
    last = json.loads((tmp_path / "logs/engine.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert (last["event"], last["key"]) == ("startup_failed", "run/identity")
    assert "certificate" not in json.dumps(last).replace("run/identity", "")
    with socket.socket() as one:
        assert one.connect_ex(("127.0.0.1", port)) != 0
    assert not running.exists()
