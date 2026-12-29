"""The databases of the speed test on the phone: phone_data.py <folder>

It makes bonds-100.db and bonds-400.db with so many watched bonds, all invented, and one open alert in each. Only
watched bonds are inside, no bond that was only looked up: the engine would delete those when it starts a day later."""

import sys
import tempfile
from pathlib import Path

import speed_engine

SIZES = (100, 400)
ALERTS = 1


def make(folder, size):
    """The numbers of rows of the new file bonds-<size>.db."""
    speed_engine.SAVED = speed_engine.CACHED = size
    speed_engine.HELD, speed_engine.ALERTS = 0, ALERTS
    with tempfile.TemporaryDirectory(dir=folder) as work:
        rows = speed_engine.make(Path(work))
        (Path(work) / "bonds.db").replace(folder / f"bonds-{size}.db")
    assert (rows["bond_position"], rows["alert"], rows["holding"]) == (size, ALERTS, 0), rows
    return rows


if __name__ == "__main__":
    for number in SIZES:
        speed_engine.say(f"{number} bonds: {make(Path(sys.argv[1]).resolve(), number)}")
