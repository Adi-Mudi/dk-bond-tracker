"""The running engine for the attack scan of config/scripts/attack_scan.sh: attack_engine.py <folder> [fault]

It writes the built operations to <folder>/contract.json and the key of the app to <folder>/nonce.txt, then answers on
127.0.0.1:5000 until it is stopped. All bonds are invented, every website is a saved answer. With "fault" the search of
the bonds puts its text into the SQL, which the scan must find."""

import json
import re
import sqlite3
import sys
import threading
import uuid
from pathlib import Path
from urllib.parse import parse_qs

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import conftest
import pytest
from backend.src.features.sync.market import Market
from backend.src.shared.config import Serving
from backend.src.shared.http.unread import refused_by_the_server
from backend.src.shared.web_server import create_server
from contract_help import CONTRACTS, page, whole
from goals_help import a_goal
from stored import ISIN, d, rated, whole_bond
from watchlist_help import running, tap

BOND, REMOVED, ALERT, GOAL = "BONDTHATISTHERE", "BONDTOREMOVE", "ALERTTHATISTHERE", "GOALTHATISTHERE"
VERSION = '"0"'
BEFORE = whole_bond("nse", rated("AA", "care", d(1, 1)))
LOWERED = whole_bond("nse", rated("AA-", "care", d(1, 11)))
SAVE = {
    "isin": ISIN,
    "watchState": "watching",
    "expectedYieldPercent": 9.6,
    "confirmedRisk": "high",
    "broker": "Grip",
    "sourceNote": "from a friend",
}
MADE = {
    "name": "Example second goal",
    "monthlyAmount": {"amountMinor": 100_000, "currency": "INR"},
    "startDate": "2026-01-01",
    "endDate": "2030-12-31",
}
BODIES = {
    "createBond": SAVE,
    "updateBond": {"broker": "Grip", "sourceNote": "a note"},
    "setWatchSort": {"sort": "company"},
    "createGoal": MADE,
    "updateGoal": {"name": "Example goal"},
    "updatePrefs": {"hideAmounts": True},
}
VALUES = {
    "bondId": BOND,
    "alertId": ALERT,
    "goalId": GOAL,
    "isin": ISIN,
    "Idempotency-Key": tap(1),
    "If-Match": VERSION,
}
GOOD = {
    "view": "watching",
    "status": "Danger",
    "group": "allHoldings",
    "sort": "company",
    "q": "Example",
    "limit": "10",
    "severity": "Danger",
    "payoutCycle": "monthly",
    "maturityDate": "2032-01-19",
    "creditDay": "19",
    "couponPercent": "9.5",
}


def contract(engine):
    file = CONTRACTS / "openapi.yaml"
    built = {rule.endpoint for rule in engine.app.url_map.iter_rules()}
    paths = {}
    for path, item in page(file)["paths"].items():
        for verb, op in item.items():
            if isinstance(op, dict) and op.get("operationId") in built:
                asked = []
                for one in [*item.get("parameters", []), *op.get("parameters", [])]:
                    one = whole(file, one)
                    if one["name"] in ("cursor", "noEndDate"):
                        continue
                    if one["name"] in VALUES:
                        removal = one["name"] == "bondId" and verb == "delete"
                        one["example"] = REMOVED if removal else VALUES[one["name"]]
                        one["schema"] = {"type": "string"}
                    else:
                        one["schema"] = {"type": "string"}
                        one["example"] = "name" if path == "/goals" and one["name"] == "sort" else GOOD[one["name"]]
                    asked.append(one)
                made = {
                    "operationId": op["operationId"],
                    "parameters": asked,
                    "responses": {"200": {"description": "ok"}},
                }
                if "requestBody" in op:
                    body = BODIES[op["operationId"]]
                    made["requestBody"] = {
                        "content": {"application/json": {"schema": {"type": "object"}, "example": body}}
                    }
                paths.setdefault(path, {})[verb] = made
    return {
        "openapi": "3.0.3",
        "info": {"title": "engine", "version": "1"},
        "servers": [{"url": "http://127.0.0.1:5000"}],
        "paths": paths,
    }


assert conftest.LOCAL  # its import closes the way to every real website


