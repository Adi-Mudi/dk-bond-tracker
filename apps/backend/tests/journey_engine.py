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
GOVERNMENT = "IN0099990015"
WALK = {  # the 13 bonds of walk_test.dart: company, rating, payouts, coupon, face value, end, first interest
    "INE000A07019": ("EXAMPLE HARBOUR FINANCE LIMITED", "AAA", "Once a year", 8.1, 100000, "2030-02-15", "2026-02-15"),
    "INE000B07017": ("EXAMPLE GARDEN HOUSING LIMITED", "AA+", "Twice a year", 8.55, 10000, "2030-03-20", "2026-03-20"),
    "INE000C07015": ("EXAMPLE BRIDGE ROADS LIMITED", "AA", "Four times a year", 8.9, 1000, "2029-04-10", "2026-04-10"),
    "INE000D07013": (
        "EXAMPLE SUNRISE SOLAR LIMITED",
        "AA-",
        "Twelve times a year",
        9.25,
        10000,
        "2029-05-05",
        "2026-05-05",
    ),
    "INE000E07011": ("EXAMPLE RIVER WATER LIMITED", "A+", "Twice a year", 9.6, 100000, "2031-06-25", "2026-06-25"),
    "INE000F07018": ("EXAMPLE MANGO FOODS LIMITED", "A", "Once a year", 9.95, 1000, "2029-07-12", "2026-07-12"),
    "INE000G07016": (
        "EXAMPLE COTTON TEXTILES LIMITED",
        "A-",
        "Four times a year",
        10.2,
        10000,
        "2028-08-18",
        "2026-08-18",
    ),
    "INE000H07014": ("EXAMPLE SILVER STEEL LIMITED", "BBB+", "Twice a year", 10.75, 1000, "2029-09-28", "2026-09-28"),
    "INE000I07012": (
        "EXAMPLE VILLAGE MICROCREDIT LIMITED",
        "BBB",
        "Twelve times a year",
        11.4,
        10000,
        "2028-10-08",
        "2026-10-08",
    ),
    "INE000J07010": ("EXAMPLE LOTUS CEMENT LIMITED", "BBB-", "Once a year", 11.9, 100000, "2030-11-14", "2026-11-14"),
    "INE000K07018": ("EXAMPLE PEACOCK RAIL LIMITED", "AAA", "Twice a year", 7.95, 1000000, "2031-12-22", "2026-12-22"),
    "INE000L07016": (
        "EXAMPLE TEMPLE POWER LIMITED",
        "BB+",
        "Four times a year",
        12.5,
        1000,
        "2028-01-16",
        "2026-01-16",
    ),
    GOVERNMENT: ("GOVERNMENT OF EXAMPLE", None, "Twice a year", 7.10, 100, "2032-04-22", "2026-04-22"),
}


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
            if request.url.params["isin"] == GOVERNMENT:
                return web_double.Response(200, json={"data": [self.register()], "count": "1", "status_code": 200})
            return web_double.Response(200, json={"data": [], "count": "0", "status_code": 200})
        return web_double.Response(404)

    def register(self):
        words = {"security_description": "GOVERNMENT SECURITIES", "name": WALK[GOVERNMENT][0]}
        return words | {"field_isin": GOVERNMENT, "isin_description__value": "GOVERNMENT OF EXAMPLE 7.10 FV RS 100"}

    def walk(self, isin):
        """The facts of a bond of the walk, with days of their own, so its payout months are its own too."""
        company, grade, payouts, coupon, face, end, first = WALK[isin]
        body = copy.deepcopy(self.template)
        facts = body["data"][0]["data"]
        body["data"][0]["isin"] = facts["isin"] = isin
        facts |= {"issuer": company, "security_name": f"{company} {coupon} BD", "frequency": payouts}
        facts |= {"coupon_rate": coupon, "face_value": str(face), "maturity_date": f"{end} 00:00:00"}
        facts |= {"first_interest_payment_date": f"{first} 12:00:00", "allotment_date": "2024-01-10 00:00:00"}
        facts["ratings"][0]["cra_rating"] = grade
        if grade is None:
            facts |= {"ratings": [], "rated_unrated": "Unrated", "security_class": "Government Securities"}
            facts["isin_description"] = "Government of Example"
        return web_double.Response(200, json=body)

    def bond(self, isin):
        if isin in WALK:
            return self.walk(isin)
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


def start():
    import migrate
    from backend.src import app
    from backend.src.shared.db import Database

    home = Path(migrate.__file__).resolve().parent
    orders = orders_of(Path(os.environ["DKBT_DATA_DIR"]))
    template = json.loads((home / TEMPLATE).read_text(encoding="utf-8"))
    Database.write = closing(Database.write, orders, close_app)
    app.build = partial(app.build, transport=web_double.MockTransport(SavedWebsites(template, orders)))
    if (code := app.main(home / "on-device")) != 0:
        raise RuntimeError(f"engine did not start, code {code}")
