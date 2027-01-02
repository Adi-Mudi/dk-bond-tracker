"""Starts the real engine with the ten example bonds of the locked page (FEAT-033), for the tests of the app.

It is 30 Dec 2026, or the day in the file "today" of its folder. No website is asked: every one answers "not found"."""

import os
import sys
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT / "apps"),
    str(ROOT / "apps/backend/tests"),
    str(ROOT / "tools/db-changelog"),
]

import web_double
from backend.src import app
from backend.src.features.sync import storing
from portfolio_engine import at, examples
from portfolio_help import TODAY

if __name__ == "__main__":
    content, _ = examples()
    folder = Path(os.environ["DKBT_DATA_DIR"])
    (folder / "bonds.db").write_bytes(content)
    chosen = folder / "today"
    storing.now = lambda: at(chosen.read_text() if chosen.exists() else TODAY)
    app.build = partial(
        app.build,
        transport=web_double.MockTransport(lambda _: web_double.Response(404)),
    )
    sys.exit(app.main(ROOT / "db/on-device"))
