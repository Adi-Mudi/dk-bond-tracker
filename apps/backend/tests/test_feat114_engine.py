"""Sync this bond: one Fetch for a bought bond; its facts stay when the websites fail (FEAT-114)."""

import datetime as dt
import threading

import pytest
from backend.src.features.portfolio import round as refreshes
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared.errors import NoInternet, RateLimited, UpstreamFailed
from portfolio_engine import detail, isin_of, portfolio, website
from portfolio_help import d
from stored import rated
from watchlist_help import tap


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        one.clock, one.asked, one.seen = 1_000.0, [], []
        monkeypatch.setattr(refreshes, "clock", lambda: one.clock)
        monkeypatch.setattr("backend.src.features.sync.market.Market.start", lambda *_: one.seen.append("market"))
        yield one


def refreshed(engine, name="roads", key=None):
    return engine.ask("refreshBondFacts", "POST", f"/bonds/{engine.bond.get(name, 'nothing')}/refresh", key=key)


def new_rating(engine, name="roads"):
    engine.phone.now += dt.timedelta(hours=1)
    engine.websites(website(name, rated("A", "crisil", d("2026-12-20"))))


def test_FEAT088_TC78_new_facts_of_the_websites_show_at_once(engine):
    new_rating(engine)
    body = refreshed(engine).json
    assert (body["state"], body["success"], body["done"], body["total"], body["waitSeconds"]) == (
        "success",
        True,
        1,
        1,
        30,
    )
    assert body["lastFetched"] == "2026-12-30T07:30:00Z"
    told = detail(engine, "roads").json
    assert (told["bond"]["rating"], told["ratingSincePurchase"]["to"]) == ("A", "A")
    assert engine.seen == ["market"]


def test_FEAT088_TC79_the_same_tap_asks_the_websites_once(engine):
    new_rating(engine)
    first = refreshed(engine, key=tap(1))
    runs = engine.rows("SELECT count(*) FROM fetch_run")
    second = refreshed(engine, key=tap(1))
    assert (first.data, second.status_code) == (second.data, 200)
    assert engine.rows("SELECT count(*) FROM fetch_run") == runs


def test_FEAT088_TC80_too_early_says_how_long_to_wait(engine):
    new_rating(engine)
    refreshed(engine)
    engine.clock += 10
    answer = refreshed(engine)
    assert (answer.status_code, answer.headers["Retry-After"]) == (429, "20")
    new_rating(engine, "cement")
    assert refreshed(engine, "cement").status_code == 200  # another bond does not wait
    engine.clock += 20
    new_rating(engine)
    assert refreshed(engine).status_code == 200


def test_FEAT088_TC79_two_taps_at_once_ask_the_websites_once(engine):
    new_rating(engine)
    before = engine.rows("SELECT count(*) FROM fetch_run")[0][0]
    codes, start = [], threading.Barrier(2)

    def send(number):
        start.wait()
        codes.append(refreshed(engine, key=tap(number)).status_code)

    both = [threading.Thread(target=send, args=(number,)) for number in (1, 2)]
    for one in both:
        one.start()
    for one in both:
        one.join()
    assert sorted(codes) == [200, 429]
    assert engine.rows("SELECT count(*) FROM fetch_run") == [(before + 1,)]


def test_FEAT088_TC81_without_an_answer_the_facts_stay(engine):
    before = detail(engine, "roads").json
    engine.websites(everyone=SourceFailed("unreachable"))
    answer = refreshed(engine)
    assert (answer.status_code, answer.json["code"]) == (502, "fetchFailed")
    after = detail(engine, "roads").json
    assert (after["facts"], after["payouts"]) == (before["facts"], before["payouts"])


@pytest.mark.parametrize(("fault", "then"), [(NoInternet, 200), (UpstreamFailed, 429)])
def test_FEAT088_TC82_without_internet_nobody_waits(engine, fault, then):
    """A phone without internet asked no website, so nothing has to rest."""
    faults = [fault()]

    def look_up(isin):
        engine.asked.append(isin)
        if faults:
            raise faults.pop()

    one = refreshes.Refreshes(look_up)
    with pytest.raises(fault):
        one.ask("row", "ISIN", "key 1")
    if then == 200:
        one.ask("row", "ISIN", "key 2")
        assert engine.asked == ["ISIN", "ISIN"]
    else:
        with pytest.raises(RateLimited):
            one.ask("row", "ISIN", "key 2")


def test_FEAT088_TC83_no_website_is_asked_inside_a_write(engine, monkeypatch):
    inside = []
    original = engine.phone.database.__class__._in_together

    def look_up(self, *_):
        inside.append(original(self._database))

    monkeypatch.setattr("backend.src.app.Websites.look_up", look_up)
    engine.start()
    assert refreshed(engine).status_code == 200
    assert inside == [None]


@pytest.mark.parametrize("name", ["finance", "nobody"])
def test_FEAT088_TC84_only_a_bought_bond(engine, name):
    assert refreshed(engine, name).status_code == 404
    assert isin_of("finance") not in engine.asked


@pytest.mark.parametrize("headers", [{"X-DKBT-Nonce": "wrong"}, {"Idempotency-Key": "no key"}])
def test_FEAT088_TC84_a_wrong_header_asks_nobody(engine, monkeypatch, headers):
    monkeypatch.setattr("backend.src.app.Websites.look_up", lambda *_: engine.asked.append(1))
    sent = {**engine.nonce, "Idempotency-Key": tap(1), **headers}
    answer = engine.app.test_client().post(f"/bonds/{engine.bond['roads']}/refresh", headers=sent)
    assert (answer.status_code, engine.asked) == (401 if "X-DKBT-Nonce" in headers else 400, [])
