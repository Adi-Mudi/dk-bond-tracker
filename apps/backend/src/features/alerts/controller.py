from backend.src.features.alerts.schemas import alerts_body
from backend.src.features.alerts.service import AlertsService
from backend.src.shared.http.writes import Replays
from backend.src.shared.web import Flask, Response, g, jsonify

OPERATIONS = {
    "getAlerts": ("GET", "/alerts"),
    "dismissAlert": ("POST", "/alerts/{alertId}"),
}


def add_alerts(app: Flask, service: AlertsService, replays: Replays) -> None:
    @app.get("/alerts", endpoint="getAlerts")
    def get_alerts() -> Response:
        return jsonify(alerts_body(service.get_alerts(**g.query)))

    @app.post("/alerts/<alertId>", endpoint="dismissAlert")
    @replays.once
    def dismiss_alert(alertId: str) -> Response:
        service.dismiss_alert(alertId)
        return Response(status=204)
