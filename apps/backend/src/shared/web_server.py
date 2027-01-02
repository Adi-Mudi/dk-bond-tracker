"""The one door to the library that opens the port of the engine; read only when the engine starts."""

import asyncio
import io
import logging
import ssl
import sys
import zlib
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from typing import Any, NamedTuple, cast
from urllib.parse import unquote_to_bytes

from tornado.http1connection import HTTP1Connection
from tornado.httpserver import HTTPServer
from tornado.httputil import (
    HTTPConnection,
    HTTPHeaders,
    HTTPMessageDelegate,
    HTTPServerConnectionDelegate,
    RequestStartLine,
    ResponseStartLine,
)
from tornado.iostream import IOStream, StreamClosedError
from tornado.netutil import bind_sockets

from backend.src.shared.config import Serving

__all__ = ["create_server"]

BROKEN = b"HTTP/1.1 400 Bad Request\r\n\r\n"  # all that the library itself answers to a request it cannot read
WITHOUT_BODY = (204, 304)
SETTLED = ("CONTENT_LENGTH", "TRANSFER_ENCODING")  # the body is whole when the app gets it
logging.getLogger("tornado").addHandler(logging.NullHandler())  # our own log tells of every request


class Said(NamedTuple):
    status: int
    headers: Iterable[tuple[str, str]]
    body: bytes


Refusal = Callable[[Any, int], tuple[int, list[tuple[str, str]], bytes]]


def create_server(app: Any, refusal: Refusal, port: int, how: Serving, lock: ssl.SSLContext) -> "Server":
    """`refusal` writes the answer to a request that is so broken that the app never sees it. `lock` is the certificate of
    this start: there is no way to open the port without one."""
    return Server(app, refusal, port, how, lock)


class Server(HTTPServerConnectionDelegate):
    """The port is open from the start, so a port in use is an OSError here; requests are answered while it runs."""

    def __init__(self, app: Any, refusal: Refusal, port: int, how: Serving, lock: ssl.SSLContext) -> None:
        self.app, self.how, self.lock = app, how, lock
        self.refusal = refusal
        self._sockets = bind_sockets(port, address=how.host)
        self.effective_port: int = self._sockets[0].getsockname()[1]
        self.pool = ThreadPoolExecutor(how.threads, "request")
        self._loop = asyncio.new_event_loop()
        self._end = asyncio.Event()

    def refuse(self, status: int) -> Said:
        return Said(*self.refusal(self.app, status))

    def run(self) -> None:
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._serve())
        except (KeyboardInterrupt, SystemExit):
            pass
        finally:
            self.pool.shutdown(wait=False, cancel_futures=True)

    def close(self) -> None:
        """From any thread."""
        self._loop.call_soon_threadsafe(self._end.set)

    def give_up(self) -> None:
        """Closes the port of a server that never ran."""
        for one in self._sockets:
            one.close()
        self._loop.close()

    async def _serve(self) -> None:
        door = Door(
            self,
            ssl_options=self.lock,
            max_header_size=4 * self.how.most_head,  # a head between the two limits still gets its answer
            max_body_size=sys.maxsize,  # Asked counts the body itself, so that too much gets its answer too
            idle_connection_timeout=self.how.idle_s,
            body_timeout=self.how.idle_s,
        )
        door.refuse = self.refuse
        door.add_sockets(self._sockets)
        await self._end.wait()
        door.stop()
        await door.close_all_connections()

    def start_request(self, server_conn: object, request_conn: HTTPConnection) -> HTTPMessageDelegate:
        return Asked(self, cast(HTTP1Connection, request_conn))


class Door(HTTPServer):
    refuse: Callable[[int], Said]

    def handle_stream(self, stream: IOStream, address: tuple[Any, ...]) -> None:
        plain = stream.write

        def write(data: bytes | memoryview) -> Any:
            return plain(as_bytes(self.refuse(400)) if data == BROKEN else data)

        stream.write = write  # type: ignore[method-assign]  # our own refusal - Tornado has no other place
        super().handle_stream(stream, address)


