"""The door to the web server: what the app gets of a request, and how the server lives (FEAT-118 XC-3, TC-24)."""

import json
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import identity_help
import pytest
from backend.src.shared import web_server
from backend.src.shared.config import Serving
from backend.src.shared.http.identity import read_identity
from backend.src.shared.web import Flask, Response, jsonify, request
from backend.src.shared.web_server import create_server

APPS = Path(__file__).resolve().parents[2]


def the_app():
    app = Flask("test", static_folder=None)

    @app.route("/<path:path>", methods=["GET", "POST", "DELETE"])
    def told(path):
        if path == "nothing":
            return Response(status=204)
        if path == "stop":
            raise SystemExit
        if path == "together":
            met.wait(10)
        return jsonify(
            path=path,
            query=request.args.to_dict(flat=False),
            body=request.get_data(as_text=True),
            length=request.content_length,
            key=request.headers.get("X-DKBT-Nonce"),
        )

    met = threading.Barrier(4)
    return app


def refusal(app, status):
    return status, [("Content-Type", "application/problem+json")], json.dumps({"refused": status}).encode()


@pytest.fixture
def server(tmp_path):
    trust = identity_help.give(tmp_path)
    one = create_server(the_app(), refusal, 0, Serving(most_body=100_000), read_identity(tmp_path))
    one.line = lambda: identity_help.line(trust, one.effective_port)
    running = threading.Thread(target=one.run, daemon=True)
    running.start()
    yield one
    one.close()
    running.join(10)
    assert not running.is_alive()


def ask(server, head, body=b""):
    """The whole answer; the server closes the line after it."""
    with server.line() as line:
        line.sendall(head.replace("\n", "\r\n").encode("latin-1") + b"Connection: close\r\n\r\n" + body)
        got = b""
        while more := line.recv(65536):
            got += more
    head, _, said = got.partition(b"\r\n\r\n")
    return int(head.split()[1]), head.decode(), said


def test_FEAT118_XC3_TC24_the_app_gets_the_address_as_it_was_sent(server):
    status, _, said = ask(server, "GET /a%2Fb%C3%A9?q=%E2%82%B9&q=2&empty= HTTP/1.1\nHost: x\n")
    assert (status, json.loads(said)["path"]) == (200, "a/bé")
    assert json.loads(said)["query"] == {"q": ["₹", "2"], "empty": [""]}
    assert json.loads(said)["length"] is None
    assert json.loads(ask(server, "GET http://x/full?a=1 HTTP/1.1\nHost: x\n")[2])["path"] == "full"


@pytest.mark.parametrize(
    ("head", "body"),
    [("Content-Length: 5\n", b"hello"), ("Transfer-Encoding: chunked\n", b"2\r\nhe\r\n3\r\nllo\r\n0\r\n\r\n")],
)
def test_FEAT118_XC3_TC24_the_app_gets_the_whole_body(server, head, body):
    said = json.loads(ask(server, f"POST /a HTTP/1.1\nHost: x\n{head}", body)[2])
    assert (said["body"], said["length"]) == ("hello", 5)


def test_FEAT118_XC3_TC24_a_name_that_only_looks_like_the_key_is_no_key(server):
    assert json.loads(ask(server, "GET /a HTTP/1.1\nHost: x\nX_DKBT_Nonce: k\n")[2])["key"] is None
    assert json.loads(ask(server, "GET /a HTTP/1.1\nHost: x\nX-DKBT-Nonce: k\n")[2])["key"] == "k"


def test_FEAT118_XC3_TC24_an_answer_without_a_body(server):
    status, head, said = ask(server, "GET /nothing HTTP/1.1\nHost: x\n")
    assert (status, said) == (204, b"") and "Content-Length" not in head
    status, head, said = ask(server, "HEAD /a HTTP/1.1\nHost: x\n")
    assert (status, said) == (200, b"") and "Content-Length: 0" not in head


def test_FEAT118_XC3_TC24_the_server_does_not_tell_its_name(server):
    assert "Server:" not in ask(server, "GET /a HTTP/1.1\nHost: x\n")[1]


@pytest.mark.parametrize("told", [True, False])
def test_FEAT118_XC3_TC24_a_body_that_is_too_long_is_never_read_as_a_new_request(server, told):
    evil = b"GET /evil HTTP/1.1\r\nHost: x\r\n\r\n"
    if told:
        head, body = "Content-Length: 200000\n", evil * 100
    else:
        head, body = "Transfer-Encoding: chunked\n", b"30D40\r\n" + (evil * 7000)[:200_000] + b"\r\n0\r\n\r\n"
    with server.line() as line:
        line.sendall(f"POST /a HTTP/1.1\r\nHost: x\r\n{head.strip()}\r\n\r\n".encode() + body)
        got = b""
        try:
            while more := line.recv(65536):
                got += more
        except OSError:
            pass  # the server closed while the rest was still on its way
    assert got.startswith(b"HTTP/1.1 413 ") and got.count(b"HTTP/1.1 ") == 1 and b"evil" not in got


def test_FEAT118_XC3_TC24_one_request_never_ends_the_server(server):
    assert ask(server, "GET /stop HTTP/1.1\nHost: x\n")[::2] == (500, b'{"refused": 500}')
    assert ask(server, "GET /a HTTP/1.1\nHost: x\n")[0] == 200


def test_FEAT118_XC3_TC24_four_requests_are_answered_at_the_same_time(server):
    found = []
    calls = [
        threading.Thread(target=lambda: found.append(ask(server, "GET /together HTTP/1.1\nHost: x\n")[0]))
        for _ in range(4)
    ]
    for one in calls:
        one.start()
    for one in calls:
        one.join(20)
    assert found == [200] * 4


def test_FEAT118_XC3_TC24_a_port_in_use_is_told_at_the_start(server):
    with pytest.raises(OSError):
        create_server(the_app(), refusal, server.effective_port, Serving(), server.lock)


def test_FEAT118_XC3_TC24_the_weak_parts_of_the_server_are_never_loaded():
    """The sign-in, the web caller and the page handlers of Tornado have known weaknesses in the version for Android
    (docs/security/supply-chain.json, advisories_read)."""
    names = subprocess.run(
        [sys.executable, "-B", "-c", "import sys, backend.src.shared.web_server; print(*sys.modules)"],
        cwd=APPS, capture_output=True, text=True, check=True,
    ).stdout.split()  # fmt: skip
    assert "tornado.httpserver" in names
    assert not {
        "tornado.auth",
        "tornado.simple_httpclient",
        "tornado.httpclient",
        "tornado.web",
        "tornado.template",
    } & set(names)
    assert not [f for f in (APPS / "backend/src").rglob("*.py") if "linkify" in f.read_text(encoding="utf-8")]


def test_FEAT118_XC3_TC24_a_body_that_is_too_long_is_not_kept(server):
    said = []
    line = SimpleNamespace(write_headers=lambda start, *_: said.append(start.code), finish=lambda: None)
    one = web_server.Asked(server, line)
    one.headers_received(
        web_server.RequestStartLine("POST", "/a", "HTTP/1.1"), web_server.HTTPHeaders({"Transfer-Encoding": "chunked"})
    )
    for _ in range(50):
        one.data_received(b"x" * 60_000)
    assert said == [413]
    assert len(one.body) == 120_000
