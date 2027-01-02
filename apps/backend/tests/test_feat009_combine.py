import datetime as dt
import itertools
import json
import threading
import time
from dataclasses import replace
from decimal import Decimal, InvalidOperation

import pytest
import web_double
from backend.src.features.sync import service as sync
from backend.src.features.sync.gateways import load_engines
from backend.src.features.sync.gateways.client import Caller
from backend.src.features.sync.rules import NextInterest, Rating, SourceFacts, SourceFailed
from backend.src.features.sync.service import NAMING, SyncService
from backend.src.shared.errors import RateLimited, UpstreamFailed
from sources import SAMPLES, reply
from stored import first_fetch

ISIN = "INE002Z08143"
TODAY = dt.date(2026, 12, 24)
READY = load_engines().ready
FACTS = [name for name, one in READY.items() if one.config.role == "facts"]
RATERS = [name for name, one in READY.items() if one.config.role == "ratings"]
NEWS = [name for name, one in READY.items() if one.config.role == "news"]
KINDS = ["unreachable", "timeout", "server_error", "rate_limited", "blocked", "layout_changed", "config_error"]


def bond(name, **values):
    return SourceFacts(source=READY[name].config.code, **({"isin": ISIN, "company": f"{name} Limited"} | values))


def first_look(isin, answers):
    return first_fetch(isin, answers, TODAY)


class NoStore:
    def company(self, isin):
        return None

    def keep(self, fetched):
        return first_look(fetched.isin, [one for one in fetched.outcomes.values() if isinstance(one, SourceFacts)])

    def keep_run(self, fetched, error_code=None):
        pass


def joined(answers):
    asked = {}

    def fake(name):
        def fetch(subject, session):
            asked[name] = subject
            answer = answers.get(name)
            if callable(answer):
                answer = answer()
            if isinstance(answer, Exception):
                raise answer
            return None if answer is None else {"facts": answer}

        return replace(READY[name], fetch=fetch, read=lambda pages, subject, config: pages["facts"])

    return SyncService({name: fake(name) for name in READY}, Caller(None), NoStore()), asked


def everyone(**changed):
    return {name: bond(name) for name in FACTS + RATERS} | changed


def test_FEAT009_the_seventeen_websites_have_their_roles():
    first = ["indiabondinfo", "bondcentral", "indiabonds", "nsdl", "cdsl", "nse", "bse"]
    assert FACTS == [*first, "grip", "ezbond", "goldenpi"]
    assert RATERS == ["crisil", "acuite", "icra", "care", "indiaratings"]
    assert NEWS == ["rbi", "sebi"]


def test_FEAT009_XC15_TC38_a_lookup_asks_the_fifteen_websites_with_bond_facts_and_gives_the_company_to_the_agencies():
    service, asked = joined(everyone())
    assert service.look_up(ISIN).facts.company == "indiabondinfo Limited"
    assert sorted(asked) == sorted(FACTS + RATERS)
    assert {asked[name].company for name in FACTS} == {None}
    assert {asked[name].company for name in RATERS} <= {f"{name} Limited" for name in NAMING}


@pytest.mark.parametrize("name", FACTS + RATERS)
@pytest.mark.parametrize("fault", [*KINDS, "bug"])
def test_FEAT009_XC15_TC39_one_failing_website_never_stops_the_answer(name, fault):
    failure = InvalidOperation() if fault == "bug" else SourceFailed(fault)
    service, asked = joined(everyone(**{name: failure}))
    found = service.look_up(ISIN)
    assert found.facts.company
    assert READY[name].config.code not in found.given_by.values()
    assert sorted(asked) == sorted(FACTS + RATERS)


@pytest.mark.parametrize("name", FACTS)
def test_FEAT009_one_website_alone_is_enough(name):
    failed = dict.fromkeys(FACTS + RATERS, SourceFailed("unreachable"))
    service, _ = joined(failed | {name: bond(name, coupon_percent=Decimal("8.5"))})
    found = service.look_up(ISIN)
    code = READY[name].config.code
    assert (found.facts.company, found.facts.coupon_percent) == (f"{name} Limited", Decimal("8.5"))
    assert found.given_by == {"company": code, "coupon_percent": code}


