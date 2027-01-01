from backend.src.features.portfolio import bond_schemas as bought
from backend.src.features.sync.schemas import sync_body
from backend.src.features.watchlist import schemas
from backend.src.features.watchlist.bond_schemas import before_body, bond_body, brokers_body, page_body, watch_counts
from backend.src.features.watchlist.ledger import page_of
from backend.src.features.watchlist.service import WatchlistService, etag
from backend.src.features.watchlist.watched import Watched
from backend.src.shared.http.writes import Replays, json_body, wanted_version
from backend.src.shared.web import Flask, Response, g, jsonify, request

OPERATIONS = {
    "getBonds": ("GET", "/bonds"),
    "createBond": ("POST", "/bonds"),
    "updateBond": ("PATCH", "/bonds/{bondId}"),
    "deleteWatchBond": ("DELETE", "/bonds/{bondId}"),
    "moveBond": ("POST", "/bonds/{bondId}/move"),
    "linkGoal": ("POST", "/bonds/{bondId}/goal"),
    "lookupIsin": ("GET", "/watch/lookup"),
    "getWatchDetail": ("GET", "/watch/bonds/{bondId}"),
    "getWatchMonths": ("GET", "/watch/months"),
    "getLiquidity": ("GET", "/watch/liquidity"),
    "markChangesSeen": ("POST", "/watch/bonds/{bondId}/seen"),
    "setWatchSort": ("POST", "/watch/sort"),
    "refreshWatchlist": ("POST", "/watch/refresh"),
}


def add_watchlist(app: Flask, service: WatchlistService, replays: Replays) -> None:
    @app.get("/watch/lookup", endpoint="lookupIsin")
    def lookup_isin() -> Response:
        return jsonify(schemas.lookup_body(service.lookup_isin(g.query["isin"])))

    @app.get("/bonds", endpoint="getBonds")
    def get_bonds() -> Response:
        if service.portfolio and g.query.get("view") == "holding":
            found, page = service.held_page(
                g.query, lambda entries, held, sort: page_of(entries, held, sort, {"view": "watching"})
            )
            return jsonify(bought.held_page_body(found, g.query.get("sort", page.sort), watch_counts(page)))
        page, rows = service.page(lambda entries, held, sort: page_of(entries, held, sort, g.query))
        return jsonify(page_body(page, rows))

    @app.post("/bonds", endpoint="createBond")
    @replays.once
    def create_bond() -> Response:
        return changed(service.create_bond(json_body("createBond")), 201)

    @app.patch("/bonds/<bondId>", endpoint="updateBond")
    @replays.once
    def update_bond(bondId: str) -> Response:
        return changed(service.update_bond(bondId, json_body("updateBond"), wanted_version()))

    @app.delete("/bonds/<bondId>", endpoint="deleteWatchBond")
    def delete_watch_bond(bondId: str) -> Response:
        service.delete_watch_bond(bondId)
        return Response(status=204)

    @app.get("/watch/bonds/<bondId>", endpoint="getWatchDetail")
    def get_watch_detail(bondId: str) -> Response:
        one, lookup, everywhere = service.watch_detail(bondId)
        body = {"bond": bond_body(one), "facts": schemas.lookup_body(lookup), "brokers": brokers_body(everywhere)}
        body["before"] = before_body(one.news)
        answer = jsonify(body)
        answer.headers["ETag"] = etag(one.entry)
        return answer

    add_page_parts(app, service, replays)
    if service.portfolio:
        add_move(app, service, replays)


def add_move(app: Flask, service: WatchlistService, replays: Replays) -> None:
    """The way of a bond into the Portfolio. The answers show it as the Portfolio does."""

    @app.post("/bonds/<bondId>/move", endpoint="moveBond")
    @replays.once
    def move_bond(bondId: str) -> Response:
        return jsonify(bought.bond_body(service.move_bond(bondId, json_body("moveBond"))))

    @app.post("/bonds/<bondId>/goal", endpoint="linkGoal")
    @replays.once
    def link_goal(bondId: str) -> Response:
        return jsonify(bought.bond_body(service.link_goal(bondId, json_body("linkGoal")["goalId"])))


def add_page_parts(app: Flask, service: WatchlistService, replays: Replays) -> None:
    """What the page needs beside its bonds: the payouts of the open form, the trades, the order and the Sync."""

    @app.get("/watch/months", endpoint="getWatchMonths")
    def get_watch_months() -> Response:
        return jsonify(schemas.plan_body(service.watch_months(g.query)))

    @app.get("/watch/liquidity", endpoint="getLiquidity")
    def get_liquidity() -> Response:
        return jsonify(schemas.liquidity_body(service.liquidity(g.query["isin"])))

    @app.post("/watch/bonds/<bondId>/seen", endpoint="markChangesSeen")
    @replays.once
    def mark_changes_seen(bondId: str) -> Response:
        service.mark_changes_seen(bondId)
        return Response(status=204)

    @app.post("/watch/sort", endpoint="setWatchSort")
    @replays.once
    def set_watch_sort() -> Response:
        service.set_watch_sort(json_body("setWatchSort")["sort"])
        return Response(status=204)

    @app.post("/watch/refresh", endpoint="refreshWatchlist")
    @replays.once
    def refresh_watchlist() -> Response:
        return jsonify(sync_body(service.refresh_watchlist(request.headers["Idempotency-Key"].lower())))


def changed(one: Watched, status: int = 200) -> Response:
    answer = jsonify(bond_body(one))
    answer.status_code = status
    answer.headers["ETag"] = etag(one.entry)
    if status == 201:
        answer.headers["Location"] = f"/bonds/{one.entry.row}"
    return answer
