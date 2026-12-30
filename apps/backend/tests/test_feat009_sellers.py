import datetime as dt
import json
from decimal import Decimal

import pytest
import web_double
from backend.src.features.sync.gateways import FOLDER, load_engine
from backend.src.features.sync.gateways.client import Caller
from backend.src.features.sync.rules import Rating, SourceFacts, SourceFailed, Subject
from backend.src.shared import logging as log
from sources import SAMPLES, Website, ask, reply
from stored import first_fetch

TODAY = dt.date(2026, 12, 25)
LOW = "INE04UP07162"
UNKNOWN = "INE000A00006"
PAGES = {
    ("indiabonds", "monthly", "INE05F407EC8"): (
        "10.25",
        "monthly",
        True,
        "2029-03-25",
        [("acuite", "A-", "2026-09-21")],
    ),
    ("indiabonds", "low_rating", LOW): ("12.5", "monthly", True, "2029-03-18", [("other", "C", "2026-08-20")]),
    ("indiabonds", "on_sale", "INE348L07415"): ("9", "monthly", True, "2028-12-18", [("care", "AA-", "2026-12-10")]),
    ("indiabonds", "perpetual", "INE476A08092"): (
        "8.3",
        "annual",
        False,
        None,
        [("indiaRatings", "AA+", "2025-08-13"), ("crisil", "AA+", "2021-09-28")],
    ),
    ("indiabonds", "unsecured", "INE153A08113"): (
        "7.87",
        "halfYearly",
        False,
        "2032-12-01",
        [("care", "AAA(CE)", "2026-12-15"), ("indiaRatings", "AAA(CE)", "2026-08-18")],
    ),
    ("grip", "yearly", "INE148I07WI6"): (
        "9.9",
        "annual",
        None,
        "2028-03-19",
        [("icra", "AA+", None), ("crisil", "AA+", None)],
    ),
    ("grip", "two_agencies", "INE153A08113"): (
        "7.87",
        "halfYearly",
        None,
        "2032-12-01",
        [("indiaRatings", "AAA(CE)", None), ("care", "AAA(CE)", None)],
    ),
    ("grip", "low_rating", LOW): ("12.5", "monthly", None, "2029-03-18", [("other", "BBB", None)]),
    ("ezbond", "low_rating", LOW): ("12.5", "monthly", True, "2029-03-18", [("other", "BBB", "2026-02-18")]),
    ("ezbond", "yearly", "INE053F07BC1"): ("8.35", "annual", True, "2029-03-13", [("care", "AAA", "2019-02-25")]),
    ("goldenpi", "matured", "INE721A08CC0"): ("10.65", "annual", False, None, [("care", "AA+", None)]),
    ("goldenpi", "yearly", "INE774D07UG8"): ("7.45", "annual", True, None, [("indiaRatings", "AAA", "2024-10-09")]),
    ("goldenpi", "monthly", "INE08XP07522"): ("12.5", "monthly", True, None, [("acuite", "BBB+", "2026-07-06")]),
}
CHANGED = [
    ("indiabonds", "monthly", "INE05F407EC8", "isin-number"),
    ("indiabonds", "monthly", "INE05F407EC8", "rating_change"),
    ("indiabonds", "monthly", "INE05F407EC8", "1-cre-div"),
    ("indiabonds", "monthly", "INE05F407EC8", "Interest Payment Frequency"),
    ("indiabonds", "monthly", "INE05F407EC8", "Coupon Rate"),
    ("indiabonds", "monthly", "INE05F407EC8", "Maturity after"),
    ("indiabonds", "monthly", "INE05F407EC8", "Issuer Details"),
    ("indiabonds", "monthly", "INE05F407EC8", "Credit Outlook"),
    ("grip", "yearly", "INE148I07WI6", "Key facts"),
    ("grip", "yearly", "INE148I07WI6", "Key terms"),
    ("grip", "yearly", "INE148I07WI6", ">Maturity<"),
    ("ezbond", "yearly", "INE053F07BC1", "Essentials"),
    ("ezbond", "yearly", "INE053F07BC1", "Current Rating"),
    ("ezbond", "yearly", "INE053F07BC1", "Rating Agency"),
    ("goldenpi", "yearly", "INE774D07UG8", "Rating Agency"),
    ("goldenpi", "yearly", "INE774D07UG8", "Credit Rating"),
    ("goldenpi", "yearly", "INE774D07UG8", "Payout Mechanism"),
]


def page(name, sample):
    return (SAMPLES / name / f"{sample}__bond.html").read_text(encoding="utf-8")


def html(body, status=200):
    return web_double.Response(status, content=body.encode(), headers={"Content-Type": "text/html"})


def website(name, sample, body=None):
    def answer(request):
        path = request.url.path
        if path == "/matching-securities/":
            return reply(json.loads((SAMPLES / name / f"{sample}__search.json").read_text(encoding="utf-8")))
        if path == "/sitemap.xml":
            listed = (SAMPLES / name / "list.xml").read_bytes()
            return web_double.Response(200, content=listed, headers={"Content-Type": "application/xml"})
        return html(body or page(name, sample))

    return answer


def facts_of(name, sample, isin):
    return ask(name, Subject(isin), website(name, sample))[0]