class Ready:
    """Puts back what an attack has used up, so that each request reaches the code behind it."""

    def __init__(self, engine, folder, fault=False):
        self.engine, self.folder, self.fault = engine, folder, fault
        self.guard, self.seen = threading.Lock(), {}

    def __call__(self, environ, start):
        with self.guard:
            path = environ["PATH_INFO"]
            if environ["REQUEST_METHOD"] == "POST" and path == "/bonds":
                for (bond,) in self.engine.rows("SELECT id FROM bond_position"):
                    self.engine.remove(bond)
                self.engine.fetch(LOWERED)
            elif not self.engine.rows(
                "SELECT id FROM bond_position WHERE id IN (SELECT bond_position_id FROM watchlist_entry)"
            ):
                self.engine.saved(BEFORE)
                self.engine.phone.now += self.engine.phone.step
                self.engine.fetch(LOWERED)
            for word, table in ((BOND, "bond_position"), (REMOVED, "bond_position"), (ALERT, "alert")):
                if word in path:
                    found = self.engine.rows(f"SELECT id FROM {table} LIMIT 1")  # noqa: S608 - fixed names
                    path = path.replace(word, found[0][0] if found else "none")
            if GOAL in path:
                path = path.replace(GOAL, a_goal(self.engine))
            environ["PATH_INFO"] = path
            self.fresh_headers(environ, path)

            def count(status, headers, *more):
                key = (environ["REQUEST_METHOD"], re.sub("/[0-9A-Z]{26}", "/ID", path)[:30], status[:3])
                self.seen[key] = self.seen.get(key, 0) + 1
                return start(status, headers, *more)

            if self.fault and path == "/bonds" and environ["REQUEST_METHOD"] == "GET":
                asked = parse_qs(environ["QUERY_STRING"]).get("q", [""])[0]
                try:
                    self.engine.rows(f"SELECT id FROM bond_position WHERE id = '{asked}'")  # noqa: S608 - the planted fault
                except sqlite3.Error as e:
                    start("500 Internal Server Error", [("Content-Type", "application/json")])
                    return [json.dumps({"detail": f"sqlite3.OperationalError: {e}"}).encode()]
            answer = list(self.engine.app(environ, count))
            (self.folder / "seen.json").write_text(json.dumps({" ".join(k): n for k, n in self.seen.items()}))
            return answer

    def fresh_headers(self, environ, path):
        """A new key for each tap, and the version that the bond, the goal or the settings have now."""
        if environ.get("HTTP_IDEMPOTENCY_KEY") == VALUES["Idempotency-Key"]:
            environ["HTTP_IDEMPOTENCY_KEY"] = str(uuid.uuid4())
        if environ.get("HTTP_IF_MATCH") == VERSION:
            environ["HTTP_IF_MATCH"] = self.version(path)

    def version(self, path):
        if path.startswith("/bonds/"):
            return self.engine.version(path.rsplit("/", 1)[-1])
        if path == "/prefs":
            found = self.engine.rows("SELECT row_version FROM app_settings")
        else:
            found = self.engine.rows("SELECT row_version FROM goal WHERE id = ?", path.rsplit("/", 1)[-1])
        return f'"{found[0][0] if found else 0}"'


def main():
    folder = Path(sys.argv[1])
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Market, "start", lambda *_: None)
        with running(folder, patch) as engine:
            (folder / "contract.json").write_text(json.dumps(contract(engine)))
            (folder / "nonce.txt").write_text(engine.nonce["X-DKBT-Nonce"])
            asked = Ready(engine, folder, sys.argv[2:] == ["fault"])
            create_server(asked, lambda _, found: refused_by_the_server(engine.app, found), 5000, Serving()).run()


def reached(folder):
    """Each operation has given its success answer at least once: the attacks came through to its code."""
    seen = json.loads(Path(folder, "seen.json").read_text(encoding="utf-8"))
    good = {one.rsplit(" ", 1)[0] for one in seen if one.endswith(("200", "201", "204"))}
    asked = json.loads(Path(folder, "contract.json").read_text(encoding="utf-8"))["paths"]
    wanted = {f"{verb.upper()} {re.sub('{[a-zA-Z]+}', 'ID', path)}" for path, item in asked.items() for verb in item}
    sys.stdout.write(f"{sum(seen.values())} requests, {len(wanted & good)} of {len(wanted)} operations reached\n")
    return 0 if wanted <= good else 1


if __name__ == "__main__":
    sys.exit(reached(sys.argv[2]) if sys.argv[1] == "reached" else main())
