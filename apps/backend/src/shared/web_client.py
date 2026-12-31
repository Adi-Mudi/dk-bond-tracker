"""The one door to the library that asks the websites. Another one takes its place here, with the same names.

Only the lower part of Requests is used, its adapter. A Session would read the whole body of a redirect without our size
limit, and take proxies, passwords and certificates from its surroundings.
"""

import http.client
import re
import socket
import ssl
import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from types import TracebackType
from typing import Any, Self
from urllib.parse import parse_qsl, urljoin, urlsplit, urlunsplit
from weakref import WeakSet

import certifi
import requests
from requests.adapters import BaseAdapter, HTTPAdapter
from requests.cookies import RequestsCookieJar, extract_cookies_to_jar, get_cookie_header
from requests.structures import CaseInsensitiveDict
from urllib3.exceptions import DecodeError, ProtocolError, ReadTimeoutError, SSLError
from urllib3.exceptions import HTTPError as LowerError

from backend.src.shared.config import WEBSITES

BaseTransport = BaseAdapter
InvalidURL = requests.exceptions.InvalidURL
type Headers = CaseInsensitiveDict[str]
PIECE: int = WEBSITES["most_piece_bytes"]
NUMBER = re.compile(r"[0-9]+")
EMPTY = (b"\r\n", b"\n")
FIRST_LINE = re.compile(rb"HTTP/[^\0\n\v\f\r]*\r?\n")
HEAD_LINE = re.compile(rb"(?:(?:[!#$%&'*+.^_`|~0-9A-Za-z-]+:|[ \t])[^\0\n\v\f\r]*)?\r?\n")
EARLY = frozenset(range(100, 200)) - {101}  # heads that come before the true one
ONWARD = frozenset({301, 302, 303, 307, 308})
USUAL = {"Accept": "*/*", "Accept-Encoding": "gzip, deflate", "Connection": "keep-alive"}


class HTTPError(Exception):
    """A call that brought no whole answer."""


class TimeoutException(HTTPError): ...


class ConnectTimeout(TimeoutException): ...


class ReadTimeout(TimeoutException): ...


class ConnectError(HTTPError): ...


class ReadError(HTTPError): ...


class DecodingError(HTTPError): ...


LINE_CUT = (ReadError,)  # the website closed the line in the middle


class NoTimeLimit(Exception):
    """A call without a time limit is a mistake in the code: it is refused before anything leaves the phone."""


@dataclass(frozen=True)
class Timeout:
    """Seconds without a sign of life: for the line to stand, and then for each piece of the answer."""

    read: float | None
    connect: float | None


class URL:
    """An address as the library writes it, read by the reader that the library connects with: the check and the call
    can never mean two different websites."""

    def __init__(self, address: str, params: Mapping[str, str] | None = None) -> None:
        asked = requests.PreparedRequest()
        asked.prepare_url(address, params)
        self._text = asked.url or ""
        self._parts = urlsplit(self._text)

    def __str__(self) -> str:
        return self._text

    @property
    def scheme(self) -> str:
        return self._parts.scheme

    @property
    def host(self) -> str:
        return self._parts.hostname or ""

    @property
    def port(self) -> int | None:
        return self._parts.port

    @property
    def path(self) -> str:
        return self._parts.path

    @property
    def params(self) -> dict[str, str]:
        return dict(parse_qsl(self._parts.query, keep_blank_values=True))

    def without_query(self) -> str:
        return urlunsplit(self._parts._replace(query=""))


@dataclass
class Request:
    url: URL
    headers: Headers


class Response:
    """An answer whose body is still on the line."""

    def __init__(self, request: Request, raw: requests.Response) -> None:
        self._raw = raw
        self.status_code = raw.status_code
        self.headers: Headers = raw.headers
        target = raw.headers.get("Location") if raw.status_code in ONWARD else None
        self.next_request = Request(URL(urljoin(str(request.url), target)), request.headers.copy()) if target else None

    def iter_bytes(self) -> Iterator[bytes]:
        """Each piece as it comes. To wait for a full one would let a body that drips go around our time limit."""
        with own_failures():
            while piece := self._raw.raw.read1(PIECE, decode_content=True):
                yield piece

    def close(self) -> None:
        self._raw.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None, at: TracebackType | None) -> None:
        self.close()


@contextmanager
def own_failures() -> Iterator[None]:
    """The failures of Requests and of the part below it, in our own words."""
    try:
        yield
    except InvalidURL:
        raise
    except requests.exceptions.ConnectTimeout as error:
        raise ConnectTimeout(str(error)) from error
    except (requests.exceptions.ReadTimeout, ReadTimeoutError) as error:
        raise ReadTimeout(str(error)) from error
    except DecodeError as error:
        raise DecodingError(str(error)) from error
    except requests.exceptions.ConnectionError as error:
        cut = any(isinstance(cause, ProtocolError) for cause in error.args)
        raise (ReadError if cut else ConnectError)(str(error)) from error
    except requests.exceptions.RequestException as error:
        raise HTTPError(str(error)) from error
    except (ProtocolError, SSLError, OSError) as error:
        raise ReadError(str(error)) from error
    except LowerError as error:
        raise HTTPError(str(error)) from error


def trusted_certificates() -> str:
    """The certificates of the makers of websites that the app trusts."""
    return certifi.contents()


def merged(usual: Mapping[str, str], own: Mapping[str, str] | None) -> Headers:
    """The own lines stand behind the usual ones that they do not replace: a website may look at the order."""
    given: Headers = CaseInsensitiveDict(own or {})
    return CaseInsensitiveDict([*((k, v) for k, v in usual.items() if k not in given), *given.items()])


