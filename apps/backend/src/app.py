"""Start of the engine in the order of design D8-3: settings, log, database (with the first start of FEAT-236), nonce,
then the port."""

import json
import os
import sys
import threading
from pathlib import Path
from typing import TYPE_CHECKING

import migrate
from flask import Flask

from backend.src.features.maintenance import service as maintenance
from backend.src.features.watchlist.controller import add_watchlist
from backend.src.features.watchlist.service import WatchlistService
from backend.src.shared import logging as log
from backend.src.shared.config import BIND_HOST, ConfigError, Settings
from backend.src.shared.db import Database
from backend.src.shared.health import add_health
from backend.src.shared.http import create_app
from backend.src.shared.http.nonce import write_nonce

if TYPE_CHECKING:
    import httpx

    from backend.src.features.sync.rules import BondFacts
    from backend.src.features.sync.service import SyncService


class Websites:
    def __init__(self, transport: "httpx.BaseTransport | None") -> None:
        self._transport = transport
        self._guard = threading.Lock()
        self._sync: SyncService | None = None

    def look_up(self, isin: str) -> "BondFacts | None":
        with self._guard:
            if self._sync is None:
                self._sync = self._load()
        return self._sync.look_up(isin)

    def _load(self) -> "SyncService":
        from backend.src.features.sync.gateways import load_engines
        from backend.src.features.sync.gateways.client import Caller
        from backend.src.features.sync.service import SyncService

        return SyncService(load_engines().ready, Caller(self._transport))


def build_facts(folder: Path) -> dict[str, str]:
    """appVersion, buildCommit and buildTime, written next to main.py by config/scripts/build_android.sh."""
    file = folder / "build_info.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}


def build(settings: Settings, changelog: Path, transport: "httpx.BaseTransport | None" = None) -> Flask:
    """The one place where the parts are put together."""
    database = Database(settings.data_dir / "bonds.db", changelog)
    maintenance.first_start(database)  # the old-app import, the migrations, the starting rows (FEAT-236)
    log.event(
        "engine_started",
        buildType=settings.build,
        schemaVersion=database.schema_version,
        **build_facts(changelog.parent),
    )
    app = create_app(write_nonce(settings.data_dir))
    add_health(app, database.failed_check)
    add_watchlist(app, WatchlistService(database, Websites(transport).look_up))
    return app


def main(changelog: Path) -> int:
    """Runs the engine until it stops. DKBT_DATA_DIR/run/stopped then tells the app that a new start is safe."""
    try:
        return run(changelog)
    finally:
        folder = Path(os.environ.get("DKBT_DATA_DIR") or "/nonexistent")
        if folder.is_dir() and os.access(folder, os.W_OK):
            (folder / "run").mkdir(mode=0o700, exist_ok=True)
            (folder / "run/stopped").touch(mode=0o600)


def run(changelog: Path) -> int:
    from waitress import create_server

    try:
        settings = Settings.from_env()
    except ConfigError as e:
        line = f'{{"level": "CRITICAL", "event": "startup_failed", "key": "{e.key}"}}'
        print(line, file=sys.stderr)  # noqa: T201 - the log cannot start yet
        return 2
    log.start(settings.data_dir, settings.log_level)
    try:
        app = build(settings, changelog)
    except (migrate.MigrationError, OSError, *maintenance.START_ERRORS) as e:
        log.event("db_open_failed", excType=type(e).__name__)
        return 3
    try:
        server = create_server(app, host=BIND_HOST, port=settings.port, threads=4, ident=None)
    except OSError:
        log.event("startup_failed", key="DKBT_PORT")
        return 4
    server.run()
    return 0
