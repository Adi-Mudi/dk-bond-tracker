"""The day files of NSE with the trades of every security: one file, asked once, checked before it counts (FEAT-248).

NSE gets no more than a person with a browser asks for: the pauses are in market.py, their numbers in source.json."""

import csv
import datetime as dt
import io
import re
import threading
import time
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from backend.src.features.sync.gateways.client import is_approved, is_wall, retry_seconds
from backend.src.features.sync.liquidity import Trade
from backend.src.shared import logging as log
from backend.src.shared import packed, web_client
from backend.src.shared.config import WEBSITES

SOURCE = "nse"
MOST_BYTES: int = WEBSITES["most_day_file_bytes"]
MOST_PLAIN: int = WEBSITES["most_day_file_plain_bytes"]
REFUSED = frozenset({401, 403, 418, 429})
ISIN = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")


class Refused(Exception):
    """NSE does not want to be asked now: nothing more until the pause is over, and no way around it."""

    def __init__(self, seconds: int) -> None:
        super().__init__("refused")
        self.seconds = seconds


class TryAgain(Exception):
    """No whole file came: a time-out, a server fault, no internet or a file that is cut off."""


class Changed(Exception):
    """The file is whole and different from what the engine knows: asking again does not help."""


@dataclass(frozen=True)
class Rules:
    """The block day_files of source.json."""

    address: str
    headers: Mapping[str, str]
    columns: Mapping[str, str]
    other_securities: re.Pattern[str]
    gap_s: int
    rest_after_files: int
    rest_s: int
    retry_wait_s: int
    retries: int
    pause_s: int
    most_pause_s: int
    look_back_days: int
    ask_again_days: int
    ask_again_after_s: int
    out_from_hour: int
    most_without_file: int
    timeout_s: int  # of silence
    whole_s: int  # of one file, however it comes


def load() -> Rules:
    found = packed.read_json(packed.SOURCE / "features/sync/gateways/nse/source.json")
    rules: dict[str, Any] = found["day_files"]
    return Rules(**{**rules, "other_securities": re.compile(rules["other_securities"])}, headers=found["headers"])


class DayFiles:
    """One connection that stays open while the days are read."""

    def __init__(self, rules: Rules, transport: web_client.BaseTransport | None = None) -> None:
        self._rules, self._transport = rules, transport
        self._line = web_client.open_client(transport, rules.headers)

    def close(self) -> None:
        self._line.close()

    def read(self, on: dt.date) -> dict[str, Trade] | None:
        """The trades of the day by ISIN, or None when NSE has no file for it."""
        address = web_client.URL(self._rules.address.format(day=f"{on:%Y%m%d}"))
        if not is_approved(address):
            raise Changed("address not approved")
        status, headers, body = self._ask(address)
        if status in REFUSED:
            told = headers.get("Retry-After")
            raise Refused(retry_seconds(told, self._rules.most_pause_s, self._rules.pause_s))
        if status == 404:
            return None
        if status >= 500:
            raise TryAgain(f"status {status}")
        if status != 200:
            raise Changed(f"status {status}")
        if body.lstrip()[:1] == b"<" and is_wall(body):
            raise Refused(self._rules.pause_s)
        return trades_in(body, on, self._rules)

    def _ask(self, address: web_client.URL) -> tuple[int, web_client.Headers, bytes]:
        status: int | None = None
        end = time.monotonic() + self._rules.whole_s
        # a head that comes drop by drop never reaches the look at the time below: then the line is cut
        cut = threading.Timer(self._rules.whole_s, self._line.close)
        cut.daemon = True
        cut.start()
        try:
            limits = web_client.Timeout(read=self._rules.timeout_s, connect=self._rules.timeout_s)
            with self._line.send(self._line.build_request(address), limits) as answer:
                body = bytearray()
                for chunk in answer.iter_bytes():
                    if time.monotonic() > end:
                        raise TryAgain("too slow")
                    body += chunk
                    if len(body) > MOST_BYTES:
                        raise Changed("size")
                status = answer.status_code
                return status, answer.headers, bytes(body)
        except web_client.HTTPError as error:
            raise TryAgain(type(error).__name__) from error
        finally:
            cut.cancel()
            cut.join()
            if self._line.is_closed:
                self._line = web_client.open_client(self._transport, self._rules.headers)
            log.event(
                "outbound_call",
                failed=status is None or (status >= 400 and status != 404),
                source=SOURCE,
                host=address.host,
                pathTemplate=web_client.URL(self._rules.address).path,
                status=status,
            )


def trades_in(body: bytes, on: dt.date, rules: Rules) -> dict[str, Trade]:
    """The bonds with a trade. A file that is not whole, or of another day, never counts."""
    rows = csv.DictReader(io.StringIO(unpacked(body)))
    names = rules.columns
    if missing := sorted(set(names.values()) - set(rows.fieldnames or ())):
        raise Changed(missing[0])
    found: dict[str, Trade] = {}
    seen = False
    for row in rows:
        if None in row.values():
            raise TryAgain("a line is cut off")
        if row[names["day"]].strip() != on.isoformat():
            raise Changed("another day")
        seen = True
        isin = row[names["isin"]].strip()
        if not ISIN.fullmatch(isin) or rules.other_securities.match(isin):
            continue
        one = trade_of(row, on, names)
        if one.bonds or one.count:
            found[isin] = together(found[isin], one) if isin in found else one
    if not seen:
        raise TryAgain("no line")
    return found


def unpacked(body: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as packed:
            files = [one for one in packed.infolist() if one.filename.lower().endswith(".csv")]
            if len(files) != 1 or files[0].file_size > MOST_PLAIN:
                raise Changed("content of the zip")
            return packed.read(files[0]).decode("utf-8-sig")
    except (zipfile.BadZipFile, EOFError, ValueError, NotImplementedError) as error:
        raise TryAgain("zip") from error


def trade_of(row: Mapping[str, str], on: dt.date, names: Mapping[str, str]) -> Trade:
    bonds, value, count, price = (number(row, names[name]) for name in ("bonds", "value", "count", "price"))
    return Trade(on, int(bonds), int(value * 100), int(count), int(price * 100) or None)


def number(row: Mapping[str, str], name: str) -> Decimal:
    try:
        found = Decimal(row[name].strip() or "0")
    except InvalidOperation as error:
        raise Changed(name) from error
    if not found.is_finite() or found < 0:
        raise Changed(name)
    return found


def together(one: Trade, other: Trade) -> Trade:
    """A bond that stands in two series of one day; the price of the series with more trades."""
    price = max((one, other), key=lambda each: (each.price_minor is not None, each.count)).price_minor
    return Trade(one.on, one.bonds + other.bonds, one.value_minor + other.value_minor, one.count + other.count, price)