class Asked(HTTPMessageDelegate):
    """One request: collected, given to the app in a thread of the pool, and answered."""

    def __init__(self, server: Server, line: HTTP1Connection) -> None:
        self.server, self.line = server, line
        self.body, self.answered = bytearray(), False

    def headers_received(self, start_line: RequestStartLine | ResponseStartLine, headers: HTTPHeaders) -> None:
        self.start, self.headers = cast(RequestStartLine, start_line), headers
        size = sum(len(name) + len(value) + 4 for name, value in headers.get_all())
        if size > self.server.how.most_head or not self.start.method.isupper():
            self.answer(self.server.refuse(400))
        elif (told := headers.get("Content-Length", "")).isdecimal() and is_more(told, self.server.how.most_body):
            self.answer(self.server.refuse(413))

    def data_received(self, chunk: bytes) -> None:
        if self.answered:  # nothing of a refused request is kept
            return
        self.body += chunk
        if len(self.body) > self.server.how.most_body:
            self.answer(self.server.refuse(413))

    def finish(self) -> None:
        if not self.answered:
            self.task = asyncio.get_running_loop().create_task(self._ask())

    def on_connection_close(self) -> None:
        self.answered = True

    async def _ask(self) -> None:
        asked = asyncio.wrap_future(self.server.pool.submit(self._said_by_the_app))
        await asyncio.wait({asked})
        said = self.server.refuse(500) if asked.exception() else asked.result()  # one request never ends the engine
        if not self.answered:
            self.answer(said)

    def _said_by_the_app(self) -> Said:
        told: list[tuple[str, list[tuple[str, str]]]] = []
        found = self.server.app(self.environ(), lambda status, headers, *_: told.append((status, headers)))
        try:
            body = b"".join(found)
        finally:
            if hasattr(found, "close"):
                found.close()
        return Said(int(told[-1][0][:3]), told[-1][1], body)

    def answer(self, said: Said) -> None:
        self.answered = True
        headers = HTTPHeaders()
        for name, value in said.headers:
            headers.add(name, value)
        if len(said.body) > self.server.how.pack_above and self.start.method != "HEAD":
            headers["Vary"] = "Accept-Encoding"
            if "gzip" in self.headers.get("Accept-Encoding", ""):
                headers["Content-Encoding"] = "gzip"
                said = said._replace(body=packed(said.body))
        if said.status not in WITHOUT_BODY and self.start.method != "HEAD":  # HEAD keeps the length of the real answer
            headers["Content-Length"] = str(len(said.body))
        if self.server.how.name:
            headers["Server"] = self.server.how.name
        body = b"" if self.start.method == "HEAD" else said.body
        try:
            self.line.write_headers(ResponseStartLine("HTTP/1.1", said.status, phrase(said.status)), headers, body)
            self.line.finish()
        except StreamClosedError:  # the app went away before its answer
            return

    def environ(self) -> dict[str, Any]:
        path, _, query = self.start.path.partition("?")
        if "://" in path:  # a full address is allowed too
            path = "/" + path.partition("://")[2].partition("/")[2]
        said: dict[str, Any] = {
            "REQUEST_METHOD": self.start.method,
            "SCRIPT_NAME": "",
            "PATH_INFO": unquote_to_bytes(path).decode("latin-1"),
            "QUERY_STRING": query,
            "SERVER_NAME": self.server.how.host,
            "SERVER_PORT": str(self.server.effective_port),
            "SERVER_PROTOCOL": self.start.version,
            "REMOTE_ADDR": self.server.how.host,
            "wsgi.version": (1, 0),
            "wsgi.url_scheme": "https",
            "wsgi.input": io.BytesIO(self.body),
            "wsgi.errors": sys.stderr,
            "wsgi.multithread": True,
            "wsgi.multiprocess": False,
            "wsgi.run_once": False,
        }
        if self.body or "Content-Length" in self.headers:
            said["CONTENT_LENGTH"] = str(len(self.body))
        for name, value in self.headers.items():
            key = name.upper().replace("-", "_")
            if key == "CONTENT_TYPE":
                said[key] = value
            elif "_" not in name and key not in SETTLED:  # X_DKBT_Nonce is not X-DKBT-Nonce
                said[f"HTTP_{key}"] = value
        return said


def packed(body: bytes) -> bytes:
    """gzip (RFC 1952) at its quickest step: half a millisecond for 134 KB.

    Dart reads an encrypted answer in pieces of 8 KB, each a way to another thread and back: 134 KB took 0.1 s.
    """
    pack = zlib.compressobj(level=1, wbits=16 + zlib.MAX_WBITS)
    return pack.compress(body) + pack.flush()


def is_more(told: str, most: int) -> bool:
    return len(told.lstrip("0")) > len(str(most)) or int(told[-len(str(most)) :]) > most


def phrase(status: int) -> str:
    return HTTPStatus(status).phrase


def as_bytes(said: Said) -> bytes:
    headers = [*said.headers, ("Content-Length", str(len(said.body))), ("Connection", "close")]
    head = "".join(f"{name}: {value}\r\n" for name, value in headers)
    return f"HTTP/1.1 {said.status} {phrase(said.status)}\r\n{head}\r\n".encode("latin-1") + said.body
