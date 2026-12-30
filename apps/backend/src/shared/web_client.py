"""The one door to the library that asks the websites. Another one takes its place here, with the same names."""

import certifi
from httpx import (
    URL,
    BaseTransport,
    Client,
    ConnectTimeout,
    DecodingError,
    Headers,
    HTTPError,
    InvalidURL,
    Request,
    Timeout,
    TimeoutException,
)

__all__ = [
    "BaseTransport",
    "Client",
    "ConnectTimeout",
    "DecodingError",
    "HTTPError",
    "Headers",
    "InvalidURL",
    "Request",
    "Timeout",
    "TimeoutException",
    "URL",
    "trusted_certificates",
]


def trusted_certificates() -> str:
    """The certificates of the makers of websites that the app trusts."""
    return certifi.contents()
