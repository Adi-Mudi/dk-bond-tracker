"""The one door of the tests to the library that asks the websites: its invented websites and its failures."""

from backend.src.shared.web_client import URL, BaseTransport, Client, ConnectTimeout, Request, Response, Timeout
from httpx import ConnectError, MockTransport, ReadError, ReadTimeout, RemoteProtocolError, WriteError

__all__ = [
    "BaseTransport",
    "Client",
    "ConnectError",
    "ConnectTimeout",
    "MockTransport",
    "ReadError",
    "ReadTimeout",
    "RemoteProtocolError",
    "Request",
    "Response",
    "Timeout",
    "URL",
    "WriteError",
]
