"""The one door to the library that asks the websites. Another one takes its place here, with the same names."""

import ssl
from collections.abc import Mapping
from typing import Any

import certifi
import httpx
from httpx import (
    URL,
    BaseTransport,
    ConnectTimeout,
    DecodingError,
    Headers,
    HTTPError,
    InvalidURL,
    Request,
    Response,
    Timeout,
    TimeoutException,
)

from backend.src.shared.config import WEBSITES

__all__ = [
    "LINE_CUT",
    "BaseTransport",
    "Client",
    "ConnectTimeout",
    "DecodingError",
    "HTTPError",
    "Headers",
    "InvalidURL",
    "NoTimeLimit",
    "Request",
    "Response",
    "Timeout",
    "TimeoutException",
    "URL",
    "open_client",
    "trusted_certificates",
]

# the website closed the line in the middle; the names of this library stay here
LINE_CUT = (httpx.ReadError, httpx.WriteError, httpx.RemoteProtocolError)


def trusted_certificates() -> str:
    """The certificates of the makers of websites that the app trusts."""
    return certifi.contents()


class NoTimeLimit(Exception):
    """A call without a time limit is a mistake in the code: it is refused before anything leaves the phone."""


class Client(httpx.Client):
    """The client of every call to the internet. It has no waiting time of its own, so each call must bring all four."""

    def send(self, request: Request, **options: Any) -> Response:
        limits: Mapping[str, float | None] = request.extensions.get("timeout") or {}
        if not all(limits.get(step) for step in ("connect", "read", "write", "pool")):
            raise NoTimeLimit(request.url.host)
        return super().send(request, **options)


def open_client(transport: BaseTransport | None = None, headers: Mapping[str, str] | None = None) -> Client:
    trusted = ssl.create_default_context(cadata=trusted_certificates())
    return Client(
        transport=transport,
        verify=trusted,
        follow_redirects=WEBSITES["follow_redirects"],
        trust_env=WEBSITES["use_the_proxy_of_the_phone"],
        headers=headers,
        timeout=None,
    )
