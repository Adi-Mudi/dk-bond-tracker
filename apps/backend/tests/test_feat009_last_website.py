"""One slow website never holds a whole Fetch (issue 699, rule 1): when all others are ready, it gets 5 seconds more.

The seconds are short here. What a late website did not say is never taken for "no danger" and never for "no such bond"."""

import json
import threading
import time
from contextlib import contextmanager
from decimal import Decimal

import pytest
import web_double
from backend.src.features.sync import service as sync
from backend.src.features.sync.gateways.client import DEADLINE_S, Caller
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared.config import WEBSITES
from backend.src.shared.errors import UpstreamFailed
from sources import engine as real_engine
from stored import ISIN, READY, Phone, bond_a, d, rated, says

FACTS = [name for name, one in READY.items() if one.config.role == "facts"]
ASKED = [name for name, one in READY.items() if one.config.role != "news"]
SHORT, LONG = 0.4, 4.0  # the wait for the last website, and what a test that waits too long would need


@pytest.fixture
def phone(tmp_path, monkeypatch):
    monkeypatch.setattr(sync, "LAST_WEBSITE_S", SHORT)
    monkeypatch.setattr(sync, "PATIENCE_S", LONG)
    return Phone(tmp_path, monkeypatch)


@contextmanager
def silent():
    """An answer that does not come before the test is over."""
    over = threading.Event()
    try:
        yield lambda: over.wait(20) and None
    finally:
        over.set()


def later(seconds, answer):
    """An answer that needs its time."""
    return lambda: time.sleep(seconds) or answer


def timed(work):
    began = time.monotonic()
    return work(), time.monotonic() - began


def outcomes(phone):
    """The raw answers of the newest Fetch."""
    return dict(
        phone.rows(
            "SELECT s.source_code, x.fetch_outcome FROM source_snapshot x JOIN data_source s ON s.id = x.data_source_id"
            " WHERE x.fetch_run_id = (SELECT id FROM fetch_run ORDER BY started_at DESC LIMIT 1)"
        )
    )


def everyone(**changed):
    return {name: bond_a(name) for name in ASKED} | changed


def test_FEAT009_XC48_TC208_the_wait_is_five_seconds_and_a_setting_inside_the_time_of_a_fetch():
    assert WEBSITES["last_website_s"] == sync.LAST_WEBSITE_S == 5.0
    assert sync.LAST_WEBSITE_S < sync.PATIENCE_S < DEADLINE_S


@pytest.mark.parametrize("late", ASKED)
def test_FEAT009_XC48_TC208_one_late_website_holds_the_answer_no_longer_than_its_wait(phone, late):
    with silent() as never:
        found, took = timed(lambda: phone.service(everyone(**{late: never})).look_up(ISIN))
    assert found.facts.coupon_percent == Decimal("9.50")
    assert SHORT * 0.9 <= took < LONG / 2
    asked = outcomes(phone)
    assert asked.pop(READY[late].config.code) == "timeout"
    assert set(asked.values()) == {"ok"} and len(asked) == len(ASKED) - 1


def test_FEAT009_XC48_TC208_the_wait_begins_with_the_last_other_website(phone):
    """Another website needs longer than the whole wait: the late one still gets all of it."""
    slow = later(SHORT * 2, bond_a("bse"))
    with silent() as never:
        _, took = timed(lambda: phone.service(everyone(acuite=never, bse=slow)).look_up(ISIN))
    assert outcomes(phone)["bse"] == "ok"
    assert SHORT * 2.9 <= took < LONG


def test_FEAT009_XC48_TC208_a_website_that_answers_inside_the_wait_still_counts(phone):
    warns = later(SHORT / 2, says("acuite", rated("D", "acuite", d(18))))
    found = phone.service(everyone(acuite=warns)).look_up(ISIN)
    assert (found.rating.grade, outcomes(phone)["acuite"]) == ("D", "ok")


def test_FEAT009_XC48_TC208_a_website_that_failed_does_not_hold_the_others(phone):
    with silent() as never:
        answers = everyone(acuite=never, nse=SourceFailed("server_error"))
        found, took = timed(lambda: phone.service(answers).look_up(ISIN))
    assert found and took < LONG / 2


