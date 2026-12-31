import dataclasses
import gzip
import json
import threading
import time

import pytest
import web_double
from backend.src.features.sync.gateways import FOLDER, client
from backend.src.features.sync.gateways.client import DEADLINE_S, Caller, Deadline
from backend.src.features.sync.gateways.config import page
from backend.src.features.sync.rules import SourceFailed
from sources import JSON, Website, engine, reply

WALLED = engine("indiabondinfo").config
CONFIG = dataclasses.replace(WALLED, cut_pause_minutes=0)
PAGE = CONFIG.pages["issuer"]


def call(answer, seconds=30.0, times=1):
    site = Website(answer)
    caller = Caller(web_double.MockTransport(site))
    results = []
    for _ in range(times):
        try:
            results.append(caller.get(CONFIG, PAGE, {"isin": "INE053F09EO6"}, Deadline(seconds)).status)
        except SourceFailed as failure:
            results.append(failure)
    return results, site


def fail(error):
    def answer(request):
        raise error("no", request=request)

    return answer


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (web_double.ConnectError, "unreachable"),
        (web_double.ConnectTimeout, "unreachable"),
        (web_double.ReadError, "unreachable"),
        (web_double.ReadTimeout, "timeout"),
    ],
)
def test_FEAT009_a_network_fault_is_tried_three_times(error, kind):
    (failure,), site = call(fail(error))
    assert (failure.kind, len(site.calls)) == (kind, 3)


@pytest.mark.parametrize(("status", "calls"), [(500, 1), (501, 1), (502, 3), (503, 3), (504, 3)])
def test_FEAT009_a_website_that_is_down_is_a_server_error(status, calls):
    (failure,), site = call(lambda request: web_double.Response(status))
    assert (failure.kind, len(site.calls)) == ("server_error", calls)


