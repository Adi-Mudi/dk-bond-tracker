"""Who waits how long and who repeats: one plan, one side (kit audit, line 21)."""

import collections
import contextlib
import dataclasses
import itertools
import json
import runpy
import shutil
import sqlite3
import subprocess
import sys

import pytest
import web_double
from backend.src.app import Websites
from backend.src.features.sync import market_store, storing
from backend.src.features.sync.gateways import FOLDER
from backend.src.features.sync.gateways.client import APPROVED_HOSTS, Caller, Deadline
from backend.src.features.sync.gateways.config import load, page
from backend.src.features.sync.gateways.nse import day_files
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared import web_client
from backend.src.shared.db import HEALTH_WAIT, Database
from backend.src.shared.errors import UpstreamFailed
from sources import ROOT, Website, engine, reply
from stored import CHANGELOG, copy_ready

NAMES = sorted(file.parent.name for file in FOLDER.glob("*/source.json"))
CONFIG = dataclasses.replace(engine("indiabondinfo").config, cut_pause_minutes=0, requests_per_minute=600)
PAGE = CONFIG.pages["issuer"]
problems = runpy.run_path(str(ROOT / "config/scripts/check_time_plan.py"))["problems"]


def ask_often(answer, times, config=CONFIG):
    site = Website(answer)
    caller = Caller(web_double.MockTransport(site))
    for number in range(times):
        try:
            caller.get(config, PAGE, {"isin": str(number)}, Deadline(30.0))
        except SourceFailed as failure:
            assert failure.kind == "server_error"
    return len(site.calls)


@pytest.mark.parametrize("calls", [1, 10, 100, 400])
def test_FEAT009_XC15_TC192_the_repeats_add_at_most_a_tenth_and_the_reserve(quick_waits, calls):
    asked = ask_often(lambda request: web_double.Response(503), calls)
    assert calls < asked <= calls + calls // 10 + 2


def test_FEAT009_XC15_TC192_answers_do_not_save_up_more_than_two_repeats(quick_waits):
    seen = []

    def down_after_a_hundred(request):
        seen.append(1)
        return reply({}) if len(seen) <= 100 else web_double.Response(503)

    assert ask_often(down_after_a_hundred, 105) == 105 + 2


def test_FEAT009_XC15_TC192_each_website_has_its_own_repeats(quick_waits):
    site = Website(lambda request: web_double.Response(503))
    caller = Caller(web_double.MockTransport(site))
    for code in ("one", "one", "two"):
        with pytest.raises(SourceFailed):
            caller.get(dataclasses.replace(CONFIG, code=code), PAGE, {"isin": "A"}, Deadline(30.0))
    assert len(site.calls) == 3 + 1 + 3


def test_FEAT009_XC15_TC192_without_a_repeat_left_a_short_wait_goes_to_the_app(quick_waits):
    site = Website(lambda request: web_double.Response(503))
    caller = Caller(web_double.MockTransport(site))
    with pytest.raises(SourceFailed):
        caller.get(CONFIG, PAGE, {"isin": "A"}, Deadline(30.0))
    site.answer = lambda request: web_double.Response(429, headers={"Retry-After": "2"})
    with pytest.raises(SourceFailed) as failed:
        caller.get(CONFIG, PAGE, {"isin": "B"}, Deadline(30.0))
    assert (failed.value.kind, failed.value.retry_after, len(site.calls)) == ("rate_limited", 2, 4)


@pytest.fixture
def stored(tmp_path):
    copy_ready(tmp_path / "bonds.db")
    return Database(tmp_path / "bonds.db", CHANGELOG)


def one_tap(database, site):
    """The app was closed: a new start with one Fetch, which is stored like every Fetch."""
    caller = Caller(web_double.MockTransport(site), storing.repeats_left(database))
    began = storing.now()
    with contextlib.suppress(SourceFailed):
        caller.get(CONFIG, PAGE, {"isin": "A"}, Deadline(30.0))
    storing.FetchStore(database).keep_run(storing.Fetched("INE000X07011", began, {}, "isinEntry"), "fetchFailed")


@pytest.mark.parametrize("taps", [1, 6, 25])
def test_FEAT009_XC15_TC192_a_new_start_before_each_tap_adds_a_tenth_too(quick_waits, stored, taps):
    site = Website(lambda request: web_double.Response(503))
    for _ in range(taps):
        one_tap(stored, site)
    assert taps < len(site.calls) <= taps + taps // 10 + 2


def test_FEAT009_XC15_TC192_a_website_that_answers_only_the_repeat_stays_inside_the_tenth(quick_waits, stored):
    turns = itertools.count()
    site = Website(lambda request: reply({}) if next(turns) % 2 else web_double.Response(503))
    for _ in range(40):
        one_tap(stored, site)
    assert len(site.calls) <= 40 + 4 + 2


