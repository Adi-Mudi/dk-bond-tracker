"""Runs the engine on a computer: python apps/backend/run_dev.py (settings: apps/backend/.env.example)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src.app import main

if __name__ == "__main__":
    sys.exit(main(ROOT / "db/on-device"))
