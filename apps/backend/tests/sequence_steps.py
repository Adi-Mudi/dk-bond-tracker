"""Made sequences of the taps of the owner, and what must be true after each of them (FEAT-033, FEAT-088).

The sums here are worked out from what was sent, never read from the engine."""

import itertools
import zlib

from move_help import DUE, got, link, move
from portfolio_engine import GOAL
from portfolio_help import BOUGHT, FACTS, payments
from watchlist_help import tap

OTHER = "finance at Zerodha-Kite"
FORMS = {  # quantity, rupees, and the old payouts with their interest in paise
    "finance": (100, 100_000, [(got(month), 71_250) for month in DUE]),
    OTHER: (100, 100_000, [(got(month), 71_250) for month in DUE]),
    "power": (1, 1_000, [(got("2026-02", 72.90), 7_290)]),
    "bank": (1, 100_000, [(got("2026-08", 7_875), 787_500)]),
    "old": (10, 10_000, [(got("2026-11", 10_810, "maturityRedemption"), 81_000)]),
}
BROKERS = {"finance": OTHER, OTHER: "finance"}
MONTHLY, LENGTH = 72_000, 12  # of a new goal
PAYMENT = {"amount": {"amountMinor": MONTHLY, "currency": "INR"}, "remarksChip": "onTime", "note": "Secret note"}
TIMES = 4


