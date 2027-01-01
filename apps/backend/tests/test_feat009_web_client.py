"""The door to the websites, against a small server of this computer: the places where Requests or Python alone is less strict."""

import base64
import socket
import ssl
import subprocess
import threading
import time
from contextlib import contextmanager, suppress

import pytest
import web_double
from backend.src.features.sync.gateways.client import failure_of
from backend.src.shared import web_client

SOON = web_client.Timeout(read=0.5, connect=0.5)


@contextmanager
def website(*pieces, wrap=None, stay=0.0):
    """Answers each call with these pieces, then holds the line for some seconds. Gives its port and what it was asked."""
    asked, done = [], threading.Event()

    def answer(line):
        with line:
            try:
                line = wrap(line) if wrap else line
                asked.append(line.recv(65_536).decode())
                for piece in pieces:
                    line.sendall(piece)
                done.wait(stay)
            except OSError:
                asked.append("refused")

    def serve():
        while True:
            try:
                line, _ = server.accept()
            except OSError:
                return
            threading.Thread(target=answer, args=(line,), daemon=True).start()

    with socket.create_server(("127.0.0.1", 0)) as server:
        threading.Thread(target=serve, daemon=True).start()
        yield server.getsockname()[1], asked
        done.set()


GOOD = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok"


def ask(port, scheme="http"):
    client = web_client.open_client()
    with client.send(client.build_request(f"{scheme}://127.0.0.1:{port}/file"), SOON) as answer:
        return answer.status_code, b"".join(answer.iter_bytes()), answer.next_request


def test_FEAT009_XC47_TC204_the_body_of_a_redirect_is_not_read_before_our_limits():
    head = b"HTTP/1.1 302 Found\r\nLocation: /next\r\nContent-Length: 900000000\r\n\r\n" + b"x" * 1000
    with website(head, stay=5) as (port, asked):
        client, started = web_client.open_client(), time.monotonic()
        answer = client.send(client.build_request(f"http://127.0.0.1:{port}/file"), SOON)
        assert time.monotonic() - started < 0.4, "it waited for the body"
        assert str(answer.next_request.url) == f"http://127.0.0.1:{port}/next"
        answer.close()
    assert len(asked) == 1, "it went on by itself"


@pytest.mark.parametrize("name", ["HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"])
def test_FEAT009_XC47_TC205_no_proxy_of_the_surroundings_is_used(monkeypatch, name):
    with website(GOOD) as (proxy, seen), website(GOOD) as (port, asked):
        monkeypatch.delenv("NO_PROXY", raising=False)
        monkeypatch.delenv("no_proxy", raising=False)
        monkeypatch.setenv(name, f"http://127.0.0.1:{proxy}")
        assert ask(port)[:2] == (200, b"ok")
    assert (len(seen), len(asked)) == (0, 1)


def test_FEAT009_XC47_TC205_no_password_of_the_surroundings_is_sent(monkeypatch, tmp_path):
    (tmp_path / "netrc").write_text("machine 127.0.0.1 login owner password word\n", encoding="utf-8")
    monkeypatch.setenv("NETRC", str(tmp_path / "netrc"))
    with website(GOOD) as (port, asked):
        assert ask(port)[0] == 200
    assert "authorization" not in asked[0].lower()
    assert base64.b64encode(b"owner:word").decode() not in asked[0]


