"""getHealth: 200 only when the database file is ready for reads and writes (design S10-L3-5.2)."""

from collections.abc import Callable

from flask import Flask, Response, g, jsonify

from backend.src.shared import logging as log
from backend.src.shared.http.errors import INTERNAL, problem

API_VERSION = "0.5.1+files-moved-to-the-new-folder-plan"  # info.version of contracts/openapi.yaml, compared by a test


def add_health(app: Flask, failed_check: Callable[[], str | None]) -> None:
    @app.get("/health", endpoint="getHealth")
    def get_health() -> Response:
        failed = failed_check()
        if failed is None:
            return jsonify(status="ok", version=API_VERSION)
        log.event(
            "internal_error", requestId=g.request_id, operationId="getHealth", excType="HealthCheckFailed", stack=failed
        )
        return problem(*INTERNAL)
