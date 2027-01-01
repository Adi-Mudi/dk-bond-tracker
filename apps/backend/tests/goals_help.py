"""The three example goals with their bonds in the database of the running engine, and the questions of the app (FEAT-033)."""

import datetime as dt
import threading

from backend.src.features.goals import repository as goals
from backend.src.features.portfolio import repository as portfolio
from portfolio_help import BOUGHT, FACTS, payments
from stored import INDIA
from test_feat237_store_upgrade import add, uid
from watchlist_help import money

NOON = dt.datetime(2026, 12, 30, 12, tzinfo=INDIA)
BONDS = {  # the company, the ISIN and the goal of each linked bond
    "housing": ("Example Housing Finance Ltd", "INE000S07086", "child"),
    "roads": ("Example Roads Limited", "INE000U07066", "family"),
    "steel": ("Example Steel Limited", "INE000W07047", "emergency"),
}
GOALS = {  # made in their first month, as on the page
    "child": ("Child Education Fund", "2026-07-01", "2028-10-31", 25_000),
    "family": ("Family Vacation 2027", "2026-11-01", "2027-12-31", 10_000),
    "emergency": ("Emergency Fund", "2026-01-01", "2026-06-30", 5_000),
}
OF_A_GOAL = ("goal", "bond_position", "holding", "monthly_payment", "change_log", "saved_answer")


def in_ms(day):
    return int(dt.datetime.fromisoformat(f"{day}T00:00:00+05:30").timestamp() * 1000)


def wanted(name, start, end, rupees):
    """What the form sends."""
    return {"name": name, "startDate": start, "endDate": end, "monthlyAmount": money(rupees)}


GOAL = {
    "id": "G" * 26,
    "goal_name": "Example goal",
    "monthly_amount_minor": 100_000,
    "start_on": "2026-01-01",
    "end_on": "2030-12-31",
    "note": None,
    "goal_status": "active",
}


def a_goal(engine):
    """The goal of the generated requests and of the attack scan, also when it is not there yet."""
    if not engine.rows("SELECT id FROM goal WHERE id = ?", GOAL["id"]):
        with engine.phone.database.write() as conn:
            goals.add(conn, GOAL, 1)
    return GOAL["id"]


class Goals:
    def __init__(self, engine):
        self.engine = engine
        engine.phone.now = NOON

    def put(self, name, start, end, rupees, **more):
        """A goal that is there already, as the old app or an earlier day has left it."""
        row = uid("G", len(self.engine.rows("SELECT id FROM goal")))
        values = {
            "id": row,
            "goal_name": name,
            "start_on": start,
            "end_on": end,
            "monthly_amount_minor": rupees * 100,
            "note": None,
            "goal_status": more.get("status", "active"),
        }
        with self.engine.phone.database.write() as conn:
            goals.add(conn, values, in_ms(more.get("made_on", start)))
        return row

    def bond(self, goal, number, invested, bought, paid=(), **known):
        """A held bond of a company of its own, linked to the goal."""
        with self.engine.phone.database.write() as conn:
            self.add_bond(conn, goal, number, known.pop("isin", f"INE{number:04d}07011"), **known)
            quantity, minor = invested
            held = {"bond_position_id": uid("P", number), "purchase_on": bought}
            portfolio.add_holding(conn, held | {"quantity": quantity, "invested_minor": minor})
            for cycle, one in enumerate(paid, 1):
                portfolio.add_payment(conn, row_of(uid("P", number), number * 1000 + cycle, cycle, one))
        return uid("P", number)

    def add_bond(self, conn, goal, number, isin, **known):
        company, facts = known.get("company"), known.get("facts")
        at = in_ms("2025-01-01")
        add(conn, "issuer_company", id=uid("C", number), issuer_code=isin[3:7], company_name=company)
        add(
            conn,
            "bond_instrument",
            id=uid("B", number),
            isin=isin,
            issuer_company_id=uid("C", number),
            coupon_percent=facts and int(facts.coupon_percent * 10_000),
            maturity_on=facts and facts.maturity_on.isoformat(),
        )
        add(
            conn,
            "bond_position",
            id=uid("P", number),
            bond_instrument_id=uid("B", number),
            goal_id=goal,
            saved_at=at,
        )
        add(conn, "watchlist_entry", bond_position_id=uid("P", number))

    def examples(self):
        """The three goals of the locked page, each with its bond; the answer names their numbers."""
        rows = {name: self.put(*values) for name, values in GOALS.items()}
        for number, (name, (company, isin, goal)) in enumerate(BONDS.items(), 1):
            bought, quantity, _ = BOUGHT[name]
            invested = (quantity, quantity * FACTS[name].face_value_minor)
            self.bond(
                rows[goal], number, invested, bought, payments(name), facts=FACTS[name], company=company, isin=isin
            )
        return rows

    def all(self, **query):
        return self.engine.ask("getGoals", "GET", "/goals", query=query)

    def one(self, row):
        return self.engine.ask("getGoalDetail", "GET", f"/goals/{row}")

    def create(self, body, key=None):
        return self.engine.ask("createGoal", "POST", "/goals", body, key=key)

    def change(self, row, body, version=None, key=None):
        sent = {"If-Match": version} if version else None
        return self.engine.ask("updateGoal", "PATCH", f"/goals/{row}", body, headers=sent, key=key)

    def archive(self, row, key=None):
        return self.engine.ask("archiveGoal", "POST", f"/goals/{row}/archive", key=key)

    def restore(self, row, key=None):
        return self.engine.ask("restoreGoal", "POST", f"/goals/{row}/restore", key=key)

    def stored(self, *tables):
        return self.engine.phone.content(*(tables or OF_A_GOAL))


