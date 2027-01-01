"""Speed and memory of the engine with the full data set (test plan 9.1, 9.16): speed_engine.py <folder> [fault]

500 bonds, 10,000 payments, 1,000 alerts and 5,000 cached bonds, all invented. Every operation runs 20 times, only
lookupIsin not: it waits for websites (FEAT-009 TC-34). Then the engine gets three times the peak of one owner: 9 reads
a second and a write every 2 seconds for 60 seconds, while a Sync runs. It ends with 1 when a number is over its limit.
With "fault" the engine is slow at one address and keeps too much memory, and the test must name these two.
config/scripts/speed_test.sh closes every way to a website first."""

import datetime as dt
import functools
import gzip
import http.client
import itertools
import json
import os
import sqlite3
import subprocess
import sys
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve()
CHANGELOG = HERE.parents[3] / "db/on-device"
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2]), str(HERE.parents[3] / "tools/db-changelog")]
import identity_help

PAGE = HERE.parents[3] / "design/integration/fixtures/nsdl/nsdl_web_api_ine002z08143.json"
SAVED, HELD, CACHED, ALERTS = 500, 100, 5_000, 1_000
READ_MS, WRITE_MS, MEMORY_MB, START_S = (200, 500), (300, 800), 150, 3.5
RUNS, SECONDS, READS, WRITE_EVERY = 20, 60, 9, 2
OF_THE_BOND = ("issuer_company", "bond_instrument", "instrument_rating", "source_snapshot", "instrument_change")
OF_THE_OWNER = ("bond_position", "watchlist_entry", "change_log")
SLOW, HEAVY = "getAlerts", "memory"
WEBSITE_S = 2.0


def isin(number):
    from watchlist_help import isin_of

    return isin_of(f"{number:04}")


def templates(folder):
    """One bond with a lowered rating and its alert, one without, saved by the engine's own code; then all their rows."""
    import conftest
    import pytest
    from backend.src.features.sync.market import Market
    from stored import INDIA, d, rated, whole_bond
    from watchlist_help import running

    assert conftest.LOCAL
    good = [rated("AA", "care", d(1, 1)), rated("AA+", "crisil", d(2, 2)), rated("AA", "icra", d(3, 3))]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Market, "start", lambda *_: None)
        with running(folder, patch) as engine:
            engine.phone.now = dt.datetime.now(INDIA)
            for number, later in ((9_998, rated("AA-", "care", d(1, 11))), (9_999, None)):
                code = isin(number)
                facts = functools.partial(whole_bond, "nse", isin=code, company=f"Pattern {number} Limited")
                engine.saved(facts(*good), isin=code)
                if later:
                    engine.phone.now += engine.phone.step
                    engine.fetch(facts(later, *good[1:]), isin=code)
    with closing(sqlite3.connect(folder / "bonds.db")) as conn:
        conn.row_factory = sqlite3.Row
        return [rows_of(conn, isin(number)) for number in (9_998, 9_999)]


def rows_of(conn, code):
    bond = dict(conn.execute("SELECT * FROM bond_instrument WHERE isin = ?", (code,)).fetchone())
    row = conn.execute("SELECT id FROM bond_position WHERE bond_instrument_id = ?", (bond["id"],)).fetchone()[0]
    where = {"issuer_company": ("id", bond["issuer_company_id"]), "bond_instrument": ("id", bond["id"])}
    where |= dict.fromkeys((*OF_THE_BOND[2:], "alert", "bond_position"), ("bond_instrument_id", bond["id"]))
    where |= {"bond_position": ("id", row)} | dict.fromkeys(OF_THE_OWNER[1:], ("bond_position_id", row))
    found = {}
    for table, (column, value) in where.items():
        hidden = {one[1] for one in conn.execute(f"PRAGMA table_xinfo({table})") if one[6]}
        rows = conn.execute(f"SELECT * FROM {table} WHERE {column} = ?", (value,))  # noqa: S608 - names from this file
        found[table] = [{name: one[name] for name in one.keys() if name not in hidden} for one in rows]
    return found


def copy_rows(conn, pattern, tables, number, own_ids):
    """The rows of a pattern as another bond: other ids, ISIN and company; the ids of websites and Fetches stay."""

    def other(name, value):
        if value in own_ids:
            return f"{value[:21]}{number:05}"
        code = isin(number % 10_000)
        company = f"Company {number} Limited"
        changed = {"isin": code, "issuer_code": code[3:7], "company_name": company, "normalised_name": company.lower()}
        return changed[name] if name in changed and value is not None else value

    for table in tables:
        for row in pattern[table]:
            values = {name: other(name, value) for name, value in row.items()}
            insert(conn, table, values)


