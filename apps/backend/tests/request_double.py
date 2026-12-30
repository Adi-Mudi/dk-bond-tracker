"""The one door of the tests to the library that answers the app: a caller without a port, and its own errors."""

from backend.src.shared.web import HTTPException, NotAcceptable, UnsupportedMediaType, request
from werkzeug.exceptions import BadRequest, default_exceptions
from werkzeug.test import Client
from werkzeug.wrappers import Response

__all__ = [
    "BadRequest",
    "Client",
    "HTTPException",
    "NotAcceptable",
    "Response",
    "UnsupportedMediaType",
    "default_exceptions",
    "request",
]
