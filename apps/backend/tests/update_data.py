"""The bonds of the update test: saved in the older app through its own engine, compared after the update.

update_data.py fill <port>                     saves the bonds; the nonce of the engine comes in DKBT_NONCE
update_data.py lower <port>                    a website lowers a rating, which raises an alert
update_data.py compare <before> <after> <copy> every row and value of the older database must still be there
"""

import http.client
import json
import os
import sqlite3
import sys
import time
import uuid
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import Any

Ask = Callable[[str, str, dict[str, Any] | None], Any]

LOWERED = "INE000X07011"
OWN_COUPON = {
    "company": None,
    "rating": None,
    "agency": None,
    "unrated": False,
    "couponPercent": 10.5,
    "faceValue": None,
    "payoutCycle": None,
    "issuerType": None,
    "listingStatus": None,
    "maturityDate": None,
    "noEndDate": False,
    "creditDay": None,
    "secured": None,
}
SAVED: list[dict[str, Any]] = [
    {"isin": LOWERED, "expectedYieldPercent": 9.65, "broker": "GoldenPi"},
    {"isin": LOWERED, "expectedYieldPercent": 9.75, "broker": "Grip"},
    {
        "isin": "INE000Z07016",
        "expectedYieldPercent": 8.9,
        "broker": "Zerodha",
        "qty": 3,
        "amount": {"amountMinor": 30_000_000, "currency": "INR"},
        "sourceNote": "first line\nsecond line",
        "ownValues": OWN_COUPON,
    },
]
OF_THE_OWNER = ("watchlist_entry", "bond_position", "bond_instrument", "alert")  # an update adds no row here
START_S = 120


def engine(port: str) -> Ask:
    def ask(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        headers = {
            "X-DKBT-Nonce": os.environ["DKBT_NONCE"],
            "Idempotency-Key": str(uuid.uuid4()),
        }
        data = None
        if body is not None:
            data, headers["Content-Type"] = (
                json.dumps(body).encode(),
                "application/json",
            )
        with closing(http.client.HTTPConnection("127.0.0.1", int(port), timeout=60)) as line:
            line.request(method, path, data, headers)
            answer = line.getresponse()
            said = answer.read()
        if answer.status >= 400:
            raise ValueError(f"{method} {path}: {answer.status} {said.decode()}")
        return json.loads(said)

    return ask


def wait(ask: Ask) -> None:
    end = time.monotonic() + START_S
    while True:
        try:
            ask("GET", "/bonds?view=watching", None)
            return
        except (OSError, http.client.HTTPException):
            if time.monotonic() > end:
                raise
            time.sleep(1)


def fill(ask: Ask) -> None:
    for bond in SAVED:
        found = ask("GET", f"/watch/lookup?isin={bond['isin']}", None)
        if found["state"] != "found":
            raise ValueError(f"{bond['isin']}: {found['state']}")
        ask("POST", "/bonds", {"watchState": "watching", **bond})


def lower(ask: Ask) -> None:
    ask("GET", f"/watch/lookup?isin={LOWERED}", None)
    if not ask("GET", "/alerts", None)["items"]:
        raise ValueError("the lower rating raised no alert")


def rows(conn: sqlite3.Connection, table: str, columns: list[str]) -> Counter[tuple[Any, ...]]:
    names = ", ".join(f'"{name}"' for name in columns)
    return Counter(conn.execute(f'SELECT {names} FROM "{table}"'))  # noqa: S608 - names of our own tables


def tables(conn: sqlite3.Connection) -> dict[str, list[str]]:
    kept = "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    return {name: [row[1] for row in conn.execute(f'PRAGMA table_info("{name}")')] for (name,) in conn.execute(kept)}


def version(conn: sqlite3.Connection) -> int:
    return int(conn.execute("PRAGMA user_version").fetchone()[0])


def lost(old: sqlite3.Connection, new: sqlite3.Connection) -> list[str]:
    """What the older file holds and the newer one does not; the values stay out of the message."""
    found, there = [], tables(new)
    for table, columns in tables(old).items():
        gone = [name for name in columns if name not in there.get(table, [])]
        if gone:
            found.append(f"{table}: no longer there: {', '.join(gone)}")
            continue
        before, after = rows(old, table, columns), rows(new, table, columns)
        if missing := before - after:
            found.append(f"{table}: {missing.total()} of {before.total()} rows are gone or changed")
        if table in OF_THE_OWNER and after.total() > before.total():
            found.append(f"{table}: {after.total() - before.total()} rows more than before")
    return found


def compare(before: Path, after: Path, copy: Path) -> list[str]:
    with (
        closing(sqlite3.connect(before)) as old,
        closing(sqlite3.connect(after)) as new,
    ):
        there = tables(old)
        found = [
            f"{name}: nothing in it before the update" for name in OF_THE_OWNER if not rows(old, name, there[name])
        ]
        if version(new) <= version(old):
            found.append(f"the database stayed at version {version(old)}")
        if (said := new.execute("PRAGMA integrity_check").fetchone()[0]) != "ok":
            found.append(f"the new file is damaged: {said}")
        found += lost(old, new)
        with closing(sqlite3.connect(copy)) as kept:
            found += [f"safety copy, {one}" for one in lost(old, kept)]
        say(f"database version {version(old)} -> {version(new)}, {len(there)} tables compared")
    return found


def say(text: str) -> None:
    sys.stdout.write(f"{text}\n")


def main(words: list[str]) -> int:
    if len(words) == 2 and words[0] in ("fill", "lower"):
        ask = engine(words[1])
        wait(ask)
        (fill if words[0] == "fill" else lower)(ask)
        return 0
    if len(words) == 4 and words[0] == "compare":
        found = compare(*(Path(one) for one in words[1:]))
        say("\n".join(found) or "every row and value is still there")
        return 1 if found else 0
    say(__doc__ or "")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