class Head:
    """The head of an answer while it is read. Python drops a broken line and all lines behind it, also the length, so
    every line must be a whole and right one (RFC 9112)."""

    def __init__(self, line: Any) -> None:
        self._line = line
        self._before = b"\n"

    def readline(self, most: int = -1) -> bytes:
        found: bytes = self._line.readline(most)
        if not found:
            raise http.client.RemoteDisconnected("the line was cut in the head of the answer")
        first = self._before in EMPTY
        right = FIRST_LINE if first else HEAD_LINE
        folded_too_soon = self._before.startswith(b"HTTP/") and found.startswith((b" ", b"\t"))
        if folded_too_soon or not right.fullmatch(found):
            raise http.client.HTTPException("a broken line in the head of the answer")
        self._before = found
        # Spaces behind a value do not belong to it (RFC 9112, 5.1); Python reads "chunked " as another word.
        return found if found[:1] in b" \t" else found.rstrip(b" \t\r\n") + b"\r\n"

    def close(self) -> None:
        self._line.close()


class WholeHead(http.client.HTTPResponse):
    """Python takes a length that is no number (PSF-2026-47) for no length: a cut body would look like a good answer. And
    it takes an early head (102, 103) for the answer: the next question would get the answer of this one."""

    def begin(self) -> None:
        line = self.fp
        head: Any = Head(line)
        self.fp = head
        try:
            super().begin()
            while self.status in EARLY:
                self.headers = self.msg = None  # type: ignore[assignment]  # - without them begin() reads the next head
                super().begin()
        finally:
            if self.fp is head:
                self.fp = line
        if self.status == http.HTTPStatus.SWITCHING_PROTOCOLS:
            raise http.client.HTTPException("the website speaks another language from here on")
        sizes = {one.strip() for one in ",".join(self.headers.get_all("Content-Length", [])).split(",")}
        one_size = len(sizes) == 1 and all(map(NUMBER.fullmatch, sizes))
        coded = self.headers.get_all("Transfer-Encoding", [])
        if len(coded) != int(self.chunked) or ("Content-Length" in self.headers and not one_size):
            raise http.client.HTTPException("the answer does not say how long it is")


class Line(HTTPAdapter):
    """The lines to the websites. The certificate is always checked against our own list; nobody can switch it off."""

    def init_poolmanager(self, *sizes: Any, **options: Any) -> None:
        self._guard = threading.Lock()
        self._standing: WeakSet[Any] = WeakSet()
        trusted = ssl.create_default_context(cadata=trusted_certificates())
        super().init_poolmanager(*sizes, **{**options, "ssl_context": trusted})
        kinds = self.poolmanager.pool_classes_by_scheme
        self.poolmanager.pool_classes_by_scheme = {name: self._noting(kind) for name, kind in kinds.items()}

    def _noting(self, kind: Any) -> Any:
        """The same kind of line, but each one is noted before it is opened, so close() finds it."""

        def connect(one: Any) -> None:
            with self._guard:
                self._standing.add(one)
            kind.ConnectionCls.connect(one)

        noted = type("NotedLine", (kind.ConnectionCls,), {"connect": connect, "response_class": WholeHead})
        return type("NotedLines", (kind,), {"ConnectionCls": noted})

    def close(self) -> None:
        """Cuts the lines that are being read too: Requests alone closes only those that wait."""
        super().close()
        with self._guard:
            standing = [one.sock for one in self._standing if one.sock]
        for line in standing:
            with suppress(OSError):
                socket.socket.shutdown(line, socket.SHUT_RDWR)

    def cert_verify(self, conn: Any, *_: Any) -> None:
        conn.cert_reqs = "CERT_REQUIRED"


class Client:
    """The client of every call to the internet. It has no waiting time of its own, so each call must bring both. It goes
    to one address: the caller looks at the next one first."""

    def __init__(self, transport: BaseTransport | None, headers: Mapping[str, str] | None) -> None:
        self._line = transport or Line()
        self._headers = merged(USUAL, headers)
        self._cookies = RequestsCookieJar()  # in memory only, each for its own website
        self._guard = threading.Lock()
        self.is_closed = False

    def build_request(
        self, address: str | URL, params: Mapping[str, str] | None = None, headers: Mapping[str, str] | None = None
    ) -> Request:
        return Request(URL(str(address), params), merged(self._headers, headers))

    def send(self, request: Request, limits: Timeout | None) -> Response:
        if not (limits and limits.connect and limits.read):
            raise NoTimeLimit(request.url.host)
        asked = requests.Request("GET", str(request.url), headers=dict(request.headers)).prepare()
        with self._guard:
            cookies = get_cookie_header(self._cookies, asked)
        if cookies:
            asked.headers["Cookie"] = cookies
        with own_failures():
            raw = self._line.send(asked, stream=True, timeout=(limits.connect, limits.read))
        try:
            self._take_cookies(asked, raw, request.url.host)
            return Response(request, raw)
        except ValueError as error:  # sent on to something that is no address
            raw.close()
            raise ReadError(str(error)) from error

    def _take_cookies(self, asked: requests.PreparedRequest, raw: requests.Response, host: str) -> None:
        """Python lets a website delete the cookie of another one (PSF-2026-53), so those are put back."""
        with self._guard:
            others = [one for one in self._cookies if not f".{host}".endswith(f".{one.domain.lstrip('.')}")]
            extract_cookies_to_jar(self._cookies, asked, raw.raw)
            for one in others:
                self._cookies.set_cookie(one)

    def close(self) -> None:
        self.is_closed = True
        self._line.close()


def open_client(transport: BaseTransport | None = None, headers: Mapping[str, str] | None = None) -> Client:
    return Client(transport, headers)
