"""The Move of a bond with 360 old payouts beside 1,000 held bonds: within one second, and no website (FEAT-033 XC-4)."""

import sqlite3
import time
from contextlib import closing

import pytest
from move_help import form, got, moving
from portfolio_engine import hold, isin_of, pay
from portfolio_help import BOUGHT, plan, saved_as_planned
from speed_engine import OF_THE_BOND, copy_rows, rank, rows_of

BONDS, MOVES, LIMIT_S = 1_000, 100, 1.0


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    """Each bond is a copy of Example Finance with a company of its own; the last 100 are still on the Watchlist."""
    with pytest.MonkeyPatch.context() as patch, moving(tmp_path_factory.mktemp("moves"), patch) as one:
        with closing(one.phone.database.connect()) as conn:
            conn.row_factory = sqlite3.Row
            pattern = rows_of(conn, isin_of("finance"))
            ids = {row["id"] for rows in pattern.values() for row in rows if "id" in row}
            november = saved_as_planned(plan("finance", "2026-11-05", 10)[0])
            held = BONDS - len(BOUGHT)
            conn.execute("BEGIN")
            rows = []
            for number in range(held + MOVES):
                copy_rows(conn, pattern, (*OF_THE_BOND, "bond_position", "watchlist_entry"), number, ids)
                rows.append(f"{pattern['bond_position'][0]['id'][:21]}{number:05}")
                if number < held:
                    hold(conn, rows[-1], "finance", "2026-11-05", 10)
                    pay(conn, rows[-1], november, 1, one.now_ms())
            conn.execute("COMMIT")
        one.watched = rows[held:]
        yield one


def test_FEAT033_TC80_100_moves_with_360_old_payouts_beside_1000_bonds(engine, monkeypatch):
    def trap(*_, **__):
        raise AssertionError("a website was asked")

    monkeypatch.setattr("backend.src.features.sync.gateways.client.Caller.get", trap)
    asked, took = {"purchaseDate": "1996-12-20", "quantity": "100"}, []
    for row in engine.watched:
        path = f"/bonds/{row}/planned-payouts"
        months = [one["month"] for one in engine.ask("getPlannedPayouts", "GET", path, query=asked).json["payouts"]]
        assert (len(months), months[0], months[-1]) == (360, "1997-01", "2026-12")
        body = form(day="1996-12-20", payouts=[got(month) for month in months])
        began = time.perf_counter()
        answer = engine.ask("moveBond", "POST", f"/bonds/{row}/move", body)
        took.append(time.perf_counter() - began)
        assert (answer.status_code, answer.json["payoutsDue"]) == (200, 0)
    assert engine.rows("SELECT count(*) FROM holding") == [(BONDS + MOVES,)]
    assert rank(took, 95) < LIMIT_S
