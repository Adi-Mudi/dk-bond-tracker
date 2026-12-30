"""The one central error handler: every error becomes one Problem (RFC 9457) of contracts/shared-conventions.json."""

import json
import re
import time
from typing import Any
from urllib.parse import quote

from backend.src.shared import logging as log
from backend.src.shared.errors import AppError, RateLimited, Refused
from backend.src.shared.ids import new_id
from backend.src.shared.web import Flask, HTTPException, MethodNotAllowed, Response, g, request

TYPE = "https://dk-bond-tracker.local/problems/"
INTERNAL = (
    "internalError",
    500,
    "Internal error",
    "Try again. If it keeps failing, send feedback with the correlation id.",
)
# errors found by Flask itself before a controller runs
EDGE = {
    404: ("notFound", 404, "Not found", "This address does not exist."),
    405: ("validationError", 405, "Method not allowed", "This path does not accept the requested HTTP method."),
    406: (
        "validationError",
        406,
        "Not acceptable",
        "Ask for application/json (or application/problem+json for errors).",
    ),
    413: ("validationError", 413, "Payload too large", "The request body is larger than 64 KiB."),
    415: ("validationError", 415, "Unsupported media type", "Send the body as application/json."),
}
BAD_REQUEST = ("validationError", 400, "Validation failed", "The request could not be read.")


def body_of(code: str, status: int, title: str, detail: str, number: str) -> dict[str, Any]:
    slug = re.sub("([A-Z])", lambda m: "-" + m[1].lower(), code)
    return {
        "type": TYPE + slug,
        "code": code,
        "title": title,
        "status": status,
        "detail": detail,
        "correlationId": number,
    }


def refused_by_the_server(status: int) -> tuple[dict[str, str], bytes]:
    """The server itself could not read the request, so Flask never saw it: the same Problem with its own number."""
    code, _, title, detail = INTERNAL if status == 500 else EDGE.get(status, BAD_REQUEST)
    number = new_id(time.time_ns() // 1_000_000)
    log.event("request_summary", requestId=number, operationId=None, status=status, code=code, durationMs=0)
    headers = {"Content-Type": "application/problem+json", "Cache-Control": "no-store"}
    headers["X-Content-Type-Options"] = "nosniff"
    return headers, json.dumps(body_of(code, status, title, detail, number)).encode()


def problem(code: str, status: int, title: str, detail: str, errors: list[dict[str, str]] | None = None) -> Response:
    body = body_of(code, status, title, detail, g.request_id)
    if request.url_rule:  # the pattern, never the real address: that can hold an ISIN or what the owner typed
        body["instance"] = quote(re.sub("<(?:[^:>]+:)?([^>]+)>", r"{\1}", request.url_rule.rule))
    g.error_code = code
    if errors:
        body["errors"] = errors
        log.event(
            "validation_rejected",
            requestId=g.request_id,
            operationId=request.endpoint,
            fields=[e["field"] for e in errors],
        )
    r = Response(json.dumps(body), status, mimetype="application/problem+json")
    if status == 401:
        r.headers["WWW-Authenticate"] = "DKBT-Nonce"
    return r


def answer(error: Exception) -> Response:
    if isinstance(error, AppError):
        r = problem(error.code, error.status, error.title, error.detail, error.errors)
        if isinstance(error, Refused):
            r.set_data(json.dumps({**json.loads(r.get_data()), "refusal": error.refusal}))
        if isinstance(error, RateLimited):
            r.headers["Retry-After"] = str(error.retry_after)
            r.headers["RateLimit-Policy"] = '"websites";q=30;w=60'
            r.headers["RateLimit"] = f'"websites";r=0;t={error.retry_after}'
        return r
    if isinstance(error, HTTPException) and error.code and 400 <= error.code < 500:
        r = problem(*EDGE.get(error.code, BAD_REQUEST))
        if isinstance(error, MethodNotAllowed) and error.valid_methods:
            r.headers["Allow"] = ", ".join(sorted({*error.valid_methods} - {"HEAD"}))
        return r
    log.event(
        "internal_error",
        requestId=g.request_id,
        operationId=request.endpoint,
        fingerprint=log.fingerprint(error, request.endpoint),
        **log.error_fields(error),
    )
    return problem(*INTERNAL)


def add_error_handler(app: Flask) -> None:
    app.register_error_handler(Exception, answer)
