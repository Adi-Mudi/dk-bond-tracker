"""getHealth: 200 only when the database file is ready for reads and writes (design S10-L3-5.2)."""

from collections.abc import Callable

from backend.src.shared import logging as log
from backend.src.shared.http.errors import INTERNAL, problem
from backend.src.shared.web import Flask, Response, g, jsonify

API_VERSION = (
    "0.10.0+portfolio-and-goals"  # info.version of contracts/openapi.yaml in its released form, compared by a test
)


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
