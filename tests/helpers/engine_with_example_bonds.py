"""Starts the real engine on 30 Dec 2026 with the ten example bonds of the locked page (FEAT-033), for the tests of the app.
No website is asked: every one of them answers "not found"."""

import os
import sys
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "apps/backend/tests"), str(ROOT / "tools/db-changelog")]

import web_double
from backend.src import app
from backend.src.features.sync import storing
from portfolio_engine import at, examples
from portfolio_help import TODAY

if __name__ == "__main__":
    content, _ = examples()
    Path(os.environ["DKBT_DATA_DIR"], "bonds.db").write_bytes(content)
    storing.now = lambda: at(TODAY)
    app.build = partial(app.build, transport=web_double.MockTransport(lambda _: web_double.Response(404)))
    sys.exit(app.main(ROOT / "db/on-device"))
