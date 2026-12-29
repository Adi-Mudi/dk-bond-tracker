"""MaintenanceService.first_start: the start-up door of FEAT-236 (contract: layer_contract first_start, CR-API-18).

Runs at every start, before the nonce and the port (spec §5): the old-app import when the old file is there, the
migrations, the starting rows that are still missing, then one job_finished log event with counts only."""

import datetime as dt
import time
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import Any

from backend.src.features.maintenance import legacy_import, repository, safety_copy
from backend.src.shared import logging as log
from backend.src.shared.db import Database
from backend.src.shared.ids import new_id

IMPORTED = (
    "issuer_company",
    "bond_instrument",
    "goal",
    "bond_position",
    "watchlist_entry",
    "holding",
    "monthly_payment",
    "alert",
)
# with migrate.MigrationError and OSError: the engine stops and the app shows the fault screen
START_ERRORS = legacy_import.START_ERRORS


def first_start(database: Database, clock: Callable[[], dt.datetime] | None = None) -> dict[str, int]:
    """Brings the database file up to date and returns the counts of the job_finished event."""
    began = time.monotonic()
    now = (clock or (lambda: dt.datetime.now(dt.UTC)))()
    now_ms = int(now.timestamp() * 1000)

    def make(path: Path) -> Any:
        fresh = Database(path, database.changelog)
        fresh.prepare()
        return fresh.connect()

    left = legacy_import.run(database.file.parent, make, now.date(), now_ms)
    counts: dict[str, int] = {}
    if left is not None:
        with closing(database.connect()) as conn:
            counts = repository.table_counts(conn, IMPORTED)
        counts["notBroughtOver"] = sum(1 for kind, _, _ in left if kind in ("bond", "goal"))
    database.prepare()
    counts.update(starting_rows(database, now_ms))
    safety_copy.clear(database, now_ms)
    log.event(
        "job_finished",
        jobId=new_id(now_ms),
        jobType="firstStart",
        durationMs=int((time.monotonic() - began) * 1000),
        counts=counts,
    )
    return counts


def starting_rows(database: Database, now_ms: int) -> dict[str, int]:
    """FR-001, FR-002: the 17 Data Sources, one App Settings row and one Update Check row, each only when missing."""
    seed = repository.data_source_seed(database.changelog)
    with closing(database.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            written = {
                "data_source": repository.add_data_sources(conn, seed),
                "app_settings": repository.add_app_settings(conn, new_id(now_ms), new_id(now_ms)),
                "update_check": repository.add_update_check(conn, new_id(now_ms)),
            }
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
    return written
