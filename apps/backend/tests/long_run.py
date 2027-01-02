"""The engine for 30 minutes at three times the peak of one owner on the Portfolio and the Goals (test plan 9.1):
long_run.py <new folder> [minutes] [silent]

The data of speed_engine.py with 100 goals beside it: 9 reads a second and a write every 2 seconds. Every answer is
compared with the contract, and each minute the limits are tried in the middle of the load: a second Sync of one bond
(429) and a body above 64 KiB (413). It ends with 1 when an answer is wrong or late, when the memory grows by more than
10 % from the second to the last quarter, or when a row is damaged. The websites are played; 30 minutes need 32.

With "silent" no website answers, and one Sync after the other runs beside the load. Each has to end with the refusal
of the contract within its deadline, and nobody else may wait for it."""

import http.client
import itertools
import json
import sqlite3
import sys
import threading
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from speed_engine import HELD, MEMORY_MB, READ_MS, READS, WRITE_EVERY, WRITE_MS, Running, damage, make, rank, say

MAX_BODY = 64 * 1024
STORING_S = 2  # after the last website: to store the state and to answer
GOALS, UNPAID, GROWTH = 100, 150, 0.1
MONEY = {"amountMinor": 71_250, "currency": "INR"}
GOAL = {"startDate": "2027-01-01", "endDate": "2028-12-31", "monthlyAmount": MONEY}


def add_goals(folder):
    """Every held bond belongs to a goal; 200 more bonds are bought, and their payout of December is not saved yet."""
    with closing(sqlite3.connect(folder / "bonds.db")) as conn, conn:
        ids = [f"G{number:025}" for number in range(GOALS)]
        conn.executemany(
            "INSERT INTO goal (id, goal_name, monthly_amount_minor, start_on, end_on, goal_status, created_at)"
            " VALUES (?, 'Goal ' || ?, 100000, '2026-01-01', '2030-12-31', 'active', 1)",
            [(one, one[-3:]) for one in ids],
        )
        bonds = [row for (row,) in conn.execute("SELECT bond_position_id FROM holding ORDER BY 1")]
        conn.executemany("UPDATE bond_position SET goal_id = ? WHERE id = ?", zip(ids, bonds, strict=True))
        conn.execute(
            "INSERT INTO holding (bond_position_id, purchase_on, quantity, invested_minor)"
            " SELECT id, '2026-11-01', 1, 100000 FROM bond_position ORDER BY id DESC LIMIT ?",
            (UNPAID,),
        )
        unpaid = [row for (row,) in conn.execute("SELECT id FROM bond_position ORDER BY id DESC LIMIT ?", (UNPAID,))]
        return ids, bonds, unpaid


def against_the_contract(operation, status, text):
    from contract_help import CONTRACTS, answer_place, checker

    if place := answer_place(operation, status):
        for fault in checker(CONTRACTS / "openapi.yaml", place).iter_errors(json.loads(text)):
            yield fault.message[:200]


