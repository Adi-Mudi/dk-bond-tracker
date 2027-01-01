"""Starts the engine of engine_with_example_bonds.py with the Portfolio in the hands of the Watchlist, for the tests of Move to Portfolio.

app.py does that later, as an open step of docs/specs/FEAT-033.json; until then only the tests do."""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "apps/backend/tests"), str(ROOT / "tools/db-changelog")]

from backend.src import app
from move_help import with_the_portfolio

if __name__ == "__main__":
    app.WatchlistService = with_the_portfolio
    runpy.run_path(str(Path(__file__).with_name("engine_with_example_bonds.py")), run_name="__main__")
