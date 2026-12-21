"""The one error shape of the API, application/problem+json (contracts/shared-conventions.json Problem)."""
import json

from flask import Response

TITLES = {"authRequired": (401, "Authentication required", "Missing or invalid X-DKBT-Nonce header."),
          "notFound": (404, "Not found", "This address does not exist."),
          "internalError": (500, "Internal error", "Something unexpected went wrong; nothing was changed.")}


def problem(code: str, request_id: str) -> Response:
    status, title, detail = TITLES[code]
    body = {"code": code, "title": title, "status": status, "detail": detail, "correlationId": request_id}
    r = Response(json.dumps(body), status, mimetype="application/problem+json")
    if status == 401:
        r.headers["WWW-Authenticate"] = "DKBT-Nonce"
    return r
