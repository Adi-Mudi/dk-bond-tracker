"""The HTTP edge: request id, nonce check, log line and safe errors around every operation."""

import secrets
import time
from typing import Any

from flask import Flask, Response, g, request
from werkzeug.exceptions import MethodNotAllowed, NotAcceptable

from backend.src.shared import logging as log
from backend.src.shared.errors import AuthRequired
from backend.src.shared.http.contract import check_query, load_later
from backend.src.shared.http.errors import add_error_handler
from backend.src.shared.http.nonce import matches

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
MAX_BODY = 64 * 1024
ANSWERS = ("application/json", "application/problem+json")


def new_ulid() -> str:
    n = (time.time_ns() // 1_000_000 << 80) | secrets.randbits(80)
    return "".join(ALPHABET[n >> 5 * i & 31] for i in range(25, -1, -1))


def check_request() -> dict[str, Any]:
    if request.endpoint is None:
        return {}
    if request.method == "HEAD":
        raise MethodNotAllowed(request.url_rule.methods if request.url_rule else None)
    if request.accept_mimetypes and not request.accept_mimetypes.best_match(ANSWERS):
        raise NotAcceptable
    return check_query(request.endpoint, request.args.to_dict(flat=False))


def create_app(nonce: str) -> Flask:
    app = Flask("engine", static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = MAX_BODY
    app.config["PROVIDE_AUTOMATIC_OPTIONS"] = False
    app.url_map.merge_slashes = False

    @app.before_request
    def check_caller() -> None:
        g.request_id, g.started = new_ulid(), time.monotonic()
        log.request_id.set(g.request_id)
        sent = request.headers.get("X-DKBT-Nonce")
        if matches(sent, nonce):
            g.query = check_request()
            return
        log.event(
            "auth_failed",
            requestId=g.request_id,
            operationId=request.endpoint,
            reason="missing" if sent is None else "wrong",
        )
        raise AuthRequired

    @app.after_request
    def finish(response: Response) -> Response:
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        log.event(
            "request_summary",
            requestId=g.request_id,
            operationId=request.endpoint,
            status=response.status_code,
            code=g.get("error_code"),
            durationMs=round((time.monotonic() - g.started) * 1000),
        )
        if g.get("query"):  # the first list is answered: the app can use the time until the owner taps
            response.call_on_close(load_later)
        return response

    add_error_handler(app)
    return app
