from backend.src.features.sync.round import SyncRound
from backend.src.features.sync.schemas import sync_body
from backend.src.shared.web import Flask, Response, jsonify


def add_sync(app: Flask, rounds: SyncRound) -> None:
    @app.get("/sync", endpoint="getSyncState")
    def get_sync_state() -> Response:
        return jsonify(sync_body(rounds.state()))
