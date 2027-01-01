"""The one door of the tests to the library that asks the websites: its invented websites and its failures."""

import http.client
import io
import json as as_json
from types import SimpleNamespace

from backend.src.shared import web_client
from backend.src.shared.web_client import URL, BaseTransport, Client, Request, Timeout
from requests import adapters
from requests.structures import CaseInsensitiveDict
from urllib3 import HTTPResponse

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


class Told:
    """A failure that a test throws; it may name the question."""

    def __init__(self, message, request=None):
        super().__init__(message)
        self.request = request


class ConnectError(Told, web_client.ConnectError): ...


class ConnectTimeout(Told, web_client.ConnectTimeout): ...


class ReadError(Told, web_client.ReadError): ...


class ReadTimeout(Told, web_client.ReadTimeout): ...


class WriteError(Told, web_client.ReadError): ...


class RemoteProtocolError(Told, web_client.ReadError): ...


class Response:
    """What an invented website answers."""

    def __init__(self, status, content=b"", text=None, json=None, headers=None):
        self.status, self.content = status, content
        self.headers = CaseInsensitiveDict(headers or {})
        if text is not None:
            self.content = text.encode()
        elif json is not None:
            self.content = as_json.dumps(json).encode()
            self.headers.setdefault("Content-Type", "application/json")


class Drops(io.RawIOBase):
    """A body that comes piece by piece, for as long as somebody reads it."""

    def __init__(self, pieces):
        self.pieces = iter(pieces)

    def readable(self):
        return True

    def readinto(self, space):
        piece = next(self.pieces, b"")
        space[: len(piece)] = piece
        return len(piece)


class MockTransport(adapters.HTTPAdapter):
    """In place of the line to the websites: every question goes to one function."""

    def __init__(self, answer):
        super().__init__()
        self.answer = answer

    def send(self, request, **_):
        given = self.answer(Request(URL(request.url), request.headers))
        body = given.content if isinstance(given.content, bytes) else Drops(given.content)
        told = http.client.HTTPMessage()
        for name, value in given.headers.items():
            told[name] = value
        raw = HTTPResponse(
            body=io.BytesIO(body) if isinstance(body, bytes) else io.BufferedReader(body),
            headers=dict(given.headers),
            status=given.status,
            preload_content=False,
            decode_content=False,
            original_response=SimpleNamespace(msg=told, isclosed=lambda: False, close=lambda: None),
        )
        return self.build_response(request, raw)
