"""The engine of the journey tests: the real one, only the websites are replaced by saved answers.

config/scripts/build_android.sh journeys packs this file; it is never in a release. The journeys say in the file
journey.json, in the data folder of the app, how the websites behave:

    {"line": "up" | "down" | "offline", "lowered": [ISIN, ...], "closeInSave": true}
"""

import copy
import datetime as dt
import json
import os
import signal
from contextlib import contextmanager
from functools import partial
from pathlib import Path

import web_double

ORDERS = "journey.json"
TEMPLATE = "saved_bond.json"  # tests/fixtures/bondcentral/half_yearly__security.json
LEFT = 900  # days until the bonds end, so the journeys never grow old
BONDS = {  # ISIN: company, rating. No exchange has given these ISINs.
    "INE000X07011": ("EXAMPLE FINANCE LIMITED", "AAA"),
    "INE000X07029": ("EXAMPLE FINANCE LIMITED", "AAA"),
    "INE000Y07019": ("EXAMPLE INFRA LIMITED", "BBB"),
    "INE000Z07016": ("EXAMPLE POWER LIMITED", "AA"),
    "INE000W07013": ("EXAMPLE BANK LIMITED", "AA+"),
}
LOWERED = "A"


class SavedWebsites:
    """One website knows the bonds, the register knows nothing about them, every other one has another layout."""

    def __init__(self, template, orders, today=dt.date.today):
        self.template = template
        self.orders = orders
        self.today = today

    def __call__(self, request):
        line = self.orders().get("line", "up")
        if line == "offline":
            raise web_double.ConnectError("no internet", request=request)
        if line == "down":
            return web_double.Response(503)
        if request.url.host == "api.bondcentral.in":
            return self.bond(request.url.params["isin"])
        if request.url.host == "nsdl.com":
            return web_double.Response(200, json={"data": [], "count": "0", "status_code": 200})
        return web_double.Response(404)

    def bond(self, isin):
        if isin not in BONDS:
            return web_double.Response(404, json={"detail": "No securities found"})
        company, grade = BONDS[isin]
        body = copy.deepcopy(self.template)
        facts = body["data"][0]["data"]
        body["data"][0]["isin"] = facts["isin"] = isin
        facts |= {
            "issuer": company,
            "security_name": f"{company} 10.04 BD",
            "maturity_date": f"{self.today() + dt.timedelta(days=LEFT)} 00:00:00",
        }
        if isin in self.orders().get("lowered", []):
            facts["ratings"][0] |= {"cra_rating": LOWERED, "date_of_credit_rating": f"{self.today()} 00:00:00"}
        else:
            facts["ratings"][0]["cra_rating"] = grade
        return web_double.Response(200, json=body)


def orders_of(folder):
    def read():
        file = folder / ORDERS
        return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}

    return read


def closing(write, orders, close):
    """The app is closed after everything of a Save is written, and before it counts."""

    def saved(conn):
        return conn.execute("SELECT count(*) FROM watchlist_entry").fetchone()[0]

    @contextmanager
    def one_write(*given):
        with write(*given) as conn:
            before = saved(conn)
            yield conn
            if orders().get("closeInSave") and saved(conn) > before:
                close()

    return one_write


def close_app():
    os.kill(os.getpid(), signal.SIGKILL)


def with_the_portfolio(make, portfolio, log):
    """The Watchlist with the Portfolio in its hands, so that the journeys have a bought bond. app.py does this when
    Move to Portfolio is connected (an open step of docs/specs/FEAT-033.json); then this function goes away."""

    def watchlist(database, look_up, rounds, market):
        return make(database, look_up, rounds, market, portfolio(database, look_up, market, log))

    return watchlist


def start():
    import migrate
    from backend.src import app
    from backend.src.shared.db import Database

    home = Path(migrate.__file__).resolve().parent
    orders = orders_of(Path(os.environ["DKBT_DATA_DIR"]))
    template = json.loads((home / TEMPLATE).read_text(encoding="utf-8"))
    if hasattr(app, "PortfolioService"):  # the older app of the update test has no Portfolio
        app.WatchlistService = with_the_portfolio(app.WatchlistService, app.PortfolioService, app.watchlist_store.log)
    Database.write = closing(Database.write, orders, close_app)
    app.build = partial(app.build, transport=web_double.MockTransport(SavedWebsites(template, orders)))
    if (code := app.main(home / "on-device")) != 0:
        raise RuntimeError(f"engine did not start, code {code}")
