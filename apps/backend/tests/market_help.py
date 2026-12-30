"""A fake NSE for the reading of the trading days: own small files, a clock that only moves when the engine waits."""

import csv
import datetime as dt
import io
import zipfile

import web_double
from backend.src.features.sync.gateways.nse import day_files
from backend.src.features.sync.liquidity import before
from backend.src.features.sync.market import Market
from watchlist_help import isin_of

START = Market.start
BOND = isin_of("000X")  # the ISIN of the other tests has the number of a share
RULES = day_files.load()
HEAD = ("TradDt", "ISIN", "LastPric", "TtlTradgVol", "TtlTrfVal", "TtlNbOfTxsExctd")


def day_file(on, *rows, head=HEAD):
    """The file of one day: (isin, bonds, count) with a price of 1,000 rupees."""
    plain = io.StringIO()
    out = csv.writer(plain)
    out.writerow(head)
    for isin, bonds, count in rows or (("INE000X01239", 1, 1),):
        out.writerow((on.isoformat(), isin, "1000.50", bonds, bonds * 1000, count))
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w", zipfile.ZIP_DEFLATED) as one:
        one.writestr("day.csv", plain.getvalue())
    return packed.getvalue()


def weekdays(newest, count):
    days = [newest]
    while len(days) < count:
        days.append(before(days[-1]))
    return days


class Nse:
    """Answers with a good file unless `special` names the day: a status, a body, an error or a function."""

    def __init__(self, traded=()):
        self.traded = set(traded)
        self.special = {}
        self.asked, self.at, self.headers = [], [], []
        self.seconds = 1000.0
        self.meanwhile = None

    def __call__(self, request):
        assert request.url.host == "nsearchives.nseindia.com"
        on = dt.datetime.strptime(request.url.path.split("_")[-3], "%Y%m%d").date()  # noqa: DTZ007 - a day only
        self.asked.append(on)
        self.at.append(self.seconds)
        self.headers.append(request.headers)
        if self.meanwhile:
            self.meanwhile(on)
        answer = self.special.get(on)
        if isinstance(answer, list):
            answer = answer.pop(0) if answer else None
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, web_double.Response):
            return answer
        if isinstance(answer, int):
            return web_double.Response(answer)
        rows = [(BOND, 10, 2)] if on in self.traded else []
        return web_double.Response(200, content=answer or day_file(on, *rows))

    def sleep(self, seconds):
        self.seconds += seconds

    def clock(self):
        return self.seconds

    def market(self, database):
        return Market(database, web_double.MockTransport(self), self.sleep, self.clock)


def read(market):
    """One tap; returns when its reading is over."""
    START(market)
    if market.worker:
        market.worker.join(30)
        assert not market.worker.is_alive()
