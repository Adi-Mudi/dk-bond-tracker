"""The one door to the library that answers the requests of the app. Another one takes its place here, with the same names."""

from flask import Flask, Response, g, jsonify, make_response, request
from werkzeug.exceptions import HTTPException, MethodNotAllowed, NotAcceptable, UnsupportedMediaType

__all__ = [
    "Flask",
    "HTTPException",
    "MethodNotAllowed",
    "NotAcceptable",
    "Response",
    "UnsupportedMediaType",
    "g",
    "jsonify",
    "make_response",
    "request",
]