def test_FEAT009_agencies_are_not_asked_without_a_company_name():
    service, asked = joined({})
    assert service.look_up(ISIN) is None
    assert sorted(asked) == sorted(FACTS)


@pytest.mark.parametrize("kind", KINDS)
def test_FEAT009_not_found_is_said_only_when_the_register_answered(kind):
    others_failed = {name: SourceFailed(kind) for name in FACTS if name != "nsdl"}
    if kind == "timeout":  # we stopped waiting for them, and that is no "no" (XC-48)
        with pytest.raises(UpstreamFailed):
            joined(others_failed)[0].look_up(ISIN)
    else:
        assert joined(others_failed)[0].look_up(ISIN) is None
    with pytest.raises(RateLimited if kind == "rate_limited" else UpstreamFailed):
        joined({"nsdl": SourceFailed(kind, retry_after=7)})[0].look_up(ISIN)


def test_FEAT009_the_wait_of_the_register_is_passed_on():
    with pytest.raises(RateLimited) as limited:
        joined({"nsdl": SourceFailed("rate_limited", retry_after=42)})[0].look_up(ISIN)
    assert limited.value.retry_after == 42


def test_FEAT009_XC15_TC40_a_silent_website_does_not_hold_the_answer(monkeypatch):
    monkeypatch.setattr(sync, "PATIENCE_S", 0.3)
    release = threading.Event()
    service, _ = joined(everyone(crisil=lambda: release.wait(10) and None))
    begun = time.monotonic()
    try:
        assert service.look_up(ISIN).facts.company == "indiabondinfo Limited"
        assert time.monotonic() - begun < 3
    finally:
        release.set()


def test_FEAT009_XC15_TC149_a_website_that_is_left_out_is_named_in_the_log(monkeypatch, log_lines):
    monkeypatch.setattr(sync, "PATIENCE_S", 0.3)
    silent = threading.Event()
    service, _ = joined(everyone(acuite=lambda: silent.wait(5) and None))
    try:
        assert service.look_up(ISIN)
    finally:
        silent.set()
    warnings = [json.loads(line) for line in log_lines().splitlines() if "source_blocked" in line]
    assert [(row["level"], row["source"], row["reason"]) for row in warnings] == [
        ("WARNING", "acuite", "no answer in time, left out")
    ]


def test_FEAT009_websites_are_asked_at_the_same_time():
    together = threading.Barrier(len(FACTS), timeout=5)

    def answer(name):
        return lambda: together.wait() >= 0 and bond(name)

    service, _ = joined({name: answer(name) for name in FACTS})
    assert service.look_up(ISIN).facts.company == "indiabondinfo Limited"


def test_FEAT009_XC15_TC38_each_fact_comes_from_the_first_website_that_has_it():
    found = first_look(
        ISIN,
        [
            bond("indiabondinfo", secured=False, listing_status="unknown"),
            bond("nsdl", secured=True, face_value_minor=100_000),
            bond("bse", face_value_minor=1, listing_status="listed", credit_day=5),
        ],
    )
    assert (found.facts.secured, found.facts.face_value_minor) == (False, 100_000)
    assert (found.facts.listing_status, found.facts.credit_day) == ("listed", 5)
    assert found.given_by == {
        "company": "indiabondinfo",
        "secured": "indiabondinfo",
        "face_value_minor": "nsdl",
        "listing_status": "bse",
        "credit_day": "bse",
    }


def test_FEAT009_an_unknown_listing_stays_when_nobody_knows_more():
    found = first_look(ISIN, [bond("indiabondinfo", listing_status="unknown")])
    assert found.facts.listing_status == "unknown"


def test_FEAT009_the_newer_rating_of_the_same_agency_wins():
    old, new = Rating("AA", "crisil", None, dt.date(2025, 1, 1)), Rating("A", "crisil", None, dt.date(2026, 1, 1))
    other = Rating("AAA", "care", None, dt.date(2026, 6, 1))
    found = first_look(
        ISIN, [bond("indiabondinfo", ratings=(old,)), bond("crisil", ratings=(new,)), bond("care", ratings=(other,))]
    )
    assert (found.rating, found.given_by["rating"]) == (new, "crisil")
    assert [(one.agency, one.rating) for one in found.story.ratings] == [("care", "AAA"), ("crisil", "A")]