@pytest.mark.parametrize("name", ["REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "SSL_CERT_FILE"])
def test_FEAT009_XC47_TC205_no_certificate_list_of_the_surroundings_is_trusted(monkeypatch, tmp_path, name):
    key, own = tmp_path / "key.pem", tmp_path / "own.pem"
    subprocess.run(  # noqa: S603 - a key of this test only
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=127.0.0.1"]
        + ["-addext", "subjectAltName=IP:127.0.0.1", "-keyout", str(key), "-out", str(own)],
        check=True,
        capture_output=True,
    )
    server_side = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_side.load_cert_chain(own, key)

    def wrap(line):
        return server_side.wrap_socket(line, server_side=True)

    monkeypatch.setenv(name, str(own))
    with website(GOOD, wrap=wrap) as (port, asked), pytest.raises(web_client.ConnectError, match="certificate"):
        ask(port, "https")
    assert [one for one in asked if one != "refused"] == [], "the question left before the certificate was good"


def test_FEAT009_XC47_TC206_a_body_that_stops_is_a_timeout_and_no_cut_line():
    head = b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\nthe first piece"
    with website(head, stay=5) as (port, _), pytest.raises(web_client.ReadTimeout) as slow:
        ask(port)
    assert (failure_of(slow.value).kind, failure_of(slow.value).field) == ("timeout", "read")


def test_FEAT009_XC47_TC206_a_line_that_is_cut_is_no_timeout():
    with (
        website(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\nhalf") as (port, _),
        pytest.raises(web_client.ReadError),
    ):
        ask(port)


def test_FEAT009_XC47_TC207_a_cookie_goes_only_to_its_own_website_and_into_no_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    given = GOOD.replace(b"\r\n\r\n", b"\r\nSet-Cookie: visit=1; Path=/\r\n\r\n")
    with website(given) as (port, asked):
        client = web_client.open_client()
        for host in ("127.0.0.1", "127.0.0.1", "localhost"):
            client.send(client.build_request(f"http://{host}:{port}/"), SOON).close()
    assert ["visit=1" in one for one in asked] == [False, True, False]
    assert list(tmp_path.iterdir()) == []


def test_FEAT009_XC47_TC207_a_website_cannot_delete_the_cookie_of_another_one():
    """Python deletes it (PSF-2026-53): the expired line may name any website."""
    given = {
        "www.example.org": "visit=1; Path=/; Domain=example.org",
        "www.example.com": "visit=0; Path=/; Domain=example.org; Expires=Thu, 01 Jan 1970 00:00:00 GMT",
    }
    sent = []

    def answer(request):
        sent.append(request.headers.get("Cookie"))
        return web_double.Response(200, headers={"Set-Cookie": given[request.url.host]})

    client = web_client.open_client(web_double.MockTransport(answer))
    for host in ("www.example.org", "www.example.com", "www.example.org"):
        client.send(client.build_request(f"https://{host}/"), SOON).close()
    assert sent == [None, None, "visit=1"]
    given["www.example.org"] = given["www.example.com"]
    for _ in range(2):
        client.send(client.build_request("https://www.example.org/"), SOON).close()
    assert sent[3:] == ["visit=1", None], "its own website may delete it"


@pytest.mark.parametrize("head", [b"", b"X-A: x", b"Content-Length: 2\r\n", b"Content-Type: application/json\r\n"])
def test_FEAT009_XC47_TC206_a_head_that_breaks_off_is_no_good_answer(head):
    with website(b"HTTP/1.1 200 OK\r\n" + head) as (port, _), pytest.raises(web_client.ReadError):
        ask(port)


@pytest.mark.parametrize(
    "line",
    [b"Content-Length: " + size for size in (b"", b"-5", b"+5", b"0_5", b"x", b"5, 6")]
    + [
        b"Content-Length: 5\r\nContent-Length: 3",
        b"Transfer-Encoding: gzip, chunked",
        b"Transfer-Encoding: chunked\r\nTransfer-Encoding: gzip",
    ],
)
def test_FEAT009_XC47_TC206_an_answer_that_does_not_say_how_long_it_is_is_no_good_answer(line):
    """PSF-2026-47: Python would read on until the line ends, so a cut body would look whole."""
    with website(b"HTTP/1.1 200 OK\r\n" + line + b"\r\n\r\nabcde") as (port, _), pytest.raises(web_client.HTTPError):
        ask(port)


@pytest.mark.parametrize("size", [b"", b"-5", b"zz", b"f" * 30])
def test_FEAT009_XC47_TC206_a_piece_without_a_size_is_no_good_answer(size):
    head = b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
    with website(head + size + b"\r\nabcde\r\n0\r\n\r\n") as (port, _), pytest.raises(web_client.ReadError):
        client = web_client.open_client()
        with client.send(client.build_request(f"http://127.0.0.1:{port}/file"), SOON) as answer:
            list(answer.iter_bytes())


@contextmanager
def dripping(head):
    """After the head one more byte each tenth of a second, for four seconds at most."""
    over = threading.Event()

    def drip():
        line, _ = server.accept()
        with line, suppress(OSError):
            line.recv(65_536)
            line.sendall(head)
            for _ in range(40):
                if not over.wait(0.1):
                    line.sendall(b"x")

    with socket.create_server(("127.0.0.1", 0)) as server:
        threading.Thread(target=drip, daemon=True).start()
        yield server.getsockname()[1]
        over.set()


@pytest.mark.parametrize(
    "head", [b"\r\n", b"Content-Length: 90000\r\n\r\n", b"Transfer-Encoding: chunked\r\n\r\n9000\r\n"]
)
def test_FEAT009_XC47_TC206_a_body_that_drips_comes_piece_by_piece(head):
    """So the callers look at their time and size after each piece."""
    client, started = web_client.open_client(), time.monotonic()
    with dripping(b"HTTP/1.1 200 OK\r\n" + head) as port:
        with client.send(client.build_request(f"http://127.0.0.1:{port}/file"), SOON) as answer:
            pieces = answer.iter_bytes()
            assert [next(pieces) for _ in range(3)] == [b"x"] * 3
    assert time.monotonic() - started < 2


def test_FEAT009_XC47_TC206_closing_the_client_cuts_a_head_that_drips():
    client, started = web_client.open_client(), time.monotonic()
    with dripping(b"HTTP/1.1 200 OK\r\nX-A: ") as port:
        cut = threading.Timer(0.5, client.close)
        cut.start()
        with pytest.raises(web_client.ReadError):
            client.send(client.build_request(f"http://127.0.0.1:{port}/file"), SOON)
    assert time.monotonic() - started < 2


@pytest.mark.parametrize("target", [b"http://[bad", b"https://a:port/"])
def test_FEAT009_XC47_TC204_a_redirect_to_no_address_is_a_failure_of_the_website(target):
    head = b"HTTP/1.1 302 Found\r\nContent-Length: 0\r\nLocation: " + target + b"\r\n\r\n"
    with website(head) as (port, _), pytest.raises(web_client.HTTPError):
        ask(port)


def test_FEAT009_XC47_TC204_the_order_of_the_lines_stays_as_it_was():
    client = web_client.open_client()
    question = client.build_request("https://nsdl.com/a", {"isin": "A B"}, {"User-Agent": "x", "accept": "text/html"})
    assert str(question.url) == "https://nsdl.com/a?isin=A+B"
    assert list(question.headers) == ["Accept-Encoding", "Connection", "User-Agent", "accept"]


def own(path, code="200 OK", more=b""):
    """The answer that names its own question."""
    return b"HTTP/1.1 %s\r\nContent-Length: %d\r\n%s\r\n%s" % (code.encode(), len(path), more, path.encode())


@contextmanager
def talking(answer):
    """A website that keeps the line: `answer` gives the pieces for each path. Gives its port and the paths of each line."""
    lines = []

    def talk(line):
        lines.append(asked := [])
        with line, suppress(OSError):
            while given := line.recv(65_536).decode():
                asked.append(given.split()[1])
                for piece in answer(asked[-1]):
                    line.sendall(piece)
                    time.sleep(0.1)  # the next piece comes later, on its own

    def serve():
        with suppress(OSError):
            while True:
                threading.Thread(target=talk, args=(server.accept()[0],), daemon=True).start()

    with socket.create_server(("127.0.0.1", 0)) as server:
        threading.Thread(target=serve, daemon=True).start()
        yield server.getsockname()[1], lines


def told(client, port, path):
    """What the website says to this question; None: no answer."""
    try:
        with client.send(client.build_request(f"http://127.0.0.1:{port}{path}"), SOON) as answer:
            return b"".join(answer.iter_bytes()).decode()
    except web_client.ReadError:
        return None


EARLY = {
    code: b"HTTP/1.1 %d Early\r\nLink: </a.css>; rel=preload\r\nContent-Length: 5\r\n\r\n" % code
    for code in (100, 102, 103, 150)
}


@pytest.mark.parametrize("codes", [(100,), (102,), (103,), (150,), (103, 103), (100, 103, 102), (103, 100)])
def test_FEAT009_XC47_TC206_an_early_head_never_moves_an_answer_to_the_next_question(codes):
    with talking(lambda path: [*(EARLY[code] for code in codes), own(path)]) as (port, lines):
        client = web_client.open_client()
        assert [told(client, port, path) for path in ("/A", "/B", "/C")] == ["/A", "/B", "/C"]
        client.close()
    assert lines == [["/A", "/B", "/C"]], "the line was not used again, so this test proves nothing"


def test_FEAT009_XC47_TC206_an_early_head_before_a_redirect_moves_no_answer():
    def answer(path):
        sent_on = own(path, "302 Found", b"Location: /B\r\n") if path == "/A" else own(path)
        return [EARLY[103], sent_on]

    with talking(answer) as (port, _):
        client = web_client.open_client()
        with client.send(client.build_request(f"http://127.0.0.1:{port}/A"), SOON) as first:
            assert (first.status_code, first.next_request.url.path) == (302, "/B")
            assert b"".join(first.iter_bytes()) == b"/A"
        with client.send(first.next_request, SOON) as second:
            assert b"".join(second.iter_bytes()) == b"/B"
        with client.send(client.build_request(f"http://127.0.0.1:{port}/A"), SOON) as third:
            assert third.status_code == 302  # closed with its body unread
        assert told(client, port, "/C") == "/C"
        client.close()


def test_FEAT009_XC47_TC206_a_website_that_changes_the_language_gives_no_answer():
    def answer(path):
        return [b"HTTP/1.1 101 Switching\r\nUpgrade: x\r\n\r\n", own(path)] if path == "/A" else [own(path)]

    with talking(answer) as (port, _):
        client = web_client.open_client()
        assert [told(client, port, path) for path in ("/A", "/B")] == [None, "/B"]
        client.close()


@pytest.mark.parametrize(
    "line",
    [
        b"garbage line",
        b"X-A : 1",
        b"X-A: a\rb",
        b"X-A: a\rX-B: b",
        b"X-\0A: 1",
        b"X-A: \0",
        b": 1",
        b"X A: 1",
        b"HTTP/1.1 200 OK",
        b"From here",
        b" Content-Length: 4",
        b"Content-Length: 4",
    ],
)
def test_FEAT009_XC47_TC206_a_broken_line_in_the_head_never_makes_a_cut_answer_whole(line):
    head = b"HTTP/1.1 200 OK\r\n" + line + b"\r\nContent-Type: text/html\r\nContent-Length: 100\r\n\r\nhalf"
    with website(head) as (port, _), pytest.raises(web_client.ReadError):
        ask(port)


def test_FEAT009_XC47_TC206_after_a_broken_head_the_next_question_gets_its_own_answer():
    with talking(lambda path: [own(path, more=b"garbage line\r\n" if path == "/A" else b"")]) as (port, lines):
        client = web_client.open_client()
        assert [told(client, port, path) for path in ("/A", "/B")] == [None, "/B"]
        client.close()
    assert lines == [["/A"], ["/B"]], "the line of the broken answer was used again"


@pytest.mark.parametrize(
    "line",
    [
        b"X-A:",
        b"X-A: a\r\n b",
        b"X-A:\ta\r\n\tb\r\nX-B: 1",
        b"X-A: 1\nX-B: 2",
        b"X-A: \xe9: \xff",
        b"Content-Type: multipart/mixed",
        b"Content-Length: 2",
    ],
)
def test_FEAT009_XC47_TC206_a_rare_but_right_head_is_read(line):
    with website(GOOD.replace(b"Connection", line + b"\r\nConnection")) as (port, _):
        assert ask(port)[:2] == (200, b"ok")


IN_PIECES = b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked%s\r\n\r\n"
RATE = b"8\r\nRate: 9.\r\n8\r\n65%% p.a.\r\n0\r\n\r\n".replace(b"%%", b"%")


@pytest.mark.parametrize("behind", [b"", b" ", b"\t", b" \t "], ids=["nothing", "space", "tab", "both"])
def test_FEAT009_XC47_TC206_a_space_behind_a_word_of_the_head_changes_no_answer(behind):
    """Python would take 'chunked ' for no pieces and leave the sizes in the text, in the middle of a number."""
    with website(IN_PIECES % behind + RATE) as (port, _):
        assert ask(port)[1] == b"Rate: 9.65% p.a."
    with talking(lambda _: [IN_PIECES % behind + RATE]) as (port, lines):
        client = web_client.open_client()
        assert [told(client, port, path) for path in ("/A", "/B")] == ["Rate: 9.65% p.a."] * 2
        client.close()
    assert lines == [["/A", "/B"]]
    with website(IN_PIECES % behind + RATE[:16]) as (port, _), pytest.raises(web_client.ReadError):
        ask(port)


@pytest.mark.parametrize("behind", [b"\x1c", b"\x85", b"\xa0"])
@pytest.mark.parametrize("body", [RATE, RATE[:16]], ids=["whole", "cut"])
def test_FEAT009_XC47_TC206_a_strange_sign_behind_a_word_of_the_head_is_refused(behind, body):
    with website(IN_PIECES % behind + body) as (port, _), pytest.raises(web_client.ReadError):
        ask(port)
    with talking(lambda _: [IN_PIECES % behind + body]) as (port, _):
        client = web_client.open_client()
        assert told(client, port, "/A") is None
        client.close()