class Owner:
    """One owner with a goal, held bonds and watched bonds; `told` holds the answers that came."""

    def __init__(self, engine, seed, reads):
        self.engine, self.reads, self.told = engine, reads, set()
        self._numbers = (zlib.crc32(f"{seed}-{turn}".encode()) >> 8 for turn in itertools.count())
        self.goals = {GOAL: ["Example Education", False, 500_000 * 28]}  # name, archived, amount to reach
        self.place = {name: "holding" if name in BOUGHT else "watching" for name in engine.bond}
        self.goal_of = {"housing": GOAL}
        self.invested = {name: BOUGHT[name][1] * FACTS[name].face_value_minor for name in BOUGHT}
        self.interest = {
            (name, one.month): one.received_minor - one.principal_minor for name in BOUGHT for one in payments(name)
        }
        self.rows = self.stored_payments()

    def one_of(self, options):
        return options[next(self._numbers) % len(options)]

    def steps(self):
        """25 steps: every kind comes at least three times, in a made order."""
        kinds = (self.create, self.change, self.put_away, self.save_payment, self.read, self.move, self.link)
        found = [*kinds * 3, *(self.one_of(kinds) for _ in range(TIMES))]
        return sorted(found, key=lambda _: next(self._numbers))

    def tell(self, operation, answer, status):
        assert answer.status_code == status, (operation, answer.json)
        self.told.add((operation, status))

    def create(self):
        name = f"Goal {len(self.goals)}"
        body = {"name": name, "startDate": "2027-01-01", "endDate": "2027-12-31", "monthlyAmount": PAYMENT["amount"]}
        made = self.engine.ask("createGoal", "POST", "/goals", body)
        self.tell("createGoal", made, 201)
        self.goals[made.json["id"]] = [name, False, MONTHLY * LENGTH]

    def change(self):
        row, old = self.one_of(list(self.goals)), self.one_of((True, False, False))
        seen = self.engine.ask("getGoalDetail", "GET", f"/goals/{row}").headers["ETag"]
        name, version = f"New {next(self._numbers)}", '"999"' if old else seen
        sent = self.engine.ask("updateGoal", "PATCH", f"/goals/{row}", {"name": name}, headers={"If-Match": version})
        self.tell("updateGoal", sent, 412 if old else 200)
        if not old:
            self.goals[row][0] = name

    def put_away(self):
        row, operation = self.one_of(list(self.goals)), self.one_of(("archive", "restore"))
        self.tell(operation, self.engine.ask(f"{operation}Goal", "POST", f"/goals/{row}/{operation}"), 200)
        self.goals[row][1] = operation == "archive"

    def read(self):
        operation = self.one_of(list(self.reads))
        path = self.reads[operation].format(bond=self.engine.bond["housing"], goal=GOAL)
        self.tell(operation, self.engine.ask(operation, "GET", path), 200)

    def save_payment(self):
        """In a month without a saved payment the rules of the amount decide, so both answers are right there."""
        name, month = self.one_of(("housing", "roads", "energy", "finance", OTHER)), self.one_of(("2026-10", "2026-12"))
        path = f"/bonds/{self.engine.bond[name]}/payments"
        answer = self.engine.ask("createPayment", "POST", path, PAYMENT | {"month": month})
        if self.place[name] != "holding":
            self.tell("createPayment", answer, 404)
        elif (name, month) in self.interest:
            self.tell("createPayment", answer, 409)
        else:
            self.tell("createPayment", answer, 201 if answer.status_code == 201 else 422)
            if answer.status_code == 201:
                self.interest[name, month] = MONTHLY

    def move(self):
        name, goal = self.one_of(list(FORMS)), self.one_of((None, *self.goals))
        quantity, rupees, old = FORMS[name]
        listed = [one for one in old if self.one_of((True, True, False))]
        sent = {"quantity": quantity, "amount": rupees, "payouts": [line for line, _ in listed]}
        sent |= {"goalId": goal} if goal else {}
        key = tap(next(self._numbers))
        answer = move(self.engine, name, key=key, **sent)
        if self.place[name] != "watching":
            return self.tell("moveBond", answer, 404 if self.place[name] == "gone" else 409)
        if goal and self.state(goal) != "active":
            return self.tell("moveBond", answer, 422)
        self.tell("moveBond", answer, 200)
        self.place[name], self.invested[name] = "holding", rupees * 100
        if goal:
            self.goal_of[name] = goal
        if name in BROKERS:
            self.place[BROKERS[name]] = "gone"
        self.interest |= {(name, line["month"]): interest for line, interest in listed}
        assert move(self.engine, name, key=key, **sent).data == answer.data  # the same tap again

    def link(self):
        name, goal = self.one_of(list(self.place)), self.one_of(list(self.goals))
        answer = link(self.engine, name, goal)
        if self.place[name] != "holding":
            self.tell("linkGoal", answer, 404)
        elif name in self.goal_of:
            self.tell("linkGoal", answer, 409)
        elif self.state(goal) != "active":
            self.tell("linkGoal", answer, 422)
        else:
            self.tell("linkGoal", answer, 200)
            self.goal_of[name] = goal

    def saved(self, goal):
        """The purchases of the bonds of this goal with their interest, in paise."""
        names = [name for name, one in self.goal_of.items() if one == goal]
        interest = sum(amount for (name, _), amount in self.interest.items() if name in names)
        return sum(self.invested[name] for name in names) + interest

    def state(self, goal):
        _, archived, target = self.goals[goal]
        return "archived" if archived else "achieved" if self.saved(goal) >= target else "active"

    def stored_payments(self):
        return set(self.engine.rows("SELECT * FROM monthly_payment"))

    def check(self):
        self.every_bond_is_in_one_place()
        self.a_saved_payment_stays()
        self.the_money_of_every_goal_fits()

    def every_bond_is_in_one_place(self):
        """A moved bond left the Watchlist; the entry of the other broker is nowhere, not even in the kept answers."""
        for view in ("watching", "holding"):
            items = self.engine.ask("getBonds", "GET", "/bonds", query={"view": view, "limit": 100}).json["items"]
            wanted = [self.engine.bond[name] for name, place in self.place.items() if place == view]
            assert sorted(one["id"] for one in items) == sorted(wanted), view
        for row in (self.engine.bond[name] for name, place in self.place.items() if place == "gone"):
            sql = (
                "SELECT (SELECT count(*) FROM bond_position WHERE id = ?1)"
                " + (SELECT count(*) FROM watchlist_entry WHERE bond_position_id = ?1)"
                " + (SELECT count(*) FROM change_log WHERE bond_position_id = ?1)"
                " + (SELECT count(*) FROM saved_answer WHERE instr(answer_body, ?1) > 0)"
            )
            assert self.engine.rows(sql, row) == [(0,)]

    def a_saved_payment_stays(self):
        """Every row of the step before is there unchanged, and only those that were sent came to them."""
        rows = self.stored_payments()
        assert self.rows <= rows
        self.rows = rows
        found = self.engine.rows(
            "SELECT holding_id, payout_month, received_minor - principal_minor FROM monthly_payment"
        )
        wanted = [(self.engine.bond[name], month, interest) for (name, month), interest in self.interest.items()]
        assert sorted(found) == sorted(wanted)

    def the_money_of_every_goal_fits(self):
        items = self.engine.ask("getGoals", "GET", "/goals", query={"limit": 100}).json["items"]
        found = {one["id"]: (one["name"], one["status"], one["savedAmount"]["amountMinor"]) for one in items}
        assert found == {row: (one[0], self.state(row), self.saved(row)) for row, one in self.goals.items()}
        for goal in self.goals:
            bonds = self.engine.ask("getGoalDetail", "GET", f"/goals/{goal}").json["linkedBonds"]
            names = [name for name, one in self.goal_of.items() if one == goal]
            assert sorted(one["bondId"] for one in bonds) == sorted(self.engine.bond[name] for name in names)
