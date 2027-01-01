from backend.src.features.settings.rules import Prefs
from backend.src.features.settings.schemas import prefs_body
from backend.src.features.settings.service import SettingsService, etag
from backend.src.shared.http.writes import Replays, json_body
from backend.src.shared.web import Flask, Response, jsonify, request

OPERATIONS = {
    "getPrefs": ("GET", "/prefs"),
    "updatePrefs": ("PATCH", "/prefs"),
}


def add_settings(app: Flask, service: SettingsService, replays: Replays) -> None:
    @app.get("/prefs", endpoint="getPrefs")
    def get_prefs() -> Response:
        return answer_of(service.get_prefs())

    @app.patch("/prefs", endpoint="updatePrefs")
    @replays.once
    def update_prefs() -> Response:
        return answer_of(service.update_prefs(json_body("updatePrefs"), request.headers.get("If-Match")))


def answer_of(one: Prefs) -> Response:
    answer = jsonify(prefs_body(one))
    answer.headers["ETag"] = etag(one)
    return answer