def insert(conn, table, values):
    marks = ", ".join("?" * len(values))
    conn.execute(f"INSERT INTO {table} ({', '.join(values)}) VALUES ({marks})", list(values.values()))  # noqa: S608 - names from this file


def make(folder):
    patterns = templates(folder)
    ids = [{one["id"] for rows in pattern.values() for one in rows if "id" in one} for pattern in patterns]
    now = int(time.time() * 1000)
    with closing(sqlite3.connect(folder / "bonds.db", isolation_level=None)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN IMMEDIATE")
        for number in range(CACHED - 2):
            kind = number % 2
            copy_rows(conn, patterns[kind], OF_THE_BOND, number, ids[kind])
            if number < SAVED - 2:
                copy_rows(conn, patterns[kind], OF_THE_OWNER, number, ids[kind])
        rows = [row for (row,) in conn.execute("SELECT id FROM bond_position ORDER BY id")]
        for row, month in itertools.product(rows[:HELD], range(-1, 100)):
            if month < 0:
                insert(
                    conn,
                    "holding",
                    {"bond_position_id": row, "purchase_on": "2026-12-01", "quantity": 1, "invested_minor": 100_000},
                )
                continue
            at = {"payout_month": f"{2027 + month // 12}-{month % 12 + 1:02}", "cycle_number": month + 1}
            key = f"M{rows.index(row):05}{month:020}"
            insert(conn, "monthly_payment", {"id": key, "holding_id": row, **at, "payment_type": "grossInterest"})
        alert = patterns[0]["alert"][0]
        bonds = [row for (row,) in conn.execute("SELECT id FROM bond_instrument ORDER BY id LIMIT 250")]
        left = ALERTS - conn.execute("SELECT count(*) FROM alert").fetchone()[0]
        for number in range(left):
            change = {
                "id": f"A{number:025}",
                "bond_instrument_id": bonds[number % len(bonds)],
                "raised_at": now - number,
            }
            insert(conn, "alert", alert | change)
        keep_trades(conn, now)
        conn.execute("UPDATE bond_instrument SET last_fetched_at = ?", (now,))
        conn.execute("COMMIT")
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        return {table: conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in COUNTED}  # noqa: S608 - names from this file


COUNTED = ("bond_position", "holding", "monthly_payment", "alert", "bond_instrument", "market_trade")


def keep_trades(conn, now):
    from backend.src.features.sync import market_store
    from backend.src.features.sync.liquidity import Trade
    from market_help import weekdays

    for on in weekdays(dt.datetime.now(dt.UTC).date() - dt.timedelta(days=1), 30):
        trades = {isin(number): Trade(on, 5, 5_000_000, 2, 1_000_000) for number in range(1_000)}
        market_store.keep_day(conn, on, trades, now)


def serve(folder, mode):
    """The engine as the phone starts it; the register answers with a saved page, every other website with 404.

    With "silent" no website ever answers: each line ends after the waiting time that the engine itself gave it."""
    fault = mode == "fault"
    import web_double
    from backend.src import app

    text = PAGE.read_text(encoding="utf-8")
    kind = {"Content-Type": "application/json"}

    def answer(request):
        if mode == "silent":
            time.sleep(request.extensions["timeout"]["read"])
            raise web_double.ReadTimeout("silent", request=request)
        time.sleep(WEBSITE_S)
        if "nsdl" not in request.url.host:
            return web_double.Response(404)
        asked = request.url.params.get("isin") or request.url.params.get("search", "")
        return web_double.Response(200, text=text.replace("INE002Z08143", asked), headers=kind)

    build = app.build
    kept = []

    def built(settings, changelog):
        made = build(settings, changelog, transport=web_double.MockTransport(answer))
        if fault:
            view = made.view_functions[SLOW]
            kept.append(b"x" * MEMORY_MB * 1024 * 1024)
            made.view_functions[SLOW] = lambda *a, **k: (time.sleep(READ_MS[1] / 1000), view(*a, **k))[1]
        return made

    app.build = built
    return app.main(CHANGELOG)


class Running:
    """The engine as its own process, asked over the port like the app asks it."""

    def __init__(self, folder, mode, port):
        self.folder, self.port, self.versions = folder, port, {}
        env = {**os.environ, "DKBT_DATA_DIR": str(folder), "DKBT_PORT": str(port)}
        self.trust = identity_help.give(Path(folder))
        began = time.monotonic()
        self.process = subprocess.Popen(  # noqa: S603 - this file
            [sys.executable, "-B", str(HERE), "serve", str(folder), *([mode] if mode else [])], env=env
        )
        while not self.is_ready():
            assert time.monotonic() - began < 60 and self.process.poll() is None, "the engine did not start"
            time.sleep(0.02)
        self.start_s = time.monotonic() - began

    def is_ready(self):
        try:
            self.nonce = (self.folder / "run/nonce").read_text(encoding="utf-8")
            return self.ask("GET", "/health")[0] == 200
        except OSError:
            return False

    def ask(self, method, path, body=None):
        headers = {"X-DKBT-Nonce": self.nonce}
        if method == "PATCH":
            headers["If-Match"] = self.version(path)
        if method != "GET":
            headers |= {"Idempotency-Key": str(uuid.uuid4()), "Content-Type": "application/json"}
        line = http.client.HTTPSConnection("127.0.0.1", self.port, timeout=30, context=self.trust)
        try:
            line.request(method, path, None if body is None else json.dumps(body), headers)
            answer = line.getresponse()
            text = answer.read()
            if tag := answer.headers.get("ETag"):
                self.versions[path.removeprefix("/watch")] = tag
            return answer.status, json.loads(text) if text else None
        finally:
            line.close()

    def bytes_of(self, path, wish):
        line = http.client.HTTPSConnection("127.0.0.1", self.port, timeout=30, context=self.trust)
        with closing(line):
            line.request("GET", path, headers={"X-DKBT-Nonce": self.nonce, "Accept-Encoding": wish})
            answer = line.getresponse()
            assert answer.status == 200, f"{path}: {answer.status}"
            return answer.headers.get("Content-Encoding"), answer.read()

    def version(self, path):
        """What the app has from the Details, or from the last change."""
        if path not in self.versions:
            self.ask("GET", f"/watch{path}")
        return self.versions[path]

    def memory_mb(self, name):
        text = Path(f"/proc/{self.process.pid}/status").read_text(encoding="utf-8")
        return int(text.split(f"{name}:")[1].split()[0]) / 1024

    def stop(self):
        self.process.terminate()
        self.process.wait(10)


class Owner:
    """What one owner does: reads on every page, and the six writes in turn."""

    def __init__(self, engine, unsaved):
        self.engine, self.new = engine, unsaved
        self.times, self.bad = {}, Counter()
        self.bonds = [one["id"] for one in engine.ask("GET", "/bonds?view=watching")[1]["items"]]
        self.alerts = iter([one["id"] for one in engine.ask("GET", "/alerts")[1]["items"]])
        self.turn = itertools.cycle(self.bonds)
        self.made = []

    def reads(self):
        code = isin(150)
        return {
            "getBonds": "/bonds?view=watching",
            "getWatchDetail": f"/watch/bonds/{next(self.turn)}",
            "getAlerts": "/alerts",
            "getWatchMonths": f"/watch/months?isin={code}",
            "getLiquidity": f"/watch/liquidity?isin={code}",
            "getSyncState": "/sync",
        }

    def write(self, name):
        body = None
        if name == "createBond":
            code = isin(next(self.new))
            body = {"isin": code, "watchState": "watching", "expectedYieldPercent": 9.6, "confirmedRisk": "high"}
            answer = self.timed(name, "POST", "/bonds", body)
            self.made += [answer["id"]] if answer and "id" in answer else []
            return
        if name == "deleteWatchBond":
            if self.made:
                self.timed(name, "DELETE", f"/bonds/{self.made.pop()}")
            return
        method, path, body = {
            "updateBond": ("PATCH", f"/bonds/{next(self.turn)}", {"sourceNote": f"note {time.monotonic()}"}),
            "setWatchSort": ("POST", "/watch/sort", {"sort": "company"}),
            "markChangesSeen": ("POST", f"/watch/bonds/{next(self.turn)}/seen", None),
            "dismissAlert": ("POST", f"/alerts/{next(self.alerts)}", None),
        }[name]
        self.timed(name, method, path, body)

    def timed(self, name, method, path, body=None, due=None):
        began = due or time.monotonic()
        status, answer = self.engine.ask(method, path, body)
        self.times.setdefault(name, []).append((time.monotonic() - began) * 1000)
        if status >= 400:
            self.bad[f"{name} {status} {json.dumps(answer)[:300]}"] += 1
        return answer


def same_when_packed(owner):
    """Packed for the app or not, every answer is the same, sign for sign (FEAT-118 TC-35).

    No answer holds a bond of the Portfolio until that page is built, so these are the watched ones."""
    from backend.src.shared.config import PACK_ABOVE

    engine = owner.engine
    watched = json.loads(engine.bytes_of("/bonds?view=watching&limit=1000", "identity")[1])["items"]
    paths = {**owner.reads(), "all bonds": "/bonds?view=watching&limit=1000", "all alerts": "/alerts?limit=200"}
    paths |= {f"Details {one['id']}": f"/watch/bonds/{one['id']}" for one in watched}
    seen = Counter()
    for name, path in paths.items():
        (_, plain), (how, sent) = (engine.bytes_of(path, wish) for wish in ("identity", "gzip"))
        assert (how == "gzip") == (len(plain) > PACK_ABOVE), name
        assert (gzip.decompress(sent) if how else sent) == plain, name
        assert engine.nonce.encode() not in plain, name  # the size of a packed answer could tell a secret
        seen[how or "as it is"] += 1
    assert len(watched) == SAVED - HELD and seen["gzip"], f"{len(watched)} bonds, {dict(seen)}"
    say(f"the same packed and unpacked: {dict(seen)} answers, {len(watched)} bonds in one of them")


SYNC = "refreshWatchlist"
WRITES = ("createBond", "updateBond", "deleteWatchBond", "setWatchSort", "markChangesSeen", "dismissAlert")


def one_by_one(owner):
    for number in range(RUNS + 1):
        for name, path in owner.reads().items():
            owner.timed(name, "GET", path)
        owner.timed("getHealth", "GET", "/health")
        for name in WRITES:
            owner.write(name)
        if number == 0:
            owner.times.clear()


def together(owner, seconds):
    """Each request has its time to start. A request that waits for others counts from that time, as the owner feels it."""
    for _ in range(RUNS):  # the first one starts the Sync, the others find it running
        owner.timed(SYNC, "POST", "/watch/refresh")
    names, writes = itertools.cycle(owner.reads()), itertools.cycle(WRITES)
    zero = time.monotonic()
    with ThreadPoolExecutor(32) as pool:
        for number in range(seconds * READS):
            due = zero + number / READS
            time.sleep(max(0.0, due - time.monotonic()))
            name = next(names)
            pool.submit(owner.timed, name, "GET", owner.reads()[name], None, due)
            if number % (READS * WRITE_EVERY) == 0:
                pool.submit(owner.write, next(writes))


def rank(values, percent):
    ordered = sorted(values)
    return ordered[max(0, -(-len(ordered) * percent // 100) - 1)]


def judge(title, times):
    over = []
    for name, values in sorted(times.items()):
        limits = WRITE_MS if name in (*WRITES, SYNC) else READ_MS
        found = rank(values, 95), rank(values, 99)
        late = any(one > most for one, most in zip(found, limits, strict=True))
        over += [name] if late else []
        say(f"{title} {name:<16} {len(values):>4} runs  p95 {found[0]:7.1f}  p99 {found[1]:7.1f} ms{'  OVER' * late}")
    return over


def say(line):
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def damage(folder):
    with closing(sqlite3.connect(folder / "bonds.db")) as conn:
        found = [row[0] for row in conn.execute("PRAGMA integrity_check") if row[0] != "ok"]
        return found + [str(tuple(row)) for row in conn.execute("PRAGMA foreign_key_check")]


def main(folder, fault):
    say(f"data: {make(folder)}, {(folder / 'bonds.db').stat().st_size / 1e6:.1f} MB")
    starts = []
    for number in range(3):
        engine = Running(folder, "fault" if fault else None, 5_100 + number)
        starts.append(engine.start_s)
        if number < 2:
            engine.stop()
    try:
        idle = engine.memory_mb("VmRSS")
        unsaved = iter(range(SAVED + 100, CACHED - 2))
        alone = Owner(engine, unsaved)
        same_when_packed(alone)
        one_by_one(alone)
        busy = Owner(engine, unsaved)
        together(busy, SECONDS // 6 if fault else SECONDS)
        state = engine.ask("GET", "/sync")[1]
        most = engine.memory_mb("VmHWM")
    finally:
        engine.stop()
    over = {*judge("alone ", alone.times), *judge("peak  ", busy.times)}
    say(
        f"start: {', '.join(f'{one:.2f}' for one in starts)} s; memory: {idle:.0f} MB after the start, {most:.0f} MB at most"
    )
    over |= {"start"} if max(starts) > START_S else set()
    over |= {HEAVY} if most > MEMORY_MB else set()
    bad = alone.bad + busy.bad
    say(f"sync during the peak: {json.dumps(state)}")
    log = (folder / "logs/engine.jsonl").read_text(encoding="utf-8")
    hurt = damage(folder) + [word for word in ("internal_error", "DatabaseBusy", "database is locked") if word in log]
    say(f"refused or failed: {dict(bad) or 'none'}; damaged rows, locks and faults: {hurt or 'none'}")
    say(f"over the limit: {', '.join(sorted(over)) or 'none'}")
    if bad or hurt:
        return 1
    return int(not over >= {SLOW, HEAVY} if fault else bool(over))


if __name__ == "__main__":
    if sys.argv[1] == "serve":
        sys.exit(serve(Path(sys.argv[2]), sys.argv[3] if sys.argv[3:] else None))
    sys.exit(main(Path(sys.argv[1]), sys.argv[2:] == ["fault"]))