def test_FEAT009_a_rating_of_the_company_is_not_shown_as_the_rating_of_the_bond():
    company_level = bond("care", isin=None, ratings=(Rating("AAA", "care", None, dt.date(2026, 6, 1)),))
    found = first_look(ISIN, [bond("nsdl"), company_level])
    assert found.rating is None
    assert "rating" not in found.given_by


def test_FEAT009_the_real_engines_answer_together_when_only_one_website_is_up():
    hosts = set()

    def websites(request):
        hosts.add(request.url.host)
        if request.url.host != "www.indiabondinfo.nsdl.com":
            return reply({}, status=503)
        page = request.url.path.rsplit("/", 1)[1]
        saved = json.loads((SAMPLES / f"indiabondinfo/monthly__{page}.json").read_text(encoding="utf-8"))
        return reply(saved["body"], saved["status"])

    found = SyncService(READY, Caller(web_double.MockTransport(websites)), NoStore()).look_up("INE721A07NU1")
    assert found.facts.payout_cycle == "monthly"
    assert set(found.given_by.values()) == {"indiabondinfo"}
    assert len(hosts) >= len(FACTS + RATERS)


def test_FEAT009_a_page_of_another_bond_is_left_out_and_names_no_company():
    wrong = bond("indiabondinfo", isin="INE999X99999", company="Wrong Company Limited", secured=True)
    unnamed = {name: bond(name, company=None) for name in NAMING if name not in ("indiabondinfo", "bondcentral")}
    service, asked = joined(everyone(indiabondinfo=wrong, **unnamed))
    found = service.look_up(ISIN)
    assert (found.facts.company, found.facts.secured) == ("bondcentral Limited", None)
    assert {asked[name].company for name in RATERS} == {"bondcentral Limited"}


def test_FEAT009_agencies_are_asked_while_the_naming_websites_hang(monkeypatch):
    monkeypatch.setattr(sync, "PATIENCE_S", 1.0)
    monkeypatch.setattr(sync, "NAMING_WAIT_S", 0.1)
    release = threading.Event()
    hanging = dict.fromkeys(NAMING, lambda: release.wait(10) and None)
    service, asked = joined(everyone(**hanging))
    try:
        assert service.look_up(ISIN).facts.company == "cdsl Limited"
        assert set(RATERS) <= set(asked)
    finally:
        release.set()


def test_FEAT009_a_payment_day_never_comes_with_another_payment_cycle():
    at_end = bond("indiabondinfo", payout_cycle="atMaturity")
    yearly = bond("nse", payout_cycle="annual", credit_day=15)
    found = first_look(ISIN, [at_end, yearly])
    assert (found.facts.payout_cycle, found.facts.credit_day) == ("atMaturity", None)
    assert "credit_day" not in found.given_by
    monthly = [bond("nsdl", payout_cycle="monthly"), yearly, bond("bse", credit_day=7)]
    assert first_look(ISIN, monthly).facts.credit_day == 7


def test_FEAT009_between_agencies_the_newest_rating_wins():
    older = bond("crisil", ratings=(Rating("AA", "crisil", None, dt.date(2024, 1, 1)),))
    newer = bond("care", ratings=(Rating("A", "care", None, dt.date(2026, 1, 1)),))
    found = first_look(ISIN, [older, newer])
    assert (found.rating.grade, found.given_by["rating"]) == ("A", "care")


def test_FEAT009_agencies_get_the_name_from_another_website_when_the_naming_ones_have_none():
    service, asked = joined(everyone(**dict.fromkeys(NAMING)))
    found = service.look_up(ISIN)
    assert found.facts.company == "cdsl Limited"
    assert {asked[name].company for name in RATERS} == {"cdsl Limited"}


def test_FEAT009_XC31_TC109_unrated_only_when_a_website_says_so():
    says_so = bond("indiabondinfo", unrated=True)
    assert first_look(ISIN, [says_so, bond("nsdl")]).unrated is True
    assert first_look(ISIN, [bond("nsdl")]).unrated is None
    assert first_look(ISIN, [bond("indiabondinfo", unrated=False)]).unrated is None
    rated = bond("crisil", ratings=(Rating("A", "crisil"),))
    assert first_look(ISIN, [says_so, rated]).unrated is False