def test_FEAT009_XC48_TC209_the_late_website_keeps_its_saved_values_and_is_named(phone, log_lines):
    """Acuite gave the warning and is silent now: its D stays on the form and is told as old data."""
    warned = {name: bond_a(name) for name in ASKED if name != "acuite"}
    first = phone.service(warned | {"acuite": says("acuite", rated("D", "acuite", d(18)), series="IV")}).look_up(ISIN)
    assert (first.rating.grade, first.stale) == ("D", False)
    phone.now += phone.step
    with silent() as never:
        found = phone.service(warned | {"acuite": never}).look_up(ISIN)
    assert (found.rating.grade, found.given_by["rating"], found.older) == ("D", "acuite", ("rating",))
    assert (found.facts.series, found.unrated) == ("IV", False)
    assert phone.rows("SELECT count(*) FROM instrument_change") == [(0,)]
    assert phone.rows("SELECT run_outcome, error_detail FROM fetch_run ORDER BY started_at")[-1] == (
        "partial",
        "acuite: timeout",
    )
    told = [json.loads(line) for line in log_lines().splitlines() if "source_blocked" in line]
    assert [(row["source"], row["reason"]) for row in told] == [("acuite", "no answer in time, left out")]


def test_FEAT009_XC48_TC210_a_late_list_never_says_that_there_is_no_such_bond(phone):
    with silent() as never:
        phone.service(everyone(bse=never)).look_up(ISIN)
    assert outcomes(phone)["bse"] == "timeout"


def test_FEAT009_XC48_TC210_without_the_register_nobody_says_not_found(phone):
    with silent() as never, pytest.raises(UpstreamFailed):
        phone.service({"nsdl": never}).look_up(ISIN)


def test_FEAT009_XC48_TC210_when_every_other_website_failed_the_last_one_gets_its_whole_time(phone):
    """A failure is no answer: the one website that is left may be the only one that knows the bond."""
    failed = dict.fromkeys(FACTS, SourceFailed("server_error"))
    late = later(SHORT * 2, bond_a("bse"))
    found = phone.service(failed | {"bse": late}).look_up(ISIN)
    assert found.facts.coupon_percent == Decimal("9.50")


def test_FEAT009_XC48_TC211_the_agencies_are_asked_before_the_wait_begins(phone, monkeypatch):
    """Only websites that name no company for the agencies answered: the agencies still get their turn and their time."""
    monkeypatch.setattr(sync, "NAMING_WAIT_S", SHORT * 2)
    unnamed = {name: None for name in FACTS} | {"nse": bond_a("nse")}
    warns = later(SHORT / 2, says("care", rated("D", "care", d(18))))
    with silent() as never:
        found = phone.service(unnamed | {"indiabondinfo": never, "care": warns}).look_up(ISIN)
    assert found.rating.grade == "D"
    assert outcomes(phone)["indiabondinfo"] == "timeout"


def test_FEAT009_XC48_TC210_the_late_list_goes_on_loading_and_helps_the_next_fetch(phone):
    """The owner does not wait for the list of BSE, and the download is not thrown away."""
    begun, rest = threading.Event(), threading.Event()
    asked = []

    def website(request):
        asked.append(request)
        begun.set()
        rest.wait(10)
        return web_double.Response(200, content=b"[]", headers={"Content-Type": "application/json"})

    bse, caller = real_engine("bse"), Caller(web_double.MockTransport(website))
    page = next(iter(bse.config.pages.values()))

    def load(subject, session):
        caller.get(bse.config, page, {"isin": ISIN}, session._deadline)

    service = phone.service(everyone())
    service._engines["bse"] = type(bse)(bse.config, load, bse.read)
    try:
        assert service.look_up(ISIN)
        assert begun.is_set() and outcomes(phone)["bse"] == "timeout"
    finally:
        rest.set()
    until = time.monotonic() + 5
    while not caller._kept and time.monotonic() < until:
        time.sleep(0.01)
    phone.now += phone.step
    service.look_up(ISIN)
    assert (len(asked), outcomes(phone)["bse"]) == (1, "notFound")