def test_FEAT009_XC15_TC192_only_a_real_call_earns_a_repeat(quick_waits, stored):
    """The limit of a minute, a day of rest and a kept list ask nobody, so they earn nothing."""
    slow = dataclasses.replace(CONFIG, requests_per_minute=6)
    site = Website(lambda request: web_double.Response(503))
    for _ in range(4):
        caller = Caller(web_double.MockTransport(site), storing.repeats_left(stored))
        for number in range(10):
            with contextlib.suppress(SourceFailed):
                caller.get(slow, PAGE, {"isin": str(number)}, Deadline(5.0))
    first_calls = 4 * 6 - 2
    assert len(site.calls) <= first_calls + first_calls // 10 + 2


@pytest.mark.parametrize("plain", [0, 9])
def test_FEAT009_XC15_TC192_each_address_of_a_repeat_counts(quick_waits, plain):
    """A page that sends on to a second address costs two calls, so its repeat costs two as well."""

    def answer(request):
        if "/end" in str(request.url):
            return web_double.Response(503)
        if "plain" in str(request.url):
            return reply({})
        return web_double.Response(302, headers={"Location": f"{PAGE.base_url}/end"})

    site, taps = Website(answer), 100
    open_end = dataclasses.replace(CONFIG, requests_per_minute=5000)
    caller = Caller(web_double.MockTransport(site))
    for _ in range(taps):
        for _ in range(plain):
            caller.get(open_end, PAGE, {"isin": "plain"}, Deadline(30.0))
        with contextlib.suppress(SourceFailed):
            caller.get(open_end, PAGE, {"isin": "INE000X07011"}, Deadline(30.0))
    first_calls = taps * (plain + 2)
    assert first_calls < len(site.calls) <= first_calls + first_calls // 10 + 2 * 2


def test_FEAT009_XC15_TC192_twenty_real_calls_bring_the_whole_reserve_back(quick_waits, stored):
    down, up = Website(lambda request: web_double.Response(503)), Website(lambda request: reply({}))
    one_tap(stored, down)
    caller = Caller(web_double.MockTransport(up), storing.repeats_left(stored))
    for number in range(19):
        caller.get(CONFIG, PAGE, {"isin": str(number)}, Deadline(30.0))
    assert storing.repeats_left(stored)[CONFIG.code].take() is False
    caller.get(CONFIG, PAGE, {"isin": "20"}, Deadline(30.0))
    again = storing.repeats_left(stored)[CONFIG.code]
    assert [again.take() for _ in range(3)] == [True, True, False]


def test_FEAT009_XC15_TC192_the_app_itself_loads_what_the_last_start_left(quick_waits, stored):
    asked = []
    for _ in range(3):
        site = Website(lambda request: web_double.Response(503))
        with pytest.raises(UpstreamFailed):
            Websites(stored, web_double.MockTransport(site)).look_up("INE000X07011")
        asked.append(collections.Counter(str(call.url) for call in site.calls))
    assert set(asked[0].values()) >= {3}
    assert set(asked[1].values()) == set(asked[2].values()) == {1}


def test_FEAT009_XC15_TC192_good_answers_need_no_note(quick_waits, stored):
    one_tap(stored, Website(lambda request: reply({})))
    with stored.read() as conn:
        assert conn.execute("SELECT count(*) FROM data_source WHERE last_error_code IS NOT NULL").fetchone()[0] == 0


def test_FEAT009_XC15_TC192_a_repeat_that_cannot_be_noted_is_not_made(quick_waits, stored, monkeypatch):
    def full_phone(*_):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(market_store, "note_repeats", full_phone)
    site = Website(lambda request: web_double.Response(503))
    with pytest.raises(SourceFailed):
        Caller(web_double.MockTransport(site), storing.repeats_left(stored)).get(
            CONFIG, PAGE, {"isin": "A"}, Deadline(30.0)
        )
    assert len(site.calls) == 1


def test_FEAT009_XC15_TC192_every_website_has_a_row_for_its_reserve(stored):
    assert {engine(name).config.code for name in NAMES} <= storing.repeats_left(stored).keys()


def test_FEAT009_XC15_TC192_the_pages_of_nse_leave_the_pause_of_its_files_alone(quick_waits, stored):
    site = Website(lambda request: web_double.Response(503))
    caller = Caller(web_double.MockTransport(site), storing.repeats_left(stored))
    for number in range(11):
        with pytest.raises(SourceFailed):
            caller.get(dataclasses.replace(CONFIG, code="nse"), PAGE, {"isin": str(number)}, Deadline(30.0))
    with stored.read() as conn:
        assert market_store.pause_of(conn) == market_store.Pause(0, 0, refused=False)
    assert len(site.calls) == 11 + 1


@pytest.mark.parametrize(
    "limits", [None, web_double.Timeout(read=None, connect=5), web_double.Timeout(read=5, connect=None)]
)
def test_FEAT009_XC45_TC193_a_call_without_a_time_limit_is_refused(limits):
    site = Website(lambda request: reply({}))
    client = web_client.open_client(web_double.MockTransport(site))
    question = client.build_request("https://nsdl.com/a")
    with pytest.raises(web_client.NoTimeLimit):
        client.send(question, limits)
    assert not site.calls
    with client.send(question, web_client.Timeout(read=5, connect=5)) as answer:
        assert answer.status_code == 200