def days(*written):
    return tuple(dt.date.fromisoformat(one) for one in written)


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        ({"interest_on": days("2026-12-12", "2027-01-14", "2027-02-12")}, ("2027-01-14", False)),
        ({"interest_on": days("2026-12-24")}, ("2026-12-24", False)),
        ({"payout_cycle": "halfYearly", "interest_on": days("2026-10-15")}, ("2027-04-15", True)),
        ({"payout_cycle": "monthly", "maturity_on": dt.date(2028, 9, 30)}, ("2026-12-30", True)),
        ({"payout_cycle": "monthly", "credit_day": 12, "maturity_on": dt.date(2028, 9, 30)}, ("2027-01-12", True)),
        ({"payout_cycle": "quarterly", "maturity_on": dt.date(2028, 5, 31)}, ("2027-02-28", True)),
        ({"payout_cycle": "annual", "credit_day": 30, "maturity_on": dt.date(2027, 3, 2)}, ("2027-03-02", True)),
        ({"payout_cycle": "atMaturity", "maturity_on": dt.date(2028, 9, 30)}, None),
        ({"payout_cycle": "monthly", "maturity_on": dt.date(2026, 12, 23)}, None),
        ({"payout_cycle": "monthly"}, None),
        ({"maturity_on": dt.date(2028, 9, 30)}, None),
    ],
)
def test_FEAT009_XC32_TC110_the_next_interest_date(facts, expected):
    wanted = expected and NextInterest(dt.date.fromisoformat(expected[0]), expected[1])
    assert first_look(ISIN, [bond("nsdl", **facts)]).next_interest == wanted


def test_FEAT009_XC32_TC110_dates_of_another_payment_cycle_do_not_count():
    monthly = bond("indiabondinfo", payout_cycle="monthly", maturity_on=dt.date(2028, 9, 30))
    yearly = bond("nse", payout_cycle="annual", interest_on=days("2027-06-15"))
    assert first_look(ISIN, [monthly, yearly]).next_interest == NextInterest(dt.date(2026, 12, 30), estimated=True)


def test_FEAT009_XC32_TC132_a_bond_without_interest_has_no_next_date():
    for dates in ((), days("2027-01-14")):
        facts = {"payout_cycle": "annual", "maturity_on": dt.date(2028, 9, 30), "interest_on": dates}
        assert first_look(ISIN, [bond("nsdl", coupon_percent=Decimal(0), **facts)]).next_interest is None
        assert first_look(ISIN, [bond("nsdl", coupon_percent=Decimal("0.01"), **facts)]).next_interest


OLD, NEW = dt.date(2023, 1, 1), dt.date(2026, 12, 1)


@pytest.mark.parametrize(
    ("named", "others", "shown"),
    [
        (("AA", OLD), [("D", NEW)], "D"),
        (("AA", OLD), [("BB+(CE)", NEW)], "BB+(CE)"),
        (("AA", OLD), [("CCC", None)], "CCC"),
        (("AA", None), [("C", OLD)], "AA"),
        (("AA", NEW), [("D", NEW)], "D"),
        (("AA", OLD), [("BBB-", NEW)], "BBB-"),
        (("AA", NEW), [("D", OLD)], "AA"),
        (("D", OLD), [("AAA", NEW)], "AAA"),
        (("AA", OLD), [("D", dt.date(2024, 1, 1)), ("A", NEW)], "A"),
        (("AA", OLD), [("BB", dt.date(2024, 1, 1)), ("AAA", NEW), ("D", dt.date(2024, 1, 1))], "AAA"),
    ],
)
def test_FEAT009_XC31_TC131_the_lowest_of_the_last_two_years_shows(named, others, shown):
    first = bond("indiabondinfo", ratings=(Rating(named[0], "crisil", None, named[1]),))
    rest = bond("care", ratings=tuple(Rating(letters, "care", None, on) for letters, on in others))
    found = first_look(ISIN, [first, rest])
    assert found.rating.grade == shown
    assert found.given_by["rating"] == ("indiabondinfo" if found.rating.agency == "crisil" else "care")