@pytest.mark.parametrize(("name", "sample", "isin"), PAGES)
def test_FEAT009_XC40_TC158_every_kind_of_page_is_read(name, sample, isin):
    coupon, pays, secured, ends, ratings = PAGES[(name, sample, isin)]
    facts, site = ask(name, Subject(isin), website(name, sample))
    assert (facts.isin, facts.source) == (isin, name)
    assert (facts.coupon_percent, facts.payout_cycle, facts.secured) == (Decimal(coupon), pays, secured)
    assert str(facts.maturity_on) == str(ends)
    assert [(one.agency, one.grade, one.rated_on and str(one.rated_on)) for one in facts.ratings] == ratings
    assert facts.company
    assert facts.unrated is None
    assert {call.headers["User-Agent"] for call in site.calls} == {"DK Bond Alert (Android app)"}


def test_FEAT009_XC40_TC158_the_next_interest_day_of_a_bond_on_sale_is_read():
    facts = facts_of("indiabonds", "on_sale", "INE348L07415")
    assert (facts.credit_day, facts.interest_on) == (27, (dt.date(2027, 1, 27),))


@pytest.mark.parametrize(
    ("name", "answer"),
    [
        ("indiabonds", website("indiabonds", "not_found")),
        ("grip", lambda request: html("<title>Page Not Found | Grip Invest</title>", 404)),
        ("ezbond", website("ezbond", "yearly")),
        ("goldenpi", website("goldenpi", "not_found")),
    ],
)
def test_FEAT009_XC40_TC159_an_unknown_bond_is_not_found(name, answer):
    assert ask(name, Subject(UNKNOWN), answer)[0] is None


@pytest.mark.parametrize(("name", "sample", "isin", "words"), CHANGED)
def test_FEAT009_XC40_TC159_a_changed_page_is_a_failure(name, sample, isin, words):
    body = page(name, sample)
    assert words in body
    with pytest.raises(SourceFailed) as failed:
        ask(name, Subject(isin), website(name, sample, body.replace(words, "<b>new</b>")))
    assert failed.value.kind == "layout_changed"


@pytest.mark.parametrize(("name", "sample", "isin"), PAGES)
def test_FEAT009_XC40_TC159_the_page_of_another_bond_is_refused(name, sample, isin):
    body = page(name, sample).replace(isin, "INE999Z07999")
    with pytest.raises(SourceFailed):
        ask(name, Subject(isin), website(name, sample, body))


@pytest.mark.parametrize("name", ["indiabonds", "grip", "ezbond", "goldenpi"])
def test_FEAT009_XC40_TC159_a_fault_of_the_website_is_a_failure(name):
    with pytest.raises(SourceFailed) as failed:
        ask(name, Subject(LOW), lambda request: html("", 503))
    assert failed.value.kind == "server_error"


def test_FEAT009_XC40_TC161_the_sign_in_page_is_named_and_the_website_left_alone(monkeypatch):
    events = []
    monkeypatch.setattr(log, "event", lambda name, **fields: events.append((name, fields)))
    body = page("indiabonds", "sign_in")
    assert "AAA" in body
    assert "Tata Motors" in body
    site = Website(website("indiabonds", "perpetual", body))
    caller = Caller(web_double.MockTransport(site))
    engine = load_engine(FOLDER / "indiabonds")
    for _ in range(2):
        with pytest.raises(SourceFailed) as failed:
            engine.look_up(Subject("INE476A08092"), caller)
        assert failed.value.kind == "blocked"
    assert len(site.calls) == 2
    assert ("source_blocked", {"source": "indiabonds", "reason": "sign-in page"}) in events


def test_FEAT009_XC40_TC161_the_cookies_of_the_website_are_kept():
    def answer(request):
        given = website("indiabonds", "perpetual")(request)
        given.headers["Set-Cookie"] = "visit=1; Path=/"
        return given

    site = ask("indiabonds", Subject("INE476A08092"), answer)[1]
    assert [call.headers.get("Cookie") for call in site.calls] == [None, "visit=1"]


def test_FEAT009_XC40_TC160_an_old_good_rating_never_hides_the_new_low_one():
    new = facts_of("indiabonds", "low_rating", LOW)
    old = [facts_of(name, "low_rating", LOW) for name in ("grip", "ezbond")]
    found = first_fetch(LOW, [new, *old], TODAY)
    assert (found.rating.grade, found.given_by["rating"]) == ("C", "indiabonds")
    late = SourceFacts("nse", isin=LOW, ratings=new.ratings)
    assert first_fetch(LOW, [late, *old], TODAY).rating.grade == "C"


def test_FEAT009_XC40_TC160_a_seller_fills_only_what_is_missing():
    isin = "INE721A08CC0"
    seller = facts_of("goldenpi", "matured", isin)
    first = SourceFacts("nse", isin=isin, coupon_percent=Decimal("9"))
    found = first_fetch(isin, [first, seller], TODAY)
    assert (found.facts.coupon_percent, found.rating.grade, found.given_by["rating"]) == (
        Decimal("9"),
        "AA+",
        "goldenpi",
    )


@pytest.mark.parametrize(
    ("name", "agency"), [("nse", "care"), ("grip", "care"), ("ezbond", "care"), ("goldenpi", "icra")]
)
def test_FEAT009_XC40_TC160_only_a_sure_old_day_makes_a_rating_old(name, agency):
    old = SourceFacts(name, isin=LOW, ratings=(Rating("AA", "icra", None, dt.date(2022, 8, 8)),))
    new = SourceFacts("care", isin=LOW, ratings=(Rating("AA+", "care", None, dt.date(2026, 9, 1)),))
    assert first_fetch(LOW, [old, new], TODAY).rating.agency == agency
