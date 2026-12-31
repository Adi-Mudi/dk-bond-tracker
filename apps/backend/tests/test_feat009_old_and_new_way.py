"""Once, while both libraries are here: every saved answer and every address goes through HTTPX and through Requests.

This file and HTTPX leave together in the next commit; the run on GitHub of this commit is the proof.
"""

import gzip
import socket
import ssl
import threading
from pathlib import Path

import httpx
import pytest
from backend.src.features.sync.gateways import FOLDER
from backend.src.features.sync.gateways.nse import day_files
from backend.src.shared import web_client
from sources import SAMPLES, engine

ROOT = Path(__file__).resolve().parents[3]
SAVED = sorted(
    file for place in (SAMPLES, ROOT / "design/integration/fixtures") for file in place.rglob("*") if file.is_file()
)
KINDS = {
    ".json": "application/json",
    ".xml": "application/xml",
    ".html": "text/html; charset=utf-8",
    ".csv": "text/csv",
}
NAMES = sorted(one.parent.name for one in FOLDER.glob("*/source.json"))
VALUES = ["INE002Z08143", "A & B Ltd. (India)", "a/b c+d=e%20;,'\"é₹", "2026/12/x.pdf", ""]


class Site:
    """Gives the same bytes to each question, and keeps what was asked."""

    def __init__(self):
        self.answer, self.asked = b"", []
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            try:
                line, _ = self.server.accept()
            except OSError:
                return
            with line:
                self.asked.append(line.recv(65_536).decode())
                line.sendall(self.answer)


@pytest.fixture(scope="module")
def site():
    one = Site()
    yield one
    one.server.close()


def old_client(headers=None):
    trusted = ssl.create_default_context(cadata=web_client.trusted_certificates())
    return httpx.Client(verify=trusted, follow_redirects=False, trust_env=False, headers=headers, timeout=5)


def old_way(address, params=None, headers=None):
    with old_client() as line, line.stream("GET", address, params=params, headers=headers) as answer:
        onward = answer.next_request and str(answer.next_request.url)
        return answer.status_code, dict(answer.headers.items()), b"".join(answer.iter_bytes()), onward


def new_way(address, params=None, headers=None):
    line = web_client.open_client()
    question = line.build_request(address, params, headers)
    with line.send(question, web_client.Timeout(read=5, connect=5)) as answer:
        given = {name.lower(): value for name, value in answer.headers.items()}
        onward = answer.next_request and str(answer.next_request.url)
        return answer.status_code, given, b"".join(answer.iter_bytes()), onward


def packed(body, way):
    if way == "chunked":
        pieces = [body[at : at + 5000] for at in range(0, len(body), 5000)]
        told = b"".join(b"%x\r\n%s\r\n" % (len(one), one) for one in pieces) + b"0\r\n\r\n"
        return b"Transfer-Encoding: chunked\r\n", told
    if way == "gzip":
        body = gzip.compress(body)
        return b"Content-Encoding: gzip\r\nContent-Length: %d\r\n" % len(body), body
    return (b"Content-Length: %d\r\n" % len(body) if way == "length" else b""), body


@pytest.mark.parametrize("way", ["length", "chunked", "gzip", "until the end"])
def test_FEAT009_XC47_TC204_every_saved_answer_is_read_the_same(site, way):
    assert len(SAVED) > 100
    for file in SAVED:
        length, body = packed(file.read_bytes(), way)
        kind = KINDS.get(file.suffix, "application/octet-stream").encode()
        head = b"HTTP/1.1 200 OK\r\nContent-Type: " + kind + b"\r\nX-Two: a\r\nConnection: close\r\n" + length
        site.answer = head + b"\r\n" + body
        old, new = (one(f"http://127.0.0.1:{site.port}/file") for one in (old_way, new_way))
        assert old == new, file
        assert old[2] == file.read_bytes(), file


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308, 304, 400, 404, 429, 503])
@pytest.mark.parametrize("target", ["/next?a=1", "https://example.org/a b", "//example.org/x", "file.pdf"])
def test_FEAT009_XC47_TC204_every_status_and_redirect_is_read_the_same(site, status, target):
    site.answer = (
        f"HTTP/1.1 {status} X\r\nLocation: {target}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".encode()
    )
    address = f"http://127.0.0.1:{site.port}/a/file"
    assert old_way(address) == new_way(address)


def questions():
    for name in NAMES:
        config = engine(name).config
        for page in config.pages.values():
            for value in VALUES:
                yield name, config.headers, page, value


class Any(dict):
    def __missing__(self, _):
        return self["value"]


def test_FEAT009_XC47_TC204_every_address_is_written_the_same(site):
    site.answer = b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
    seen, different = 0, []
    for name, headers, page, value in questions():
        fill = Any(value=httpx.QueryParams({"x": value}).__str__()[2:].replace("+", "%20"))
        path, query = page.path.format_map(fill), {k: v.format_map(Any(value=value)) for k, v in page.query.items()}
        site.asked.clear()
        for way in (old_way, new_way):
            way(f"http://127.0.0.1:{site.port}{path}", query or None, headers)
        old, new = site.asked  # the order of the lines too: a website may look at it
        seen += 1
        if old != new:
            different.append((name, old, new))
    assert seen >= len(NAMES) * len(VALUES)
    assert different == []


def test_FEAT009_XC47_TC204_the_question_of_the_day_files_is_the_same(site):
    rules = day_files.load()
    address = rules.address.format(day="20261218")
    assert str(httpx.URL(address)) == str(web_client.URL(address))
    site.answer = b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
    here = f"http://127.0.0.1:{site.port}/file.zip"
    site.asked.clear()
    with old_client(rules.headers) as line, line.stream("GET", here) as answer:
        assert answer.status_code == 200
    line = web_client.open_client(None, rules.headers)
    line.send(line.build_request(here), web_client.Timeout(read=5, connect=5)).close()
    assert site.asked[0] == site.asked[1]