def row_of(holding, number, cycle, one):
    return {
        "id": uid("M", number),
        "holding_id": holding,
        "payout_month": one.month,
        "cycle_number": cycle,
        "payment_type": one.kind,
        "principal_minor": one.principal_minor,
        "tds_minor": one.tds_minor,
        "received_minor": one.received_minor,
        "credit_on": one.paid_on.isoformat(),
        "remarks_chip": "onTime",
        "recorded_at": in_ms(one.paid_on.isoformat()),
    }


def fill(goals, rows, bonds):
    """So many bonds of one company each with 24 payments of ₹ 9."""
    numbers = [(n, f"{n:025d}", f"{n:04d}", rows[n % len(rows)]) for n in range(bonds)]
    with goals.engine.phone.database.write() as conn:
        conn.executemany(
            "INSERT INTO issuer_company (id, issuer_code) VALUES ('C' || ?2, ?3)", [one[:3] for one in numbers]
        )
        conn.executemany(
            "INSERT INTO bond_instrument (id, isin, issuer_company_id) VALUES ('B' || ?2, 'INE' || ?3 || '07011', 'C' || ?2)",
            [one[:3] for one in numbers],
        )
        conn.executemany(
            "INSERT INTO bond_position (id, bond_instrument_id, goal_id, saved_at)"
            " VALUES ('P' || ?2, 'B' || ?2, ?4, 1)",
            numbers,
        )
        conn.executemany(
            "INSERT INTO watchlist_entry (bond_position_id) VALUES ('P' || ?)", [(one[1],) for one in numbers]
        )
        conn.executemany(
            "INSERT INTO holding (bond_position_id, purchase_on, quantity, invested_minor)"
            " VALUES ('P' || ?, '2024-12-10', 1, 100000)",
            [(one[1],) for one in numbers],
        )
        conn.executemany(
            "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type, principal_minor,"
            " tds_minor, received_minor, credit_on, remarks_chip, recorded_at)"
            " VALUES (?, 'P' || ?, ?, ?, 'interestAfterTds', 0, 100, 900, ?, 'onTime', 1)",
            [
                (f"M{n * 100 + at:025d}", name, month, at + 1, f"{month}-15")
                for n, name, *_ in numbers
                for at, month in enumerate(f"{2025 + at // 12}-{at % 12 + 1:02d}" for at in range(24))
            ],
        )


def places(answer):
    return [one["field"] for one in answer.json["errors"]]


def at_once(*asks):
    """Every question from a thread of its own at the same moment; the numbers of the answers in their order."""
    gate, found = threading.Barrier(len(asks)), []

    def run(ask):
        gate.wait(20)
        found.append(ask().status_code)

    threads = [threading.Thread(target=run, args=(ask,)) for ask in asks]
    for one in threads:
        one.start()
    for one in threads:
        one.join(30)
    return sorted(found)
