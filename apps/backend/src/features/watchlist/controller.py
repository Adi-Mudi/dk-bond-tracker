from flask import Flask, Response, g, jsonify

from backend.src.features.watchlist import schemas
from backend.src.features.watchlist.service import WatchlistService

OPERATIONS = {"lookupIsin": ("GET", "/watch/lookup")}


def add_watchlist(app: Flask, service: WatchlistService) -> None:
    @app.get("/watch/lookup", endpoint="lookupIsin")
    def lookup_isin() -> Response:
        return jsonify(schemas.lookup_body(service.lookup_isin(g.query["isin"])))
