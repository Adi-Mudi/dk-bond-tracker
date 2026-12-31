"""The registries are asked politely: few questions at once, a wait when one says "too many", and an end when it stays closed."""

import io
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "config/scripts"))
import ask_web
import check_origin


@pytest.fixture
def web(monkeypatch):
    """A false registry with a false clock: say(answers) sets what comes, one after the other; a number is an error."""
    monkeypatch.setattr(ask_web, "HOSTS", {})
    seen = {"asked": [], "clock": 0.0, "answers": []}

    def sleep(seconds):
        seen["clock"] += seconds

    def urlopen(request, timeout):
        seen["asked"].append((request.full_url, seen["clock"]))
        said = seen["answers"].pop(0) if len(seen["answers"]) > 1 else seen["answers"][0]
        if isinstance(said, bytes):
            return io.BytesIO(said)
        if isinstance(said, OSError):
            raise said
        code, after = said if isinstance(said, tuple) else (said, None)
        raise urllib.error.HTTPError(request.full_url, code, "no", {"Retry-After": after} if after else {}, None)

    monkeypatch.setattr(ask_web.time, "sleep", sleep)
    monkeypatch.setattr(ask_web.time, "monotonic", lambda: seen["clock"])
    monkeypatch.setattr(ask_web.urllib.request, "urlopen", urlopen)
    return seen


def test_too_many_questions_wait_and_then_get_their_answer(web):
    web["answers"] = [(429, "17"), 503, b"page"]
    assert ask_web.get("https://a.org/x") == b"page"
    assert [round(clock) for _, clock in web["asked"]] == [0, 17, 27]


def test_a_wait_is_never_longer_than_a_minute_and_a_date_is_no_number(web):
    web["answers"] = [(429, "9000"), (429, "Wed, 21 Oct 2026 07:28:00 GMT"), b"page"]
    assert ask_web.get("https://a.org/x") == b"page"
    assert [round(clock) for _, clock in web["asked"]] == [0, 60, 70]


def test_a_missing_page_is_an_answer_and_a_refused_one_is_not(web):
    web["answers"] = [404]
    assert ask_web.get("https://a.org/x") is None
    web["answers"] = [403]
    assert ask_web.get("https://a.org/x", missing=(403, 404)) is None
    with pytest.raises(ask_web.Refused, match="a.org answers 403"):
        ask_web.get("https://a.org/x")
    assert len(web["asked"]) == 3


def test_a_broken_line_is_tried_again(web):
    web["answers"] = [ConnectionResetError(), b"page"]
    assert ask_web.get("https://a.org/x") == b"page"


def test_a_closed_registry_costs_minutes_and_not_hours_and_only_itself(web):
    web["answers"] = [429]
    for one in range(100):
        with pytest.raises(ask_web.Refused):
            ask_web.get(f"https://a.org/{one}")
    assert len(web["asked"]) == ask_web.CLOSED_AFTER * ask_web.TRIES
    assert web["clock"] < 10 * 60
    web["answers"] = [b"page"]
    assert ask_web.get("https://b.org/x") == b"page"


def test_a_refused_package_does_not_stop_the_check_of_the_makers():
    def check(name, version):
        raise ask_web.Refused("pypi.org answers 429")

    assert check_origin.alone(check, "a", "1") == ["a 1: pypi.org answers 429, so its maker is not proved today"]
    assert check_origin.alone(lambda name, version: [], "a", "1") == []
