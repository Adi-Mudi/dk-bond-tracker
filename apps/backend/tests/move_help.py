"""The running engine whose Watchlist has the Portfolio, and the two taps of the owner: move a bond, link a goal (FEAT-033).

app.py hands the Portfolio over later, as an open step of docs/specs/FEAT-033.json; until then only these tests do it."""

import functools
import os
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path

import pytest
from backend.src.features.goals import repository as goals
from backend.src.features.portfolio.service import PortfolioService
from backend.src.features.watchlist import repository as watchlist
from backend.src.features.watchlist.service import WatchlistService
from backend.src.shared.db import Database
from goals_help import in_ms
from portfolio_engine import GOAL, at, isin_of, portfolio
from portfolio_help import TODAY
from stored import OWNER
from watchlist_help import running, tap

DUE = [f"2026-{month:02}" for month in range(1, 13)]
WRITTEN = (*OWNER, "change_log", "saved_answer")
SECOND = tap(42)  # the key of the save at the second broker
PRIVATE = "Grip Secret Broker"


def money(amount):
    return {"amountMinor": round(amount * 100), "currency": "INR"}


def got(month, amount=712.50, kind="interestAfterTds", tds_on=True):
    return {"month": month, "amount": money(amount), "paymentType": kind, "tdsApplied": tds_on}


def form(quantity=100, amount=100_000, day="2026-01-10", **more):
    return {"target": "holding", "quantity": quantity, "amount": money(amount), "executionDate": day, **more}


TWELVE = [got(month) for month in DUE]


def with_the_portfolio(database, look_up, rounds, market):
    bought = PortfolioService(database, look_up, market, watchlist.log)
    return WatchlistService(database, look_up, rounds, market, bought)


@functools.cache
def second_broker():
    """The bytes of the ten example bonds with Example Finance at a second broker, made once by the engine's own code."""
    with tempfile.TemporaryDirectory() as folder, pytest.MonkeyPatch.context() as patch:
        patch.setattr("backend.src.features.sync.market.Market.start", lambda *_: None)
        patch.setattr("backend.src.app.WatchlistService", with_the_portfolio)
        with portfolio(Path(folder), patch) as engine:
            changed = engine.change(engine.bond["finance"], broker="Grip")
            assert changed.status_code == 200, changed.json
            second = engine.save(isin_of("finance"), broker="Zerodha-Kite", key=SECOND)
            assert second.status_code == 201, second.json
            with closing(engine.phone.database.connect()) as conn:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            rows = engine.bond | {"finance at Zerodha-Kite": second.json["id"]}
        return Path(folder, "bonds.db").read_bytes(), rows


@contextmanager
def moving(folder, monkeypatch):
    """Ten example bonds, five of them held, and Example Finance at a second broker: six entries on the Watchlist."""
    monkeypatch.setattr("backend.src.app.WatchlistService", with_the_portfolio)
    content, rows = second_broker()
    (folder / "bonds.db").write_bytes(content)
    with running(folder, monkeypatch) as engine:
        engine.phone.now = at(TODAY)
        engine.bond = dict(rows)
        yield engine


def move(engine, name, key=None, headers=None, **more):
    path = f"/bonds/{engine.bond.get(name, name)}/move"
    return engine.ask("moveBond", "POST", path, form(**more), key=key, headers=headers)


def link(engine, name, goal, key=None, headers=None):
    path = f"/bonds/{engine.bond.get(name, name)}/goal"
    return engine.ask("linkGoal", "POST", path, {"goalId": goal}, key=key, headers=headers)


def a_new_goal(engine, sign, rupees=25_000, status="active", **more):
    """Another goal, from July 2026 to October 2028 when nothing else is said."""
    values = {"id": sign * 26, "goal_name": f"Goal {sign}", "start_on": "2026-07-01", "end_on": "2028-10-31"}
    values |= {"monthly_amount_minor": rupees * 100, "note": None, "goal_status": status} | more
    with engine.phone.database.write() as conn:
        goals.add(conn, values, in_ms("2026-07-01"))
    return values["id"]


def link_before(engine, name, goal):
    """A link that stands there from an earlier day."""
    engine.phone.run("UPDATE bond_position SET goal_id = ? WHERE id = ?", goal, engine.bond[name])


def saved_so_far(engine, goal=GOAL):
    found = engine.ask("getGoalDetail", "GET", f"/goals/{goal}").json
    return found.get("goal", found)["savedAmount"]["amountMinor"] / 100


def stored(engine):
    return engine.phone.content(*WRITTEN)


def logged(engine, name):
    return engine.rows(
        "SELECT action_code, changed_field, old_value, new_value FROM change_log WHERE bond_position_id = ?"
        " ORDER BY rowid",
        engine.bond[name],
    )


def refused(engine, answer, status, *fields, before):
    """The answer names these fields, and nothing was stored."""
    assert answer.status_code == status, answer.json
    assert [one["field"] for one in answer.json.get("errors", [])] == list(fields)
    assert stored(engine) == before
    return answer.json


def stopped_at(place, ask):
    """The engine ends without a word before its statement with this number; answers whether it came that far."""
    child = os.fork()
    if child == 0:  # no line of this copy reaches the tests again
        try:
            opened, left = Database.connect, [place]

            def count(_):
                left[0] -= 1
                if left[0] < 0:
                    os._exit(7)

            def connect(self, *args, **more):
                conn = opened(self, *args, **more)
                conn.set_trace_callback(count)
                return conn

            Database.connect = connect
            ask()
        finally:
            os._exit(0)
    return os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) == 7


def after_each_stop(engine, ask, look):
    """What a new start finds after a stop before every single statement; the last one was not stopped."""
    file, found = engine.folder / "bonds.db", []
    engine.phone.database.empty_log()
    content = file.read_bytes()
    while True:
        for old in engine.folder.glob("bonds.db*"):
            old.unlink()
        file.write_bytes(content)
        stopped = stopped_at(len(found), ask)
        engine.start()
        found.append(look())
        if not stopped:
            return found
