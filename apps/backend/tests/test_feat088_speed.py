"""1,000 bought bonds: the list, the table and a save stay within one second, and no website is asked (XC-4)."""

import sqlite3
import time
from contextlib import closing

import pytest
from backend.src.features.portfolio.bond_schemas import held_page_body
from backend.src.features.portfolio.service import PortfolioService
from backend.src.features.sync.market import Market
from openings import openings
from portfolio_engine import hold, isin_of, pay, portfolio
from portfolio_help import BOUGHT, plan, saved_as_planned
from speed_engine import OF_THE_BOND, copy_rows, rank, rows_of

BONDS, RUNS, LIMIT_S = 1_000, 100, 1.0
BOUGHT_ON = "2026-11-05"


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    """Each bond is a copy of Example Finance: monthly payouts, November is saved, December is due."""
    with pytest.MonkeyPatch.context() as patch, portfolio(tmp_path_factory.mktemp("many"), patch) as one:
        with closing(one.phone.database.connect()) as conn:
            conn.row_factory = sqlite3.Row
            pattern = rows_of(conn, isin_of("finance"))
            ids = {row["id"] for rows in pattern.values() for row in rows if "id" in row}
            november, one.december = plan("finance", BOUGHT_ON, 10)[:2]
            conn.execute("BEGIN")
            one.many = []
            for number in range(BONDS - len(BOUGHT)):
                copy_rows(conn, pattern, (*OF_THE_BOND, "bond_position", "watchlist_entry"), number, ids)
                one.many.append(f"{pattern['bond_position'][0]['id'][:21]}{number:05}")
                hold(conn, one.many[-1], "finance", BOUGHT_ON, 10)
                pay(conn, one.many[-1], saved_as_planned(november), 1, one.now_ms())
            conn.execute("COMMIT")
        yield one


@pytest.fixture(autouse=True)
def no_website(engine, monkeypatch):
    def trap(*_, **__):
        raise AssertionError("a website was asked")

    monkeypatch.setattr("backend.src.features.sync.gateways.client.Caller.get", trap)


def times(work):
    found = []
    for number in range(RUNS):
        began = time.perf_counter()
        work(number)
        found.append(time.perf_counter() - began)
    return found


def quietly(engine, path):
    """Without the check of the shape: comparing 1,000 rows with the schema is no time of the engine."""
    answer = engine.app.test_client().get(path, headers=engine.nonce)
    assert answer.status_code == 200
    return answer.json


def test_FEAT088_TC57_the_list_of_1000_bonds(engine):
    database = engine.phone.database
    service = PortfolioService(database, lambda *_: None, Market(database), lambda *_: None)

    def work():
        with database.read() as conn:
            page = service.held_page(conn, {"limit": 1000})
        return held_page_body(page, "monthsLeft", {})["items"]

    def check(items):
        assert len(items) == BONDS

    assert rank(openings(work, check), 95) < LIMIT_S


def test_FEAT095_TC16_the_table_of_1000_bonds(engine):
    def check(table):
        assert len(table["rows"]) == BONDS

    assert rank(openings(lambda: quietly(engine, "/portfolio/cashflow"), check), 95) < LIMIT_S


def test_FEAT098_TC35_100_payments_beside_1000_bonds(engine):
    body = {
        "month": "2026-12",
        "amount": {"amountMinor": engine.december.net_minor, "currency": "INR"},
        "remarksChip": "onTime",
    }

    def work(number):
        row = engine.many[number]
        quietly(engine, f"/bonds/{row}/detail")
        assert engine.ask("createPayment", "POST", f"/bonds/{row}/payments", body).status_code == 201

    assert rank(times(work), 95) < LIMIT_S
