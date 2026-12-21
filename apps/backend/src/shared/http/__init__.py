"""The HTTP edge: request id, nonce check, log line and safe errors around every operation."""
import secrets
import time

from flask import Flask, Response, g, request
from werkzeug.exceptions import HTTPException, NotFound

from backend.src.shared import logging as log
from backend.src.shared.errors import problem
from backend.src.shared.http.nonce import matches

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
MAX_BODY = 64 * 1024


def new_ulid() -> str:
    n = (time.time_ns() // 1_000_000 << 80) | secrets.randbits(80)
    return "".join(ALPHABET[n >> 5 * i & 31] for i in range(25, -1, -1))


def create_app(nonce: str) -> Flask:
    app = Flask("engine", static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = MAX_BODY

    @app.before_request
    def check_caller() -> Response | None:
        g.request_id, g.started = new_ulid(), time.monotonic()
        sent = request.headers.get("X-DKBT-Nonce")
        if matches(sent, nonce):
            return None
        log.event("WARNING", "auth_failed", requestId=g.request_id, operationId=request.endpoint, reason="missing" if sent is None else "wrong")
        return problem("authRequired", g.request_id)

    @app.after_request
    def finish(response: Response) -> Response:
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        log.event("INFO", "request_summary", requestId=g.request_id, operationId=request.endpoint, status=response.status_code, durationMs=round((time.monotonic() - g.started) * 1000))
        return response

    @app.errorhandler(Exception)
    def failed(error: Exception) -> Response:
        if isinstance(error, NotFound):
            return problem("notFound", g.request_id)
        if isinstance(error, HTTPException) and error.code and error.code < 500:
            return Response(status=error.code)
        log.event("ERROR", "internal_error", requestId=g.request_id, operationId=request.endpoint, **log.error_fields(error))
        return problem("internalError", g.request_id)

    return app
