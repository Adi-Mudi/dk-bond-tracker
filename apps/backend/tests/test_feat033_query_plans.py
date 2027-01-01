"""How SQLite reads for the pages of the Portfolio and the Goals, with 1,000 bought bonds (FEAT-088 XC-4).

The statements are taken from the running engine, not written here again. A read may go through a whole table only when
the page shows that whole table; everything else has to be found by a key or an index."""

import re
from contextlib import closing

import pytest
from backend.src.features.portfolio.service import PortfolioService
from backend.src.features.sync.market import Market
from backend.src.shared.db import Database
from portfolio_engine import GOAL
from test_feat088_speed import BONDS, engine, no_website, quietly  # noqa: F401 - the 1,000 bonds of the speed test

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
def filled(engine):  # noqa: F811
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


def asked(engine, operation):  # noqa: F811
    method, path, _ = PAGES[operation]
    if operation == "held_page":
        database = engine.phone.database
        service = PortfolioService(database, lambda *_: None, Market(database), lambda *_: None)
        with database.read() as conn:
            assert len(service.held_page(conn, {"limit": BONDS}).rows) == BONDS
        return
    path = path.format(bond=engine.many[7], watched=engine.bond["finance"], goal=f"{GOAL[:21]}00007")
    if method == "GET":
        quietly(engine, path)
        return
    paid = {"amountMinor": engine.december.net_minor, "currency": "INR"}
    answer = engine.ask(operation, method, path, {"month": "2026-12", "amount": paid, "remarksChip": "onTime"})
    assert answer.status_code == 201, answer.json


@pytest.mark.parametrize("operation", PAGES)
def test_FEAT088_XC4_only_what_a_page_shows_whole_is_read_whole(filled, monkeypatch, operation):
    found = statements(monkeypatch, lambda: asked(filled, operation))
    assert found
    with closing(filled.phone.database.connect(read_only=True)) as conn:
        whole = {sql: whole_tables(conn, sql) for sql in found}
    assert {name for names in whole.values() for name in names} == PAGES[operation][2], whole


def test_FEAT088_XC4_a_missing_index_is_found(filled, monkeypatch):
    """Without the index of the goal the bonds of one goal are searched through all bonds."""
    found = statements(monkeypatch, lambda: asked(filled, "getGoalDetail"))
    with closing(filled.phone.database.connect()) as conn:
        conn.execute("BEGIN")
        conn.execute("DROP INDEX ix_bond_position_goal_id")
        assert "bond_position" in {name for sql in found for name in whole_tables(conn, sql)}
        conn.execute("ROLLBACK")
