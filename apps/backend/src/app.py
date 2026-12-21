"""Start of the engine in the order of design D8-3: settings, log, database, nonce, then the port."""
import os
import sys
import time
from pathlib import Path

import migrate
from flask import Flask

from backend.src.shared import logging as log
from backend.src.shared.config import BIND_HOST, ConfigError, Settings
from backend.src.shared.db import Database
from backend.src.shared.health import add_health
from backend.src.shared.http import create_app
from backend.src.shared.http.nonce import write_nonce


def build(settings: Settings, changelog: Path) -> Flask:
    """The one place where the parts are put together."""
    started = time.monotonic()
    database = Database(settings.data_dir / "bonds.db", changelog)
    database.prepare()
    log.event("INFO", "engine_started", buildType=settings.build, schemaVersion=database.schema_version, durationMs=round((time.monotonic() - started) * 1000))
    app = create_app(write_nonce(settings.data_dir))
    add_health(app, database.failed_check)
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
    from waitress import serve

    try:
        settings = Settings.from_env()
    except ConfigError as e:
        print(f'{{"level": "CRITICAL", "event": "startup_failed", "key": "{e.key}"}}', file=sys.stderr)
        return 2
    log.start(settings.data_dir, settings.log_level)
    try:
        app = build(settings, changelog)
    except (migrate.MigrationError, OSError) as e:
        log.event("CRITICAL", "db_open_failed", **log.error_fields(e))
        return 3
    serve(app, host=BIND_HOST, port=settings.port, threads=4, ident=None)
    return 0