def test_FEAT009_XC15_TC136_a_website_that_drops_the_line_for_two_seconds_still_answers(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(client.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(client.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))

    def drops_for_two_seconds(request):
        if now[0] < 102.0:
            raise web_double.ReadError("dropped", request=request)
        return reply({})

    for _ in range(50):
        now[0] = 100.0
        (status,), site = call(drops_for_two_seconds)
        assert status == 200
        assert now[0] <= 106.0
        assert len(site.calls) in (2, 3)


@pytest.mark.parametrize("error", [web_double.ReadError, web_double.WriteError, web_double.RemoteProtocolError])
def test_FEAT009_XC15_TC144_after_a_cut_the_walled_website_is_left_alone_for_three_minutes(monkeypatch, error):
    now, cut, waits = [100.0], [True], []
    monkeypatch.setattr(client.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(client.time, "sleep", waits.append)
    site = Website(lambda request: fail(error)(request) if cut[0] else reply({}))
    caller = Caller(web_double.MockTransport(site))

    def ask(config=WALLED):
        return caller.get(config, PAGE, {"isin": "INE053F09EO6"}, Deadline(30.0)).status

    with pytest.raises(SourceFailed) as first:
        ask()
    assert (first.value.kind, len(site.calls)) == ("unreachable", 1)
    cut[0] = False
    now[0] = 279.0
    with pytest.raises(SourceFailed) as early:
        ask()
    assert (early.value.kind, early.value.retry_after, len(site.calls)) == ("rate_limited", 1, 1)
    assert ask(engine("nsdl").config) == 200
    now[0] = 281.0
    assert (ask(), sum(waits)) == (200, 0)


def test_FEAT009_XC15_TC147_a_cut_and_the_time_after_it_are_never_silent(log_lines):
    caller = Caller(web_double.MockTransport(Website(fail(web_double.ReadError))))
    for _ in range(2):
        with pytest.raises(SourceFailed):
            caller.get(WALLED, PAGE, {"isin": "INE053F09EO6"}, Deadline(30.0))
    warnings = [row for row in map(json.loads, log_lines().splitlines()) if row["event"] == "source_blocked"]
    assert [row["reason"] for row in warnings] == ["line cut", "left alone, not asked"]
    assert {(row["level"], row["source"]) for row in warnings} == {("WARNING", "indiabondinfo")}


@pytest.mark.parametrize("error", [web_double.ConnectError, web_double.ReadTimeout])
def test_FEAT009_XC15_TC145_a_website_that_was_not_reached_is_still_asked_again(quick_waits, error):
    site = Website(fail(error))
    with pytest.raises(SourceFailed):
        Caller(web_double.MockTransport(site)).get(WALLED, PAGE, {"isin": "INE053F09EO6"}, Deadline(30.0))
    assert len(site.calls) == 3


def test_FEAT009_XC37_TC137_a_start_leaves_no_certificate_file(tmp_path, monkeypatch):
    monkeypatch.setattr("certifi.where", lambda: pytest.fail("this call writes a file at each start on the phone"))
    assert Caller()


def test_FEAT009_a_website_that_comes_back_answers():
    answers = iter([web_double.Response(503), web_double.Response(502), reply({})])
    (status,), site = call(lambda request: next(answers))
    assert (status, len(site.calls)) == (200, 3)


@pytest.mark.parametrize("status", [401, 403, 418])
def test_FEAT009_a_refusal_stops_the_website_for_a_day(status, log_lines):
    (first, second), site = call(lambda request: web_double.Response(status), times=2)
    assert (first.kind, second.kind, len(site.calls)) == ("blocked", "blocked", 1)
    assert 86_000 < second.retry_after <= 86_400
    assert '"event": "source_blocked"' in log_lines()


def test_FEAT009_a_block_page_that_says_ok_is_blocked():
    page = b"<html><title>Access Denied</title></html>"
    (failure,), _ = call(lambda request: web_double.Response(200, content=page, headers={"Content-Type": "text/html"}))
    assert failure.kind == "blocked"


@pytest.mark.parametrize("status", [400, 404, 410])
def test_FEAT009_a_moved_page_is_layout_changed(status):
    (failure,), site = call(lambda request: web_double.Response(status))
    assert (failure.kind, len(site.calls)) == ("layout_changed", 1)


def test_FEAT009_a_page_of_another_type_is_layout_changed():
    page = {"content": b"<html>new site</html>", "headers": {"Content-Type": "text/html"}}
    (failure,), _ = call(lambda request: web_double.Response(200, **page))
    assert (failure.kind, failure.field) == ("layout_changed", "content type")


@pytest.mark.parametrize("packed", [False, True])
def test_FEAT009_a_huge_answer_is_dropped(packed):
    body = b" " * (client.MAX_BYTES + 1)
    headers = {**JSON, "Content-Encoding": "gzip"} if packed else JSON
    content = gzip.compress(body) if packed else body
    (failure,), _ = call(lambda request: web_double.Response(200, content=content, headers=headers))
    assert (failure.kind, failure.field) == ("layout_changed", "size")


@pytest.mark.parametrize(
    "target",
    ["http://www.indiabondinfo.nsdl.com/x", "https://example.org/x", "https://www.indiabondinfo.nsdl.com:8443/x"],
)
def test_FEAT009_a_redirect_to_an_address_that_is_not_approved_is_not_followed(target):
    (failure,), site = call(lambda request: web_double.Response(302, headers={"Location": target}))
    assert (failure.kind, len(site.calls)) == ("config_error", 1)


def test_FEAT009_three_redirects_are_followed_and_not_a_fourth():
    (failure,), site = call(lambda request: web_double.Response(302, headers={"Location": "/again"}))
    assert (failure.kind, len(site.calls)) == ("layout_changed", 4)


def test_FEAT009_a_short_wait_is_waited_out(quick_waits):
    answers = iter([web_double.Response(429, headers={"Retry-After": "2"}), reply({})])
    (status,), site = call(lambda request: next(answers))
    assert (status, len(site.calls)) == (200, 2)
    assert 2 in quick_waits


@pytest.mark.parametrize(("header", "wait"), [("45", 45), (None, 60), ("259200", 86_400), ("not a date", 60)])
def test_FEAT009_a_long_wait_is_given_back_and_no_call_is_made_meanwhile(header, wait):
    headers = {"Retry-After": header} if header else {}
    (first, second), site = call(lambda request: web_double.Response(429, headers=headers), times=2)
    assert (first.kind, first.retry_after) == ("rate_limited", wait)
    assert second.kind == "rate_limited" and len(site.calls) == 1


def test_FEAT009_the_third_refusal_for_speed_is_a_block():
    (failure,), site = call(lambda request: web_double.Response(429, headers={"Retry-After": "1"}))
    assert (failure.kind, len(site.calls)) == ("blocked", 3)


def test_FEAT009_the_speed_limit_of_the_configuration_file_holds():
    limit = CONFIG.requests_per_minute
    results, site = call(lambda request: reply({}), times=limit + 1)
    assert results[:limit] == [200] * limit and len(site.calls) == limit
    assert results[limit].kind == "rate_limited" and 0 < results[limit].retry_after <= 60


def test_FEAT009_a_late_website_is_left_at_the_deadline():
    gate = __import__("threading").Event()
    started = time.monotonic()
    (failure,), _ = call(lambda request: (gate.wait(5), reply({}))[1], seconds=0.3)
    took = time.monotonic() - started
    gate.set()
    assert failure.kind == "timeout" and took < 1.0


def together(caller, config, count, seconds=5.0):
    results = []

    def one():
        try:
            results.append(caller.get(config, PAGE, {"isin": "INE053F09EO6"}, Deadline(seconds)).status)
        except SourceFailed as failure:
            results.append(failure.kind)

    threads = [threading.Thread(target=one) for _ in range(count)]
    [thread.start() for thread in threads]
    [thread.join() for thread in threads]
    return results


def test_FEAT009_calls_at_the_same_moment_share_the_speed_limit(quick_waits):
    slow = dataclasses.replace(CONFIG, requests_per_minute=1)
    results = together(Caller(web_double.MockTransport(lambda request: reply({}))), slow, 3, seconds=150)
    assert results == [200, 200, 200]
    assert sorted(round(wait) for wait in quick_waits if wait) == [60, 120]


def test_FEAT009_a_late_call_keeps_its_place_until_it_ends():
    running, most = [], []

    def answer(request):
        running.append(1)
        most.append(len(running))
        time.sleep(0.25)
        running.pop()
        return reply({})

    caller = Caller(web_double.MockTransport(answer))
    assert together(caller, CONFIG, 1, seconds=0.1) == ["timeout"]
    assert together(caller, CONFIG, 2, seconds=2) == [200, 200]
    assert max(most) == 1


@pytest.mark.parametrize("error", [RuntimeError, OSError, ValueError, KeyError, TypeError])
def test_FEAT009_an_unexpected_fault_is_named_at_once(error):
    def answer(request):
        raise error("boom")

    started = time.monotonic()
    (failure,), _ = call(answer, seconds=5)
    assert failure.kind == "unreachable" and time.monotonic() - started < 1


def test_FEAT009_a_wait_of_zero_seconds_is_at_least_one(quick_waits):
    answers = iter([web_double.Response(429, headers={"Retry-After": "0"}), reply({})])
    call(lambda request: next(answers))
    assert 1 in quick_waits


@pytest.mark.parametrize(
    ("page", "kind"),
    [
        (b"<html><title>Access Denied</title>" + b"x" * 25_000, "blocked"),
        (b"<html><title>Error</title><h1>Access Denied</h1>" + b"x" * 25_000, "blocked"),
        (b"<html><h1 class='a'>Access Denied</h1>" + b"x" * 25_000, "blocked"),
        (b"Access Denied", "blocked"),
        (b'{"note": "access denied"}', None),
    ],
)
def test_FEAT009_a_block_page_is_seen_in_any_size_and_type(page, kind):
    (result,), _ = call(lambda request: web_double.Response(200, content=page, headers=JSON))
    assert (result.kind if kind else result) == (kind or 200)


def test_FEAT009_a_long_page_that_only_speaks_of_a_block_is_read():
    config = engine("cdsl").config
    page = b"<html><title>Bond</title><p>access denied</p>" + b"x" * 25_000
    headers = {"Content-Type": "text/html"}
    caller = Caller(web_double.MockTransport(lambda request: web_double.Response(200, content=page, headers=headers)))
    assert caller.get(config, config.pages["summary"], {"isin": "X"}, Deadline(5)).status == 200


def test_FEAT009_only_a_few_answers_are_kept_in_memory():
    kept = dataclasses.replace(PAGE, keep_minutes=60)
    fast = dataclasses.replace(CONFIG, requests_per_minute=600)
    caller = Caller(web_double.MockTransport(lambda request: reply({})))
    for number in range(client.KEPT_ANSWERS + 5):
        caller.get(fast, kept, {"isin": str(number)}, Deadline(5))
    assert len(caller._kept) == client.KEPT_ANSWERS
    assert not caller._downloads


def test_FEAT047_AC3_TC13_a_kept_answer_proves_no_line_and_a_refusal_does():
    kept = dataclasses.replace(PAGE, keep_minutes=60)
    caller = Caller(web_double.MockTransport(lambda request: reply({})))
    first, second = Deadline(5), Deadline(5)
    caller.get(CONFIG, kept, {"isin": "1"}, first)
    assert (first.answered(), first.only_from_memory()) == (True, set())
    caller.get(CONFIG, kept, {"isin": "1"}, second)
    assert (second.answered(), second.only_from_memory()) == (False, {CONFIG.code})
    caller.get(CONFIG, PAGE, {"isin": "1"}, second)
    assert (second.answered(), second.only_from_memory()) == (True, set())
    refused = Deadline(5)
    with pytest.raises(SourceFailed, match="blocked"):
        Caller(web_double.MockTransport(lambda request: web_double.Response(403))).get(
            CONFIG, PAGE, {"isin": "1"}, refused
        )
    assert refused.answered()


def test_FEAT009_kept_answers_have_a_size_limit(monkeypatch):
    monkeypatch.setattr(client, "KEPT_BYTES", 5)
    kept = dataclasses.replace(PAGE, keep_minutes=60)
    caller = Caller(web_double.MockTransport(lambda request: reply({})))
    for number in range(4):
        caller.get(CONFIG, kept, {"isin": str(number)}, Deadline(5))
    assert sum(len(answer.body) for _, answer in caller._kept.values()) <= 5


def test_FEAT009_a_kept_file_wanted_twice_at_once_is_downloaded_once():
    kept = dataclasses.replace(PAGE, keep_minutes=60)

    def slow(request):
        time.sleep(0.2)
        return reply({})

    site = Website(slow)
    caller = Caller(web_double.MockTransport(site))
    ask = [threading.Thread(target=caller.get, args=(CONFIG, kept, {"isin": "1"}, Deadline(5))) for _ in range(3)]
    for one in ask:
        one.start()
    for one in ask:
        one.join(5)
    assert len(site.calls) == 1
    assert not caller._downloads


@pytest.mark.parametrize("seconds", [0, -1, 13, 999])
def test_FEAT009_a_reading_time_outside_the_limit_is_a_configuration_error(seconds):
    with pytest.raises(SourceFailed) as failed:
        page("one", {"kind": "json", "path": "/a", "read_timeout_s": seconds}, "https://nsdl.com")
    assert (failed.value.kind, failed.value.field) == ("config_error", "pages.one.read_timeout_s")


def test_FEAT009_a_phone_without_a_free_thread_leaves_no_website_locked(monkeypatch):
    caller = Caller(web_double.MockTransport(lambda request: reply({})))

    def no_thread(self):
        raise RuntimeError("can't start new thread")

    with monkeypatch.context() as broken:
        broken.setattr(threading.Thread, "start", no_thread)
        with pytest.raises(SourceFailed) as failed:
            caller.get(CONFIG, PAGE, {"isin": "A"}, Deadline(2))
    assert failed.value.kind == "unreachable"
    assert caller.get(CONFIG, PAGE, {"isin": "A"}, Deadline(2)).status == 200


def test_FEAT009_a_refusal_also_stops_the_call_that_is_already_waiting():
    calls = []

    def answer(request):
        calls.append(1)
        time.sleep(0.2)
        return web_double.Response(403) if len(calls) == 1 else reply({})

    assert together(Caller(web_double.MockTransport(answer)), CONFIG, 2) == ["blocked", "blocked"]
    assert len(calls) == 1


def test_FEAT009_a_passed_deadline_is_a_timeout_not_a_speed_limit():
    (failure,), site = call(lambda request: reply({}), seconds=0)
    assert (failure.kind, len(site.calls)) == ("timeout", 0)


@pytest.mark.parametrize("name", sorted(folder.parent.name for folder in FOLDER.glob("*/source.json")))
def test_FEAT009_a_silent_page_leaves_time_for_a_second_try(name):
    for one in engine(name).config.pages.values():
        longest_pause = engine(name).config.waits.retry
        assert DEADLINE_S - one.read_timeout_s - longest_pause >= 10


def test_FEAT009_a_page_that_hangs_once_answers_at_the_second_try():
    def answer(request):
        if len(site.calls) == 1:
            raise web_double.ReadTimeout("silent", request=request)
        return reply({})

    site = Website(answer)
    assert Caller(web_double.MockTransport(site)).get(CONFIG, PAGE, {"isin": "A"}, Deadline(5)).status == 200
    assert len(site.calls) == 2


def test_FEAT009_after_the_answer_no_new_call_begins():
    site = Website(lambda request: reply({}))
    deadline = Deadline(5)
    deadline.closed = True
    with pytest.raises(SourceFailed) as failed:
        Caller(web_double.MockTransport(site)).get(CONFIG, PAGE, {"isin": "1"}, deadline)
    assert failed.value.kind == "timeout"
    assert not site.calls


def test_FEAT009_XC15_TC141_after_the_answer_no_new_wait_begins(quick_waits):
    deadline = Deadline(30.0)

    def drops_as_the_answer_goes_out(request):
        deadline.closed = True
        raise web_double.ReadError("dropped", request=request)

    site = Website(drops_as_the_answer_goes_out)
    with pytest.raises(SourceFailed):
        Caller(web_double.MockTransport(site)).get(CONFIG, PAGE, {"isin": "INE053F09EO6"}, deadline)
    assert (sum(quick_waits), len(site.calls)) == (0, 1)


def test_FEAT009_a_redirect_to_another_website_does_not_say_where_it_came_from():
    came_from = []

    def answer(request):
        came_from.append(request.headers.get("Referer"))
        there = {"Location": "https://nsdl.com/a"}
        return web_double.Response(302, headers=there) if len(came_from) == 1 else reply({})

    config = dataclasses.replace(CONFIG, headers={"Referer": "https://www.indiabondinfo.nsdl.com/"})
    Caller(web_double.MockTransport(answer)).get(config, PAGE, {"isin": "1"}, Deadline(5))
    assert came_from == ["https://www.indiabondinfo.nsdl.com/", None]


@pytest.mark.parametrize("told", ["soon", "Wed, 99 Foo 2026", ""])
def test_FEAT009_a_wait_that_cannot_be_read_is_one_minute(told):
    assert client.retry_seconds(told, 86_400, 60) == 60


def test_FEAT009_a_lookup_does_not_wait_past_its_time_for_a_running_download():
    kept = dataclasses.replace(PAGE, keep_minutes=60)
    begun, release = threading.Event(), threading.Event()

    def slow(request):
        begun.set()
        release.wait(5)
        return reply({})

    caller = Caller(web_double.MockTransport(slow))
    first = threading.Thread(target=caller.get, args=(CONFIG, kept, {"isin": "1"}, Deadline(5)))
    first.start()
    try:
        assert begun.wait(5)
        with pytest.raises(SourceFailed) as failed:
            caller.get(CONFIG, kept, {"isin": "1"}, Deadline(0.1))
        assert (failed.value.kind, failed.value.field) == ("timeout", "deadline")
        assert len(caller._downloads) == 1
    finally:
        release.set()
        first.join(5)
    assert not caller._downloads


def test_FEAT009_a_not_found_answer_is_not_kept():
    kept = dataclasses.replace(PAGE, keep_minutes=60)
    config = dataclasses.replace(CONFIG, not_found_status=404, not_found_text="none")
    site = Website(lambda request: web_double.Response(404, content=b"none"))
    caller = Caller(web_double.MockTransport(site))
    for _ in range(2):
        assert caller.get(config, kept, {"isin": "1"}, Deadline(5)).status == 404
    assert len(site.calls) == 2
