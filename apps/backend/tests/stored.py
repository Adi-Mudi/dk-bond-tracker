import datetime as dt
import re
import tempfile
from contextlib import closing
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import cache
from pathlib import Path

import web_double
from backend.src.features.maintenance.service import starting_rows
from backend.src.features.sync import storing
from backend.src.features.sync.gateways import load_engines
from backend.src.features.sync.gateways.client import Caller
from backend.src.features.sync.joining import Stored, join
from backend.src.features.sync.rules import Rating, SourceFacts
from backend.src.features.sync.service import SyncService
from backend.src.shared.db import Database
from sources import ROOT

CHANGELOG = ROOT / "db/on-device"
ISIN = "INE000X01234"
INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))
READY = load_engines().ready
CODES = {name: one.config.code for name, one in READY.items()}
OWNER = ("bond_position", "watchlist_entry", "holding", "monthly_payment", "goal")
MERGED = ("issuer_company", "bond_instrument", "instrument_rating", "source_snapshot", "instrument_change")


def without_clock(log):
    """The lines of a log without their time: the seconds of 12:53:59.704 are no value 9.7."""
    left, times = re.subn(r'"ts": "\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z"', "", log)
    assert times == len(log.splitlines()) > 0
    return left


def d(day, month=12, year=2026):
    return dt.date(year, month, day)


def rated(letters, agency, on=None, **more):
    return Rating(letters, agency, None, on, **({"text": letters or None} | more))


CRISIL, CARE = rated("AA", "crisil", d(1)), rated("AA", "care", d(10, 11))
BOND_A = {
    "company": "Example Finance Limited",
    "coupon_percent": Decimal("9.50"),
    "face_value_minor": 10_000_000,
    "payout_cycle": "monthly",
    "maturity_on": d(19, 1, 2032),
}
WHOLE_A = BOND_A | {"issuer_type": "ncd", "listing_status": "listed", "credit_day": 19, "secured": False}


@cache
def ready_file():
    """A new database with its starting rows, made once by the engine's own code; conftest asks for it before any test."""
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, "bonds.db")
        database = Database(file, CHANGELOG)
        database.prepare()
        starting_rows(database, 1)
        assert [one.name for one in Path(folder).iterdir()] == ["bonds.db"], "everything stands in the one file"
        return file.read_bytes()


def copy_ready(file):
    file.write_bytes(ready_file())
    file.chmod(0o644)  # as SQLite makes it


@dataclass(frozen=True)
class Listed:
    """The facts of a website that stand in a list the engine keeps in memory after its first download."""

    facts: SourceFacts | None


class Phone:
    """One database of the newest version and a clock; a Fetch gets its answers by website name."""

    def __init__(self, folder, monkeypatch):
        file = folder / "bonds.db"
        self.database = Database(file, CHANGELOG)
        if file.exists():
            self.database.prepare()
            starting_rows(self.database, 1)
        else:
            copy_ready(file)
        self.now = dt.datetime(2026, 12, 20, 12, tzinfo=INDIA)
        self.step = dt.timedelta(minutes=1)
        self.downloads = 0
        self.lists = Caller(web_double.MockTransport(self.give_list))
        monkeypatch.setattr(storing, "now", lambda: self.now)

    def give_list(self, _):
        self.downloads += 1
        return web_double.Response(200, content=b"{}", headers={"Content-Type": "application/json"})

    def read_list(self, config, session):
        page = replace(next(iter(config.pages.values())), path="/list", query={}, kind="json", keep_minutes=60)
        self.lists.get(config, page, {}, session._deadline)

    def service(self, answers, roles=None):
        def fake(name):
            def fetch(subject, session):
                answer = answers.get(name)
                if callable(answer):
                    answer = answer()
                if isinstance(answer, Exception):
                    raise answer
                if isinstance(answer, Listed):
                    self.read_list(READY[name].config, session)
                    answer = answer.facts
                return None if answer is None else {"facts": answer}

            one = replace(READY[name], fetch=fetch, read=lambda pages, subject, config: pages["facts"])
            return one if roles is None else replace(one, config=replace(one.config, role=roles))

        return SyncService({name: fake(name) for name in READY}, Caller(None), storing.FetchStore(self.database))

    def fetch(self, *answers, isin=ISIN, **failures):
        self.now += self.step
        by_code = {code: name for name, code in CODES.items()}
        return self.service({by_code[one.source]: one for one in answers} | failures).look_up(isin)

    def rows(self, sql, *values):
        with closing(self.database.connect(read_only=True)) as conn:
            return [tuple(row) for row in conn.execute(sql, values)]

    def run(self, sql, *values):
        with closing(self.database.connect()) as conn:
            conn.execute(sql, values)

    def content(self, *tables):
        return {table: self.rows(f"SELECT * FROM {table} ORDER BY 1, 2") for table in tables}  # noqa: S608 - fixed names

    def ratings(self):
        return self.rows(
            "SELECT r.rating_agency, r.grade, r.rated_on, s.source_code FROM instrument_rating r"
            " LEFT JOIN data_source s ON s.id = r.data_source_id WHERE r.statement_kind = 'valid' ORDER BY r.rowid"
        )

    def history(self, field):
        return self.rows(
            "SELECT c.changed_field, c.old_value, c.new_value, s.source_code"
            " FROM instrument_change c JOIN data_source s ON s.id = c.data_source_id"
            " WHERE c.changed_field = ? ORDER BY c.changed_at, s.source_code",
            field,
        )


def first_fetch(isin, answers, today):
    """What the form shows after the first Fetch of a bond; a page of another bond is left out, as storing.check does."""
    noon = dt.datetime.combine(today, dt.time(12), INDIA)
    of_bond = [one for one in answers if one.isin == isin]
    return join(Stored(SourceFacts("stored", isin), {}), of_bond, today, int(noon.timestamp() * 1000)).answer


def says(website, *ratings, isin=ISIN, **values):
    return SourceFacts(source=CODES[website], isin=isin, ratings=ratings, **values)


def bond_a(website="indiabondinfo", *ratings, **changed):
    return says(website, *ratings, **(BOND_A | changed))


def whole_bond(website="indiabondinfo", *ratings, **changed):
    """A bond with a value for every needed box but the Expected Yield (FEAT-246)."""
    return says(website, *ratings, **(WHOLE_A | changed))