def test_FEAT009_XC31_TC133_one_website_that_says_unsecured_is_enough():
    for order in ((True, False), (False, True)):
        found = first_look(ISIN, [bond(name, secured=said) for name, said in zip(("nsdl", "cdsl"), order, strict=True)])
        assert found.facts.secured is False
        assert found.given_by["secured"] == ("nsdl", "cdsl")[order.index(False)]
    assert first_look(ISIN, [bond("nsdl", secured=True), bond("cdsl")]).facts.secured is True


def rated(name, *ratings):
    return bond(name, ratings=tuple(Rating(letters, who, None, on) for who, letters, on in ratings))


MID = dt.date(2025, 1, 1)


@pytest.mark.parametrize(
    ("answers", "shown"),
    [
        ((rated("indiabondinfo", ("care", "AA", NEW)), rated("care", ("care", "D", NEW))), "D"),
        ((rated("nse", ("care", "AA", None)), rated("care", ("care", "D", None))), "D"),
        ((rated("indiabondinfo", ("crisil", "AA", OLD)), rated("care", ("care", "AA", NEW), ("care", "D", NEW))), "D"),
        ((rated("indiabondinfo", ("care", "CCC", NEW)), rated("icra", ("icra", "D", NEW))), "D"),
        ((rated("nsdl", ("crisil", "AA", OLD)), rated("bse", ("other", "D", MID), ("other", "AAA", NEW))), "D"),
        (
            (
                rated("nsdl", ("crisil", "AA", OLD)),
                rated("bse", ("other", "D", MID)),
                rated("nse", ("other", "AA", NEW)),
            ),
            "D",
        ),
        ((rated("nsdl", ("other", "AA", NEW)), rated("bse", ("other", "D", NEW))), "D"),
        (
            (
                rated("nsdl", ("care", "AA", NEW)),
                rated("bse", ("other", "AAA", NEW)),
                rated("nse", ("other", "D", NEW)),
            ),
            "D",
        ),
        ((rated("nsdl", ("other", "AA", NEW)), rated("bse", ("other", "D", None))), "D"),
        ((rated("nsdl", ("other", "AA", NEW)), rated("bse", ("other", "D", OLD))), "AA"),
        ((rated("nsdl", ("crisil", "AA", NEW)), rated("crisil", ("crisil", "D", None))), "D"),
        ((rated("nsdl", ("crisil", "AA", NEW), ("crisil", "D", None)),), "AA"),
        ((rated("nsdl", ("crisil", "AA", OLD)), rated("bse", ("other", "D", None), ("other", "AAA", MID))), "D"),
        ((rated("nsdl", ("crisil", "A", NEW)), rated("crisil", ("crisil", "A-", NEW))), "A-"),
    ],
)
def test_FEAT009_XC31_TC131_same_day_no_date_and_unnamed_agencies_hide_no_warning(answers, shown):
    assert first_look(ISIN, answers).rating.grade == shown


def test_FEAT009_XC31_TC135_every_hidden_low_rating_has_a_reason():
    one = [
        (name, who, letters, on)
        for name, who in (("nsdl", "crisil"), ("nsdl", "other"), ("care", "care"), ("care", "crisil"), ("bse", "other"))
        for letters in ("AA", "D")
        for on in (None, OLD, NEW)
    ]
    for three in itertools.combinations(one, 3):
        given = {name: rated(name, *[row[1:] for row in three if row[0] == name]) for name in {row[0] for row in three}}
        merged = first_look(ISIN, [given[name] for name in ("nsdl", "care", "bse") if name in given])
        found = merged.rating
        shown = (merged.given_by["rating"], found.agency, found.grade, found.rated_on)
        assert shown in three
        for name, who, letters, on in three:
            if letters != "D" or found.grade == "D":
                continue
            in_line = (who, letters) in [(other.agency, other.rating) for other in merged.story.ratings]
            replaced = who != "other" and any(
                other[1] == who and other[3] and (other[3] > on if on else other[0] == name) for other in three
            )
            assert in_line or replaced, three
