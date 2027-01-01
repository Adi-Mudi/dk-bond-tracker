"""A goal, a bought bond and its payments in the database of an older app, for the update test on an emulator.

No older app could store them by itself, so they are written into the file of the stopped app, by the way of the
app: a watched entry that is bought, under the rules (triggers) of that database.

bought_data.py add <db>               a goal with one bought bond, two saved payments and one that is due
bought_data.py same <before> <after>  each of these rows, and each payment of the newer app, is still the same
"""

import datetime as dt
import sqlite3
import sys
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import Any

from update_data import lost, rows, say, tables

LIKE = "INE000Z07016"  # the bond of update_data.py whose facts the bought one takes
ISIN, COMPANY = "INE000V07015", "EXAMPLE ROADS LIMITED"
GOAL = "Goal of the older app"
INVESTED = 9_000_000
NET, TDS = 4_518_000, 502_000  # 10.04 percent a year of one bond of 10 lakh rupees, for half a year
INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))
OF_THE_PAGES = ("goal", "holding", "monthly_payment")


def add_row(conn: sqlite3.Connection, table: str, values: dict[str, Any]) -> None:
    names, signs = ", ".join(values), ", ".join("?" * len(values))
    conn.execute(f"INSERT INTO {table} ({names}) VALUES ({signs})", [*values.values()])  # noqa: S608 - our own names


def copied(conn: sqlite3.Connection, table: str, where: str, value: str, **changed: Any) -> str:
    """A new row like another one; its number. A column that the database works out is not among the names."""
    names = tables(conn)[table]
    found = conn.execute(f"SELECT {', '.join(names)} FROM {table} WHERE {where} = ?", (value,))  # noqa: S608
    row = dict(zip(names, found.fetchone(), strict=True)) | changed
    add_row(conn, table, row)
    return str(row["id"])


def months_back(end: dt.date, today: dt.date) -> Iterator[dt.date]:
    """The first days of the payout months before this month, the newest first; the bond pays twice a year."""
    index = end.year * 12 + end.month - 1
    while True:
        index -= 6
        month = dt.date(index // 12, index % 12 + 1, 1)
        if month < today.replace(day=1):
            yield month


def add(file: Path, today: dt.date) -> None:
    with closing(sqlite3.connect(file)) as conn, conn:
        conn.execute("PRAGMA foreign_keys = ON")
        bond, end, credit = conn.execute(
            "SELECT id, maturity_on, credit_day FROM bond_instrument WHERE isin = ?", (LIKE,)
        ).fetchone()
        back = months_back(dt.date.fromisoformat(end), today)
        due, second, first = (next(back) for _ in range(3))
        start = (first - dt.timedelta(days=1)).replace(day=1)
        goal = "G" * 26
        add_row(
            conn,
            "goal",
            {
                "id": goal,
                "goal_name": GOAL,
                "monthly_amount_minor": 500_000,
                "start_on": str(start),
                "end_on": str(dt.date(today.year + 2, 12, 31)),
                "goal_status": "active",
            },
        )
        key = "K" * 26
        add_row(conn, "issuer_company", {"id": key, "issuer_code": ISIN[3:7], "company_name": COMPANY})
        new = copied(
            conn,
            "bond_instrument",
            "id",
            bond,
            id="B" * 26,
            isin=ISIN,
            issuer_company_id=key,
            bond_name=f"{COMPANY} 10.04 BD",
        )
        position = copied(
            conn,
            "bond_position",
            "bond_instrument_id",
            bond,
            id="P" * 26,
            bond_instrument_id=new,
            goal_id=goal,
            own_values=None,
        )
        add_row(conn, "watchlist_entry", {"bond_position_id": position})
        holding = {"bond_position_id": position, "broker_ref": "Zerodha", "purchase_on": str(start)}
        add_row(conn, "holding", holding | {"quantity": 1, "invested_minor": INVESTED})
        for cycle, month in enumerate((first, second), 1):
            paid = {"id": f"M{cycle:025d}", "holding_id": position, "payout_month": f"{month:%Y-%m}"}
            paid |= {
                "cycle_number": cycle,
                "payment_type": "interestAfterTds",
                "credit_on": str(month.replace(day=credit)),
            }
            paid |= {"received_minor": NET, "tds_minor": TDS, "principal_minor": 0, "remarks_chip": "onTime"}
            add_row(conn, "monthly_payment", paid | {"recorded_at": 1})
        say(f"bought on {start}, paid in {first:%Y-%m} and {second:%Y-%m}, due since {due:%Y-%m}")


def same(before: Path, after: Path) -> list[str]:
    with closing(sqlite3.connect(before)) as old, closing(sqlite3.connect(after)) as new:
        there = tables(old)
        found = [f"{name}: nothing in it before" for name in OF_THE_PAGES if not rows(old, name, there[name])]
        for name in [one for one in OF_THE_PAGES if one in tables(new)]:
            if more := (rows(new, name, there[name]) - rows(old, name, there[name])).total():
                found.append(f"{name}: {more} rows are new or changed")
        return found + lost(old, new)


def main(words: list[str]) -> int:
    if len(words) == 2 and words[0] == "add":
        add(Path(words[1]), dt.datetime.now(INDIA).date())
        return 0
    if len(words) == 3 and words[0] == "same":
        found = same(Path(words[1]), Path(words[2]))
        say("\n".join(found) or "every goal, bought bond and payment is still the same")
        return 1 if found else 0
    say(__doc__ or "")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