class Owner:
    def __init__(self, engine, goals, bonds, unpaid, silent=False):
        self.engine, self.goals, self.bonds = engine, itertools.cycle(goals), itertools.cycle(bonds)
        self.watched = itertools.cycle([one["id"] for one in engine.ask("GET", "/bonds?view=watching")[1]["items"]])
        self.unpaid = iter(unpaid)
        self.synced = iter(unpaid[::-1])
        self.names, self.times, self.wrong, self.codes = itertools.count(1), {}, Counter(), Counter()
        self.writing = threading.Lock()  # one owner writes one thing after the other
        self.writes = itertools.cycle(
            (
                self.new_goal,
                self.change_goal,
                self.archive_and_back,
                self.hide,
                self.pay,
                self.hide if silent else self.sync_twice,
                self.too_long,
            )
        )

    def read(self, number, due):
        name, path = (
            ("getBondDetail", f"/bonds/{next(self.bonds)}/detail"),
            ("getPayments", f"/bonds/{next(self.bonds)}/payments"),
            ("getCashflowMatrix", "/portfolio/cashflow?cy=2027"),
            ("getGoals", "/goals"),
            ("getGoalDetail", f"/goals/{next(self.goals)}"),
            ("getPrefs", "/prefs"),
            ("getPlannedPayouts", f"/bonds/{next(self.watched)}/planned-payouts?purchaseDate=2026-12-01&quantity=1"),
            ("getBonds", "/bonds?view=watching"),
        )[number % 8]
        self.ask(name, path, 200, due=due)

    def write(self):
        with self.writing:
            next(self.writes)()

    def new_goal(self):
        if next(self.names) < GOALS * 5:  # the list has an end, like the wishes of an owner
            self.ask("createGoal", "/goals", 201, GOAL | {"name": f"New {uuid.uuid4()}"})

    def change_goal(self):
        path = f"/goals/{next(self.goals)}"
        tag = self.ask("getGoalDetail", path, 200)[1]["ETag"]
        self.ask("updateGoal", path, 200, {"name": f"Changed {uuid.uuid4()}"}, tag=tag)

    def archive_and_back(self):
        path = f"/goals/{next(self.goals)}"
        self.ask("archiveGoal", f"{path}/archive", 200)
        self.ask("restoreGoal", f"{path}/restore", 200)

    def hide(self):
        hidden = next(self.names) % 2 == 0
        tag = self.ask("getPrefs", "/prefs", 200)[1]["ETag"]
        self.ask("updatePrefs", "/prefs", 200, {"hideAmounts": hidden}, tag=tag)

    def pay(self):
        body = {"month": "2026-12", "amount": MONEY, "remarksChip": "onTime"}
        self.ask("createPayment", f"/bonds/{next(self.unpaid)}/payments", 201, body)

    def sync_twice(self):
        """The first asks the played websites; the second has to wait for the time that it is told."""
        path = f"/bonds/{next(self.bonds)}/refresh"
        self.ask("refreshBondFacts", path, (200, 502), slow=True)
        head = self.ask("refreshBondFacts", path, 429)[1]
        if not 0 < int(head.get("Retry-After", 0)) <= 30:
            self.wrong[f"Retry-After {head.get('Retry-After')}"] += 1

    def sync_in_silence(self, end):
        """One Sync after the other until `end`. Returns how long each took, in seconds."""
        took = []
        while time.monotonic() < end:
            began = time.monotonic()
            self.ask("refreshBondFacts", f"/bonds/{next(self.synced)}/refresh", 502, slow=True)
            took.append(time.monotonic() - began)
        return took

    def too_long(self):
        self.ask("createGoal", "/goals", 413, raw=b" " * (MAX_BODY + 1))

    def ask(self, name, path, wanted, body=None, **more):
        """`tag` the version, `raw` a body as it is, `due` its time to start, `slow` when websites are asked."""
        method = {"get": "GET", "upd": "PATCH"}.get(name[:3], "POST")
        raw = more.get("raw") or (json.dumps(body) if body else None)
        head = {"X-DKBT-Nonce": self.engine.nonce} | ({"If-Match": more["tag"]} if "tag" in more else {})
        if method != "GET":
            head |= {"Idempotency-Key": str(uuid.uuid4()), "Content-Type": "application/json"}
        began = more.get("due") or time.monotonic()
        line = http.client.HTTPSConnection("127.0.0.1", self.engine.port, timeout=30, context=self.engine.trust)
        try:
            line.request(method, path, raw, head)
            answer = line.getresponse()
            text, status = answer.read(), answer.status
        except OSError as error:
            self.wrong[f"{name} {type(error).__name__}"] += 1
            raise
        finally:
            line.close()
        if "slow" not in more:
            self.times.setdefault(name, []).append((time.monotonic() - began) * 1000)
        self.codes[f"{name} {status}"] += 1
        if status not in (wanted if isinstance(wanted, tuple) else (wanted,)):
            self.wrong[f"{name} {status} {text[:200]!r}"] += 1
        else:
            for fault in against_the_contract(name, status, text):
                self.wrong[f"{name} {status} is not the contract: {fault}"] += 1
        return status, answer.headers


def run(owner, seconds, silent):
    memory, work, zero = [], [], time.monotonic()
    with ThreadPoolExecutor(32) as pool:
        syncs = pool.submit(owner.sync_in_silence, zero + seconds) if silent else None
        for number in range(seconds * READS):
            due = zero + number / READS
            time.sleep(max(0.0, due - time.monotonic()))
            work.append(pool.submit(owner.read, number, due))
            if number % (READS * WRITE_EVERY) == 0:
                work.append(pool.submit(owner.write))
            if number % (READS * 5) == 0:
                memory.append(owner.engine.memory_mb("VmRSS"))
    for one in work:
        one.result()  # an error of this program ends the run
    return memory, syncs.result() if syncs else []


def main(folder, minutes, silent):
    folder.mkdir(parents=True)
    say(f"data: {make(folder)}")
    goals, bonds, unpaid = add_goals(folder)
    assert (len(goals), len(bonds)) == (GOALS, HELD)
    engine = Running(folder, "silent" if silent else None, 5_120)
    try:
        owner = Owner(engine, goals, bonds, unpaid, silent)
        memory, syncs = run(owner, int(minutes * 60), silent)
        most = engine.memory_mb("VmHWM")
    finally:
        engine.stop()
    late = []
    for name, values in sorted(owner.times.items()):
        limits = READ_MS if name.startswith("get") else WRITE_MS
        found = rank(values, 95), rank(values, 99)
        late += [name] if found[0] > limits[0] or found[1] > limits[1] else []
        say(f"{name:<18} {len(values):>5} asked  p95 {found[0]:6.1f}  p99 {found[1]:6.1f} ms")
    if silent:
        from backend.src.features.sync.gateways.client import DEADLINE_S

        say(
            f"silent websites: {len(syncs)} Syncs, each {min(syncs):.1f} to {max(syncs):.1f} s, at most {DEADLINE_S:.0f} s"
        )
        late += ["Sync"] if max(syncs) > DEADLINE_S + STORING_S else []
    part = len(memory) // 4
    early, last = (sum(one) / len(one) for one in (memory[part : 2 * part], memory[-part:]))
    say(f"memory: {early:.1f} MB in the second quarter, {last:.1f} MB in the last one, {most:.1f} MB at most")
    log = (folder / "logs/engine.jsonl").read_text(encoding="utf-8")
    hurt = damage(folder) + [word for word in ("internal_error", "database is locked") if word in log]
    say(f"answers: {dict(sorted(owner.codes.items()))}")
    say(
        f"wrong: {dict(owner.wrong) or 'none'}; late: {late or 'none'}; damaged rows, locks and faults: {hurt or 'none'}"
    )
    return int(bool(owner.wrong or late or hurt) or last > early * (1 + GROWTH) or most > MEMORY_MB)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), float(sys.argv[2]) if sys.argv[2:] else 30, sys.argv[3:] == ["silent"]))
