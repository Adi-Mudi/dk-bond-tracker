"""1,000 bought bonds: the list, the table and a save stay within one second, no website is asked, and no page reads a
table from end to end that it does not show (XC-4)."""

import re
import sqlite3
import time
from contextlib import closing

import pytest
from backend.src.features.portfolio.bond_schemas import held_page_body
from backend.src.features.portfolio.service import PortfolioService
from backend.src.features.sync.market import Market
from backend.src.shared.db import Database
from openings import openings
from portfolio_engine import GOAL, hold, isin_of, pay, portfolio
from portfolio_help import BOUGHT, plan, saved_as_planned
from speed_engine import OF_THE_BOND, copy_rows, rank, rows_of

BONDS, RUNS, LIMIT_S = 1_000, 100, 1.0
BOUGHT_ON = "2026-11-05"
GOALS = 100
ALL_BOUGHT = {
    "bond_position"
}  # every bought bond is shown or counted; SQLite starts at the position, one for each bond
SMALL = {"app_settings", "market_day"}  # one row, and one row for each kept trading day
PAGES = {
    "held_page": (None, "", ALL_BOUGHT),  # the list of getBonds, which app.py does not hand over yet
    "getCashflowMatrix": ("GET", "/portfolio/cashflow", ALL_BOUGHT),
    "getBondDetail": ("GET", "/bonds/{bond}/detail", set()),
    "getPayments": ("GET", "/bonds/{bond}/payments", set()),
    "getPlannedPayouts": ("GET", "/bonds/{watched}/planned-payouts?purchaseDate=2026-11-05&quantity=10", set()),
    "createPayment": ("POST", "/bonds/{bond}/payments", set()),
    "getGoals": ("GET", "/goals", {"goal"}),
    "getGoalDetail": ("GET", "/goals/{goal}", set()),
    "getPrefs": ("GET", "/prefs", set()),
}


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


@pytest.fixture(scope="module")
def filled(engine):
    """The 1,000 bonds belong to 100 goals, ten to each."""
    with closing(engine.phone.database.connect()) as conn:
        conn.execute("BEGIN")
        for number in range(GOALS):
            conn.execute(
                "INSERT INTO goal (id, goal_name, monthly_amount_minor, start_on, end_on, goal_status, created_at)"
                " VALUES (?, ?, 100000, '2026-01-01', '2030-12-31', 'active', 1)",
                (f"{GOAL[:21]}{number:05}", f"Example goal {number}"),
            )
        for number, bond in enumerate(engine.many):
            conn.execute("UPDATE bond_position SET goal_id = ? WHERE id = ?", (f"{GOAL[:21]}{number % GOALS:05}", bond))
        conn.execute("COMMIT")
    return engine


# How SQLite reads: the statements are taken from the running engine, not written here again. A read may go through a
# whole table only when the page shows that whole table; everything else has to be found by a key or an index.
def statements(monkeypatch, work):
    """Every read that the engine sends to the database while it works, with its values."""
    heard, connect = [], Database.connect

    def listening(*args, **kwargs):
        conn = connect(*args, **kwargs)
        conn.set_trace_callback(heard.append)
        return conn

    with monkeypatch.context() as patch:
        patch.setattr(Database, "connect", listening)
        work()
    return [one for one in heard if re.match(r"\s*(SELECT|WITH)\b", one)]


def whole_tables(conn, sql):
    """The tables that SQLite reads from the first row to the last; the names behind FROM and JOIN say which they are."""
    names = {short: table for table, short in re.findall(r"\b(?:FROM|JOIN)\s+(\w+)\s+(?:AS\s+)?(\w+)", sql)}
    steps = [row[3] for row in conn.execute(f"EXPLAIN QUERY PLAN {sql}")]
    scanned = [step.split()[1] for step in steps if step.startswith("SCAN") and "VIRTUAL TABLE" not in step]
    return {names.get(one, one) for one in scanned} - SMALL


def asked(engine, operation):
    method, path, _ = PAGES[operation]
    if operation == "held_page":
        database = engine.phone.database
        service = PortfolioService(database, lambda *_: None, Market(database), lambda *_: None)
        with database.read() as conn:
            assert len(service.held_page(conn, {"limit": BONDS}).rows) == BONDS
        return
    path = path.format(bond=engine.many[500], watched=engine.bond["finance"], goal=f"{GOAL[:21]}00007")
    if method == "GET":
        quietly(engine, path)
        return
    paid = {"amountMinor": engine.december.net_minor, "currency": "INR"}
    answer = engine.ask(operation, method, path, {"month": "2026-12", "amount": paid, "remarksChip": "onTime"})
    assert answer.status_code == 201, answer.json


@pytest.mark.parametrize("operation", PAGES)
def test_FEAT088_XC4_TC57_only_what_a_page_shows_whole_is_read_whole(filled, monkeypatch, operation):
    found = statements(monkeypatch, lambda: asked(filled, operation))
    assert found
    with closing(filled.phone.database.connect(read_only=True)) as conn:
        whole = {sql: whole_tables(conn, sql) for sql in found}
    assert {name for names in whole.values() for name in names} == PAGES[operation][2], whole


def test_FEAT088_XC4_TC57_a_missing_index_is_found(filled, monkeypatch):
    """Without the index of the goal the bonds of one goal are searched through all bonds."""
    found = statements(monkeypatch, lambda: asked(filled, "getGoalDetail"))
    with closing(filled.phone.database.connect()) as conn:
        conn.execute("BEGIN")
        conn.execute("DROP INDEX ix_bond_position_goal_id")
        assert "bond_position" in {name for sql in found for name in whole_tables(conn, sql)}
        conn.execute("ROLLBACK")