def test_FEAT009_XC45_TC193_every_caller_uses_the_client_that_refuses():
    files = day_files.DayFiles(day_files.load())
    assert isinstance(files._line, web_client.Client)
    assert isinstance(Caller()._http, web_client.Client)
    files.close()


@pytest.mark.parametrize("given", [{}, {"read_timeout_s": None}, {"read_timeout_s": "10"}])
@pytest.mark.parametrize("kind", ["json", "file"])
def test_FEAT009_XC45_TC193_a_page_without_a_reading_time_is_refused(kind, given):
    with pytest.raises(SourceFailed) as failed:
        page("one", {"kind": kind, "path": "/a", **given}, "https://nsdl.com")
    assert (failed.value.kind, failed.value.field) == ("config_error", "pages.one.read_timeout_s")


def test_FEAT009_XC45_TC194_the_steps_of_every_path_fit_into_its_time():
    assert problems(ROOT) == []


@pytest.fixture
def copy(tmp_path):
    wanted = [ROOT / "design/nfr/nfr-design.json", ROOT / "config/settings/app/app-settings.json"]
    wanted += [ROOT / "db/on-device/connection_pragmas.sql", ROOT / "apps/backend/src/shared/db/__init__.py"]
    wanted += [ROOT / "apps/backend/src/features/sync" / name for name in ("round.py", "market.py")]
    wanted += [ROOT / "apps/backend/src/shared/config/engine-settings.json", *FOLDER.glob("*/source.json")]
    for file in wanted:
        there = tmp_path / file.relative_to(ROOT)
        there.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, there)
    return tmp_path


@pytest.mark.parametrize(
    ("file", "old", "new", "said"),
    [
        ("apps/backend/src/shared/config/engine-settings.json", '"deadline_s": 24.0', '"deadline_s": 30.0', "30000 ms"),
        ("apps/backend/src/shared/db/__init__.py", "READ_WAIT =", "READ_PATIENCE =", "is not there"),
        ("config/settings/app/app-settings.json", '"save": 10000', '"save": 10000, "x": 1', "wait_ms.x"),
        ("design/nfr/nfr-design.json", '"later": "FEAT-163"', '"note": ""', "no step"),
        ("db/on-device/connection_pragmas.sql", "busy_timeout = 5000", "busy_timeout = 9000", "9000 ms"),
    ],
)
def test_FEAT009_XC45_TC194_a_time_that_does_not_fit_is_found(copy, file, old, new, said):
    text = (copy / file).read_text(encoding="utf-8")
    assert old in text
    (copy / file).write_text(text.replace(old, new), encoding="utf-8")
    assert any(said in one for one in problems(copy))


def test_FEAT009_XC45_TC194_steps_that_are_together_too_long_are_found(copy):
    settings, plan = copy / "config/settings/app/app-settings.json", copy / "design/nfr/nfr-design.json"
    row = json.loads(settings.read_text(encoding="utf-8"))
    row["wait_ms"]["fetch"] = 28000
    settings.write_text(json.dumps(row), encoding="utf-8")
    text = plan.read_text(encoding="utf-8").replace('"ms": 30000,', '"ms": 28000,')
    plan.write_text(text, encoding="utf-8")
    assert problems(copy) == ["fetch: its steps wait 29000 ms together, more than 28000 ms"]


def test_FEAT009_XC45_TC194_a_read_and_the_health_check_wait_shorter_than_a_save(tmp_path):
    copy_ready(tmp_path / "bonds.db")
    database = Database(tmp_path / "bonds.db", CHANGELOG)

    def wait(conn):
        return conn.execute("PRAGMA busy_timeout").fetchone()[0]

    with database.read() as reading:
        assert wait(reading) == 2000
    with database.write() as writing:
        assert wait(writing) == 5000
    assert HEALTH_WAIT.endswith(" = 1000")


def test_FEAT009_XC45_TC195_the_approved_websites_are_exactly_those_of_the_configuration_files():
    used = {web_client.URL(one.base_url).host for name in NAMES for one in load(FOLDER / name).pages.values()}
    used.add(web_client.URL(day_files.load().address).host)
    assert used == APPROVED_HOSTS


def test_FEAT009_XC45_TC195_no_code_names_a_website_or_an_element_of_a_page():
    for file in [*FOLDER.glob("*.py"), *FOLDER.glob("*/*.py")]:
        code = file.read_text(encoding="utf-8")
        assert not [host for host in APPROVED_HOSTS if host in code], file
    for name in NAMES:
        for file in (FOLDER / name).glob("*.py"):
            code = file.read_text(encoding="utf-8")
            assert not [one for one in ("div", "span", "select", "h1") if f'"{one}"' in code], file


def test_FEAT009_XC15_TC192_the_start_of_the_engine_does_not_load_the_web_client():
    """It costs a tenth of a second here and more on a phone; the first Fetch loads it."""
    paths = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]
    asked = f"import sys; sys.path[:0] = {paths}; import backend.src.app; print('requests' in sys.modules, 'urllib3' in sys.modules)"
    told = subprocess.run([sys.executable, "-c", asked], capture_output=True, text=True, check=True)  # noqa: S603 - our own words
    assert told.stdout == "False False\n"
