"""Start of the engine in the order of design D8-3: settings, log, database (with the first start of FEAT-236), nonce,
certificate, then the port, and last the file that tells the app which port it is (ADR-0073)."""

import json
import os
import sys
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from errno import EDQUOT, ENOSPC
from pathlib import Path
from typing import TYPE_CHECKING

import migrate

from backend.src.features.alerts.service import AlertsService
from backend.src.features.goals.service import GoalsService
from backend.src.features.maintenance import service as maintenance
from backend.src.features.portfolio.service import PortfolioService
from backend.src.features.settings.service import SettingsService
from backend.src.features.sync import storing
from backend.src.features.sync.market import Market
from backend.src.features.sync.round import SyncRound
from backend.src.features.watchlist import repository as watchlist_store
from backend.src.features.watchlist.service import WatchlistService
from backend.src.shared import jobs
from backend.src.shared import logging as log
from backend.src.shared.config import ConfigError, Serving, Settings
from backend.src.shared.db import Database, StorageFull

if TYPE_CHECKING:
    from backend.src.features.sync.rules import BondFacts
    from backend.src.features.sync.service import SyncService
    from backend.src.shared import web_client
    from backend.src.shared.web import Flask


class Websites:
    def __init__(self, database: Database, transport: "web_client.BaseTransport | None") -> None:
        self._database = database
        self._transport = transport
        self._guard = threading.Lock()
        self._sync: SyncService | None = None

    def look_up(
        self, isin: str, trigger: str = "isinEntry", turn: Callable[[], None] = jobs.nothing
    ) -> "BondFacts | None":
        with self._guard:
            if self._sync is None:
                self._sync = self._load()
        return self._sync.look_up(isin, trigger, turn)

    def _load(self) -> "SyncService":
        from backend.src.features.sync.gateways import load_engines
        from backend.src.features.sync.gateways.client import Caller
        from backend.src.features.sync.service import SyncService

        caller = Caller(self._transport, storing.repeats_left(self._database))
        return SyncService(load_engines().ready, caller, storing.FetchStore(self._database))


def build_facts(folder: Path) -> dict[str, str]:
    """appVersion, buildCommit and buildTime, written next to main.py by config/scripts/build_android.sh."""
    file = folder / "build_info.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}


def make_ready(database: Database) -> None:
    maintenance.first_start(database)  # the old-app import, the migrations, the starting rows (FEAT-236)
    storing.clean_up(database, storing.now())  # the bonds only looked up (FEAT-237 XC-14)
    jobs.clean_up(database)


def build(settings: Settings, changelog: Path, transport: "web_client.BaseTransport | None" = None) -> "Flask":
    """The one place where the parts are put together.

    The check of a large bond file takes as long as loading the libraries, and SQLite leaves Python free meanwhile: so both
    run side by side (NFR-PERF-004). The key is made and the port opens only after the file is good, as D8-3 says."""
    database = Database(settings.data_dir / "bonds.db", changelog)
    with ThreadPoolExecutor(1, "bond-file") as beside:
        checked = beside.submit(make_ready, database)
        from backend.src.features.alerts.controller import add_alerts
        from backend.src.features.goals.controller import add_goals
        from backend.src.features.portfolio.controller import add_portfolio
        from backend.src.features.settings.controller import add_settings
        from backend.src.features.sync.controller import add_sync
        from backend.src.features.watchlist.controller import add_watchlist
        from backend.src.shared import web_server  # noqa: F401 - loaded here, used by run
        from backend.src.shared.health import add_health
        from backend.src.shared.http import create_app
        from backend.src.shared.http.nonce import write_nonce
        from backend.src.shared.http.writes import Replays

        checked.result()  # a bond file that is not good ends the start here, with its own error
    log.event(
        "engine_started",
        buildType=settings.build,
        schemaVersion=database.schema_version,
        **build_facts(changelog.parent),
    )
    app = create_app(write_nonce(settings.data_dir))
    add_health(app, database.failed_check)
    websites, replays = Websites(database, transport), Replays(database)
    market = Market(database, transport)
    rounds = SyncRound(database, websites.look_up, market)
    add_sync(app, rounds)
    portfolio = PortfolioService(database, websites.look_up, market, watchlist_store.log)
    add_watchlist(app, WatchlistService(database, websites.look_up, rounds, market, portfolio), replays)
    add_portfolio(app, portfolio, replays)
    add_alerts(app, AlertsService(database), replays)
    add_goals(app, GoalsService(database, storing.now), replays)
    add_settings(app, SettingsService(database, settings.boot_count), replays)
    return app


def main(changelog: Path) -> int:
    """Runs the engine until it stops. DKBT_DATA_DIR/run/stopped then tells the app that a new start is safe,
    and run/storage_full that the phone has too little free space for the upgrade or the files of the start."""
    signs = ["stopped"]
    try:
        return run(changelog)
    except StorageFull:
        signs = ["storage_full", "stopped"]
        return 3
    finally:
        folder = Path(os.environ.get("DKBT_DATA_DIR") or "/nonexistent")
        if folder.is_dir() and os.access(folder, os.W_OK):
            (folder / "run").mkdir(mode=0o700, exist_ok=True)
            for sign in signs:  # empty files: a full phone still takes them
                (folder / "run" / sign).touch(mode=0o600)
            (folder / "run/identity").unlink(missing_ok=True)  # the key of an engine that ended before it read it


def tell_full(error: BaseException) -> None:
    """A phone without free space is told as that, whichever file it met first; every other error is left alone."""
    if isinstance(error, StorageFull) or (isinstance(error, OSError) and error.errno in (ENOSPC, EDQUOT)):
        raise StorageFull from error


def run(changelog: Path) -> int:
    try:
        settings = Settings.from_env()
    except ConfigError as e:
        line = f'{{"level": "CRITICAL", "event": "startup_failed", "key": "{e.key}"}}'
        print(line, file=sys.stderr)  # noqa: T201 - the log cannot start yet
        return 2
    log.start(settings.data_dir, settings.log_level)
    try:
        app = build(settings, changelog)
    except (StorageFull, migrate.MigrationError, OSError, *maintenance.START_ERRORS) as e:
        log.event("db_open_failed", excType=type(e).__name__)
        tell_full(e)
        return 3
    from backend.src.shared.http.identity import read_identity, wait_for_identity
    from backend.src.shared.http.nonce import write_port
    from backend.src.shared.http.unread import refused_by_the_server
    from backend.src.shared.web_server import create_server

    wait_for_identity(settings.data_dir)
    try:
        lock = read_identity(settings.data_dir)
    except OSError as e:  # also a file that holds no certificate
        log.event("startup_failed", key="run/identity", excType=type(e).__name__)
        return 4
    try:
        server = create_server(app, refused_by_the_server, settings.port, Serving(), lock)
    except OSError:
        log.event("startup_failed", key="DKBT_PORT")
        return 4
    try:
        write_port(settings.data_dir, server.effective_port)
    except OSError as e:  # nobody would find this engine, so its port is closed again
        server.give_up()
        log.event("startup_failed", key="run/port", excType=type(e).__name__)
        tell_full(e)
        return 4
    server.run()
    return 0
