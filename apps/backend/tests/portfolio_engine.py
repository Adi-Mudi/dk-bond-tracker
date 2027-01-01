"""The running engine with the ten example bonds of the locked page on a real SQLite file (FEAT-033).

The five held ones are bought and paid as on the page, the five others are on the Watchlist. All names are invented."""

import datetime as dt
import functools
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path

import pytest
from backend.src.features.portfolio import repository
from backend.src.shared.ids import new_id
from portfolio_help import BOUGHT, FACTS, TODAY, d, payments
from stored import INDIA, rated, whole_bond
from watchlist_help import running

NAMES = list(FACTS)
GOAL = "G" * 26
BROKERS = {"housing": "Zerodha-Kite", "cement": "Grip"}
REFS = {"roads": "1208160012345678"}


def isin_of(name):
    from watchlist_help import isin_of

    return isin_of(f"EX{NAMES.index(name):02}")


def company_of(name):
    return f"Example {name.title()} Limited"


def at(day):
    return dt.datetime.combine(d(day) if isinstance(day, str) else day, dt.time(12), INDIA)


def website(name, *ratings):
    one = FACTS[name]
    fixed = {
        field: getattr(one, field)
        for field in ("coupon_percent", "face_value_minor", "payout_cycle", "maturity_on", "credit_day", "start_on")
    }
    endless = one.maturity_on is None or None
    known = ratings or (rated("AA", "crisil", d("2025-12-01")),)
    return whole_bond("nse", *known, isin=isin_of(name), company=company_of(name), no_end_date=endless, **fixed)


def hold(conn, row, name, bought=None, quantity=None):
    """What moveBond will do; that part of the engine is built after this one."""
    bought, quantity = (bought, quantity) if bought else BOUGHT[name][:2]
    invested = quantity * FACTS[name].face_value_minor
    values = {"bond_position_id": row, "purchase_on": bought, "quantity": quantity, "invested_minor": invested}
    repository.add_holding(conn, values | {"broker_ref": REFS.get(name)})


def pay(conn, row, one, number, now_ms):
    """A payment of portfolio_help as the engine stores it."""
    day = one.paid_on.isoformat()
    values = {"payment_type": one.kind, "received_minor": one.received_minor, "tds_minor": one.tds_minor}
    values |= {"principal_minor": one.principal_minor, "credit_on": day, "remarks_chip": "onTime"}
    values |= {"id": new_id(now_ms), "holding_id": row, "payout_month": one.month, "cycle_number": number}
    repository.add_payment(conn, values | {"recorded_at": now_ms})


@functools.cache
def examples():
    """The bytes of the database with the ten bonds, made once by the engine's own code, and their ids."""
    with tempfile.TemporaryDirectory() as folder, pytest.MonkeyPatch.context() as patch:
        patch.setattr("backend.src.features.sync.market.Market.start", lambda *_: None)
        with running(Path(folder), patch) as engine:
            engine.phone.now = at("2026-01-02")
            rows = {}
            for name in NAMES:
                before = [rated("AA-", "care", d("2025-11-05"))] if name == "energy" else []
                broker = {"broker": BROKERS[name]} if name in BROKERS else {}
                rows[name] = engine.saved(website(name, *before), isin=isin_of(name), **broker)["id"]
            engine.phone.now = at("2026-11-06")
            engine.fetch(website("energy", rated("A+", "care", d("2026-11-05"))), isin=isin_of("energy"))
            engine.phone.now = at(TODAY)
            with closing(engine.phone.database.connect()) as conn:
                conn.execute(
                    "INSERT INTO goal (id, goal_name, monthly_amount_minor, start_on, end_on, goal_status, created_at)"
                    " VALUES (?, 'Example Education', 500000, '2026-07-01', '2028-10-31', 'active', ?)",
                    (GOAL, int(at("2026-07-01").timestamp() * 1000)),
                )
                conn.execute("UPDATE bond_position SET goal_id = ? WHERE id = ?", (GOAL, rows["housing"]))
                for name in BOUGHT:
                    hold(conn, rows[name], name)
                    for number, one in enumerate(payments(name), 1):
                        pay(conn, rows[name], one, number, engine.now_ms())
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        return Path(folder, "bonds.db").read_bytes(), rows


@contextmanager
def portfolio(folder, monkeypatch, today=TODAY):
    content, rows = examples()
    (folder / "bonds.db").write_bytes(content)
    with running(folder, monkeypatch) as engine:
        engine.phone.now = at(today)
        engine.bond = dict(rows)  # its own: a name that one test adds is not seen by the next one
        yield engine


def buy(engine, name, bought, quantity=1, own=None):
    """One of the watched examples, with own values of the owner from before the purchase."""
    with closing(engine.phone.database.connect()) as conn:
        conn.execute("UPDATE bond_position SET own_values = ? WHERE id = ?", (own, engine.bond[name]))
        hold(conn, engine.bond[name], name, bought, quantity)


def detail(engine, name):
    return engine.ask("getBondDetail", "GET", f"/bonds/{engine.bond[name]}/detail")


def rupees(found):
    return None if found is None else found["amountMinor"] / 100
