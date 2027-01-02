"""A silent website changes no saved fact (FEAT-237 XC-18, task 699)."""

import ast
import datetime as dt
import random
from dataclasses import replace
from decimal import Decimal

import pytest
from backend.src.features.sync import joining, rating_story, steady
from backend.src.features.sync.gateways import FOLDER
from backend.src.features.sync.money_risks import RANKS
from backend.src.features.sync.rules import SourceFacts, SourceFailed, merge
from stored import BOND_A, INDIA, ISIN, READY, Phone, d, rated, says, whole_bond

KINDS = ("timeout", "unreachable", "blocked", "server_error", "layout_changed")
WARNINGS = {
    "unsecured": ({"secured": False}, {"secured": True}),
    "early end": ({"can_end_early": True, "call_days": (d(1, 6, 2028),)}, {"can_end_early": False}),
    "paid last": ({"payment_rank": "perpetual"}, {"payment_rank": "subordinated"}),
    "no end date": ({"no_end_date": True}, {"maturity_on": d(19, 1, 2031)}),
}


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def history(phone):
    return phone.rows("SELECT changed_field, old_value, new_value FROM instrument_change ORDER BY changed_at")


def has(found, facts):
    return {name: getattr(found.facts, name) for name in facts} == facts


def pair(found):
    return found.facts.payout_cycle, found.facts.credit_day


# (3) a fact stays while its website fails

ONE = BOND_A | {"secured": True, "issuer_type": "ncd", "credit_day": 19, "series": "I", "start_on": d(19, 1, 2022)}
TWO = {
    "company": "Example Fin Corporation Limited",
    "coupon_percent": Decimal(8),
    "face_value_minor": 100_000,
    "payout_cycle": "annual",
    "maturity_on": d(1, 2, 2031),
    "issuer_type": "sdi",
    "credit_day": 7,
    "series": "II",
    "start_on": d(1, 2, 2023),
}


@pytest.mark.parametrize("other", ["bondcentral", "bse"], ids=["stands before", "stands after"])
@pytest.mark.parametrize("kind", KINDS)
def test_FEAT237_XC18_TC125_each_fact_stays_while_its_website_fails(phone, kind, other):
    phone.fetch(says("nsdl", **ONE))
    phone.now += dt.timedelta(days=1)
    found = phone.fetch(says(other, **TWO), nsdl=SourceFailed(kind))
    assert has(found, ONE)
    assert {"coupon_percent", "face_value_minor", "payout_cycle", "maturity_on", "credit_day"} <= set(found.older)
    assert "company" in found.older
    assert phone.rows("SELECT company_name FROM issuer_company") == [(ONE["company"],)]
    assert {found.given_by[name] for name in TWO} == {"nsdl"}
    assert {found.said_on[name] for name in TWO} == {d(20)}
    assert phone.fetch(says("nsdl", **ONE)).older == ()
    assert history(phone) == []


def test_FEAT237_XC18_TC126_the_same_value_of_another_website_confirms_the_fact(phone):
    phone.fetch(says("nsdl", **ONE))
    phone.now += dt.timedelta(days=1)
    same = ONE | {"company": "EXAMPLE FINANCE LTD"}
    found = phone.fetch(says("cdsl", **same), nsdl=SourceFailed("timeout"))
    assert (found.older, history(phone)) == ((), [])
    assert (found.given_by["coupon_percent"], found.said_on["coupon_percent"]) == ("nsdl", d(20))


def test_FEAT237_XC18_TC127_a_website_that_answers_without_the_fact_is_replaced(phone):
    phone.fetch(says("nsdl", **ONE))
    found = phone.fetch(says("nsdl"), says("cdsl", **TWO))
    assert has(found, TWO)
    phone.fetch(says("nsdl", **ONE))
    assert has(phone.fetch(says("cdsl", **TWO)), TWO), "no such bond"


def test_FEAT237_XC18_TC127_an_unknown_listing_and_a_fact_of_the_old_app_are_replaced(phone):
    phone.fetch(says("nsdl", listing_status="unknown", coupon_percent=Decimal(9)))
    phone.run("""UPDATE bond_instrument SET field_sources = json_set(field_sources, '$.coupon_percent', 'oldApp')""")
    found = phone.fetch(says("bse", listing_status="listed", coupon_percent=Decimal(8)), nsdl=SourceFailed("timeout"))
    assert (found.facts.listing_status, found.facts.coupon_percent) == ("listed", Decimal(8))


@pytest.mark.parametrize(("before", "after"), [(5, 0), (0, 5)], ids=["passed before the Fetch", "passes after it"])
def test_FEAT237_XC18_TC128_an_end_date_of_a_silent_website_hides_no_danger(engine, before, after):
    bond = engine.saved(whole_bond("cdsl", rated("AA", "care", d(1)), maturity_on=d(21)))["id"]
    engine.phone.now += dt.timedelta(days=before)
    later = whole_bond("nsdl", maturity_on=d(19, 1, 2031))
    engine.websites(later, says("care", rated("D", "care", d(20))))
    engine.answers["cdsl"] = SourceFailed("timeout")
    engine.fetch()
    engine.phone.now += dt.timedelta(days=after)
    if after:  # changed in 0.15.0: a date that has not passed stays, and the next Fetch after it replaces it
        assert engine.detail(bond).json["facts"]["maturityDate"] == "2026-12-21"
        engine.fetch()
    assert engine.detail(bond).json["facts"]["maturityDate"] == "2031-01-19"
    assert engine.bonds().json["items"][0]["status"] == "Danger"


@pytest.mark.parametrize("saved", [d(19), d(20), d(21)], ids=["passed", "today", "tomorrow"])
def test_FEAT237_XC18_TC134_only_a_passed_end_date_of_a_silent_website_is_replaced(phone, saved):
    def beside_a_silent_cdsl(*others):
        phone.fetch(says("cdsl", maturity_on=saved))
        found = phone.fetch(*others, cdsl=SourceFailed("timeout"))
        return found.facts.maturity_on, found.given_by["maturity_on"], "maturity_on" in found.older

    day = dt.timedelta(days=1)
    earlier, later = says("nsdl", maturity_on=saved - day), says("bse", maturity_on=saved + day)
    assert beside_a_silent_cdsl(earlier) == (saved, "cdsl", True)
    assert beside_a_silent_cdsl(says("nsdl", maturity_on=saved)) == (saved, "cdsl", False)
    runs = says("grip", maturity_on=d(19, 1, 2031))
    shown = (d(19, 1, 2031), "grip", False) if saved < d(20) else (saved, "cdsl", True)
    assert beside_a_silent_cdsl(earlier, runs) == shown, "changed in 0.15.0: a later day always counted"
    assert phone.fetch(says("cdsl", maturity_on=saved)).facts.maturity_on == saved, "its own website counts as usual"
    endless = says("bse", no_end_date=True)
    assert beside_a_silent_cdsl(later, endless) == (None, "bse", False), "the warning comes through"


def test_FEAT237_XC18_TC134_a_passed_end_date_is_filled_only_by_a_day_to_come(phone):
    """The first website in the order says a later day that has passed too; behind it stands the one that still runs."""
    gone, runs = says("nsdl", maturity_on=d(18)), says("bse", maturity_on=d(19, 1, 2031))
    phone.fetch(says("cdsl", maturity_on=d(17)))
    assert phone.fetch(gone, cdsl=SourceFailed("timeout")).facts.maturity_on == d(17)
    found = phone.fetch(gone, runs, cdsl=SourceFailed("timeout"))
    assert (found.facts.maturity_on, found.given_by["maturity_on"]) == (d(19, 1, 2031), "bse")
    found = phone.fetch(says("cdsl", maturity_on=d(17)))
    assert (found.facts.maturity_on, found.given_by["maturity_on"]) == (d(17), "cdsl"), "its own day counts again"


def test_FEAT237_XC18_TC134_a_passed_end_date_is_filled_by_one_that_is_today(phone):
    phone.fetch(says("cdsl", maturity_on=d(17)))
    found = phone.fetch(says("bse", maturity_on=d(20)), cdsl=SourceFailed("timeout"))
    assert (found.facts.maturity_on, found.given_by["maturity_on"]) == (d(20), "bse"), "today has not passed yet"


def test_FEAT237_XC18_TC134_an_empty_end_date_is_filled_also_when_its_website_is_silent(phone):
    """The row still names the website of a date that is gone."""
    phone.fetch(says("cdsl", maturity_on=d(19, 1, 2031)))
    phone.run("UPDATE bond_instrument SET maturity_on = NULL")
    assert phone.rows("SELECT json_extract(field_sources, '$.maturity_on') FROM bond_instrument") == [("cdsl",)]
    found = phone.fetch(says("bse", maturity_on=d(19, 1, 2032)), cdsl=SourceFailed("timeout"))
    assert (found.facts.maturity_on, found.given_by["maturity_on"]) == (d(19, 1, 2032), "bse")


CALL = {"can_end_early": True}
JUMPS = {  # a fact, what its own website says, and what another one says each time
    "end date": ("maturity_on", {"maturity_on": d(19, 1, 2031)}, {"maturity_on": d(19, 1, 2032)}),
    "call day": ("call_days", CALL | {"call_days": (d(1, 6, 2030),)}, CALL | {"call_days": (d(1, 6, 2028),)}),
}


@pytest.mark.parametrize("fact", JUMPS)
@pytest.mark.parametrize("how", ["fails", "without its page"])
def test_FEAT237_XC18_TC143_a_website_that_fails_and_comes_back_moves_no_day(phone, fact, how):
    name, own, other = JUMPS[fact]
    unread = frozenset({"maturity_on", "no_end_date", "can_end_early", "call_days"})
    silent = {"indiabondinfo": SourceFailed("timeout")}
    for there in (True, False, True, False):
        phone.now += dt.timedelta(days=1)
        if there:
            found = phone.fetch(says("indiabondinfo", **own), says("bondcentral", **other))
        elif how == "fails":
            found = phone.fetch(says("bondcentral", **other), **silent)
        else:
            found = phone.fetch(says("indiabondinfo", unread=unread), says("bondcentral", **other))
        last = phone.now.date() if there else phone.now.date() - dt.timedelta(days=1)
        assert getattr(found.facts, name) == own[name]
        assert (found.given_by[name], found.said_on[name]) == ("indiabondinfo", last)
        assert ("maturity_on" in found.older) == (name == "maturity_on" and not there)
    assert history(phone) == []


def test_FEAT237_XC18_TC135_a_start_date_that_no_longer_fits_is_replaced_and_said_today(phone):
    phone.fetch(says("nsdl", start_on=d(1, 1, 2026)), says("cdsl", maturity_on=d(1, 1, 2032)))
    phone.now += dt.timedelta(days=1)
    ending = says("cdsl", maturity_on=d(1, 1, 2025))
    found = phone.fetch(ending, says("bse", start_on=d(1, 1, 2020)), nsdl=SourceFailed("timeout"))
    shown = found.facts.start_on, found.given_by["start_on"], found.said_on["start_on"]
    assert shown == (d(1, 1, 2020), "bse", d(21))


# (4) a warning stays until its own website takes it back


@pytest.mark.parametrize("name", WARNINGS)
@pytest.mark.parametrize("how", ["fails", "answers without it", "no such bond"])
def test_FEAT237_XC18_TC129_a_warning_stays(phone, name, how):
    warning, other = WARNINGS[name]
    phone.fetch(says("cdsl", **warning))
    cdsl = {"fails": SourceFailed("timeout"), "answers without it": says("cdsl"), "no such bond": None}[how]
    for _ in range(2):
        found = phone.fetch(says("nsdl", **other), cdsl=cdsl)
        assert has(found, warning)
        assert history(phone) == []


@pytest.mark.parametrize("name", WARNINGS)
def test_FEAT237_XC18_TC130_only_its_website_takes_a_warning_back(phone, name):
    warning, other = WARNINGS[name]
    phone.fetch(says("cdsl", **warning))
    assert has(phone.fetch(says("cdsl", **other)), other)


@pytest.mark.parametrize("name", WARNINGS)
def test_FEAT237_XC18_TC130_a_stronger_warning_of_any_website_comes_through(phone, name):
    warning, other = WARNINGS[name]
    phone.fetch(says("nsdl", **other))
    found = phone.fetch(says("indiabondinfo", **other), says("bse", **warning), nsdl=SourceFailed("timeout"))
    assert has(found, warning)
    both = phone.fetch(says("nsdl", **other), says("bse", **warning))
    assert has(both, warning), "the one who warns still says it"


def test_FEAT237_XC18_TC131_a_call_day_fills_an_empty_one_and_a_passed_one_and_replaces_no_coming_one(phone):
    def call(website, *days):
        return says(website, can_end_early=True, call_days=days or None)

    def beside_a_silent_cdsl(year):
        return phone.fetch(call("nsdl", d(1, 6, year)), cdsl=SourceFailed("timeout")).facts.call_days

    phone.fetch(call("cdsl"))
    assert beside_a_silent_cdsl(2029) == (d(1, 6, 2029),)
    phone.fetch(call("cdsl", d(1, 6, 2028)))
    assert beside_a_silent_cdsl(2030) == (d(1, 6, 2028),)
    assert beside_a_silent_cdsl(2027) == (d(1, 6, 2028),), "changed in 0.15.0: a sooner day counted"
    phone.fetch(call("cdsl", d(21)))
    assert beside_a_silent_cdsl(2030) == (d(21),)
    phone.now += dt.timedelta(days=5)
    assert beside_a_silent_cdsl(2030) == (d(1, 6, 2030),), "it has passed"


def test_FEAT237_XC18_TC131_a_call_day_stays_while_the_website_of_the_early_end_is_silent(phone):
    """CDSL filled the day and answers once without the bond; Bond Central says a sooner day."""
    day, sooner = (CALL | {"call_days": (d(1, 6, year),)} for year in (2029, 2028))
    silent = {"indiabondinfo": SourceFailed("timeout")}
    phone.fetch(says("indiabondinfo", **CALL))
    shown = [
        phone.fetch(one, **silent).facts.call_days
        for one in (says("cdsl", **day), says("bondcentral", **sooner), says("cdsl", **day))
    ]
    assert shown == [(d(1, 6, 2029),)] * 3


@pytest.mark.parametrize("name", ["unsecured", "early end", "paid last"])
def test_FEAT237_XC18_TC136_a_warning_stays_while_a_website_that_can_give_it_is_silent(phone, name):
    warning, other = WARNINGS[name]
    phone.fetch(says("indiabondinfo", **warning))
    taken_back = says("indiabondinfo", **other)
    found = phone.fetch(taken_back, bondcentral=SourceFailed("timeout"))
    assert has(found, warning)
    assert history(phone) == []
    assert has(phone.fetch(taken_back, nse=SourceFailed("timeout")), other), "NSE never gives this warning"


def test_FEAT237_XC18_TC137_the_list_of_the_websites_that_can_warn_is_complete():
    """A reader that fills such a fact names it as an input or as a key."""
    found = {name: set() for name in steady.CAN_WARN}
    for name, one in READY.items():
        for part in ast.walk(ast.parse((FOLDER / name / "read.py").read_text(encoding="utf-8"))):
            named = [part.arg] if isinstance(part, ast.keyword) else part.keys if isinstance(part, ast.Dict) else []
            words = {getattr(word, "value", word) for word in named}
            for fact in found.keys() & {word for word in words if isinstance(word, str)}:
                found[fact].add(one.config.code)
    assert found == steady.CAN_WARN
    assert all(found.values())


# (5) the cycle and the day are one pair

FAILS = SourceFailed("timeout")


@pytest.mark.parametrize(
    ("saved", "giver", "other", "shown"),
    [
        (("monthly", None), FAILS, ("quarterly", 15), ("monthly", None)),
        (("monthly", 19), FAILS, ("monthly", 7), ("monthly", 19)),
        (("monthly", 19), ("annual", None), ("annual", 15), ("annual", 15)),
        (("monthly", 19), ("annual", None), ("monthly", 7), ("annual", None)),
        (("monthly", 19), ("annual", None), (None, 7), ("annual", None)),
        (("monthly", 19), ("atMaturity", None), ("annual", 15), ("atMaturity", None)),
        (("monthly", 19), (None, None), (None, 7), ("monthly", 19)),
        ((None, 5), FAILS, ("monthly", None), ("monthly", 5)),
        ((None, 5), FAILS, (None, 7), (None, 5)),
        ((None, 5), FAILS, ("monthly", 7), ("monthly", 7)),
        ((None, 5), (None, None), ("monthly", None), ("monthly", None)),
        (("monthly", 19), ("atMaturity", 15), (None, None), ("atMaturity", None)),
        ((None, None), ("atMaturity", 15), (None, 7), ("atMaturity", None)),
    ],
)
def test_FEAT237_XC18_TC132_a_day_comes_only_with_its_own_cycle(phone, saved, giver, other, shown):
    def with_pair(website, said):
        return says(website, payout_cycle=said[0], credit_day=said[1])

    phone.fetch(with_pair("indiabondinfo", saved))
    first = giver if giver is FAILS else with_pair("indiabondinfo", giver)
    found = phone.fetch(with_pair("bondcentral", other), indiabondinfo=first)
    assert pair(found) == shown
    assert ("credit_day" in found.older) == (shown[1] is not None and shown[1] == saved[1])


def test_FEAT237_XC18_TC132_a_day_that_went_with_its_cycle_never_comes_back(phone):
    phone.fetch(says("indiabondinfo", payout_cycle="monthly", credit_day=19))
    assert pair(phone.fetch(says("indiabondinfo", payout_cycle="annual"))) == ("annual", None)
    nse = says("nse", payout_cycle="annual", credit_day=15)
    assert pair(phone.fetch(nse, indiabondinfo=FAILS)) == ("annual", 15)


@pytest.mark.parametrize("source", ["", "oldApp"])
def test_FEAT237_XC18_TC132_a_day_saved_without_a_cycle_and_a_website_stays(source):
    stored = joining.Stored(SourceFacts("stored", ISIN, credit_day=5), {"credit_day": source}, fetched=True)
    for answers, cycle in (([], None), ([says("nse", payout_cycle="monthly")], "monthly")):
        found = joining.join(stored, answers, d(20), 1)
        assert (found.facts.payout_cycle, found.facts.credit_day, found.sources["credit_day"]) == (cycle, 5, source)


# the safety run: whatever the order of answers, silences and faults

SITES = ("indiabondinfo", "nsdl", "cdsl", "nse")
CHOICES = {
    "secured": (None, True, False),
    "can_end_early": (None, False, True),
    "payment_rank": (None, *RANKS),
    "ending": (None, None, d(10, 1, 2027), d(19, 1, 2031), "none"),
    "pair": ((None, None), (None, 5), ("monthly", None), ("monthly", 19), ("annual", 15), ("atMaturity", None)),
    "ratings": ((), (), (rated("AA", "care", d(1)),), (rated("D", "care", d(2)),), (rated("BB", "icra"),)),
}


def random_answer(chance, website):
    got = {name: chance.choice(choices) for name, choices in CHOICES.items()}
    ending, (cycle, day) = got.pop("ending"), got.pop("pair")
    got |= {"no_end_date": True} if ending == "none" else {"maturity_on": ending}
    return SourceFacts(website, ISIN, payout_cycle=cycle, credit_day=day, **got)


def warnings(facts, day):
    rank = RANKS.index(facts.payment_rank or "senior")
    matured = facts.maturity_on is not None and facts.maturity_on < day  # "Matured" stands in place of "Danger"
    return facts.secured is False, bool(facts.can_end_early), rank, bool(facts.no_end_date), not matured


def by_the_old_rule(facts, answers):
    """What any website says today replaces what is saved, whoever said that."""
    sent = merge(ISIN, answers)
    new = {name: getattr(sent.facts, name) for name in sent.given_by}
    if "maturity_on" in new:
        new["no_end_date"] = sent.facts.no_end_date
    return replace(facts, **new)


def test_FEAT237_XC18_TC133_no_order_of_answers_hides_a_warning_or_makes_a_pair_up():
    """The old rule goes its own way from the first Fetch on, and both are read on the days between two Fetches too."""
    chance = random.Random(699)  # noqa: S311 - a fixed seed, no secret
    dangers = 0
    for _ in range(250):
        before = SourceFacts("stored", ISIN)
        stored, pairs, alone = joining.Stored(before, {}, fetched=True), {(None, None)}, set()
        for step in range(12):
            noon = dt.datetime.combine(d(20), dt.time(12), INDIA) + dt.timedelta(days=4 * step)
            day, now_ms = noon.date(), int(noon.timestamp() * 1000)
            said = {site: chance.choice(("fact", "fact", "fault", "nothing")) for site in SITES}
            answers = [random_answer(chance, site) for site in SITES if said[site] == "fact"]
            for one in answers:
                pairs |= {(one.payout_cycle, one.credit_day), (one.payout_cycle, None)}
                alone |= {one.credit_day} if one.payout_cycle is None else set()
            failed = frozenset(site for site in SITES if said[site] == "fault")
            saved = stored.facts.maturity_on
            held = saved is not None and saved >= day and stored.sources["maturity_on"] in failed
            new = joining.join(replace(stored, failed=failed), answers, day, now_ms)
            before = by_the_old_rule(before, answers)
            case = stored, answers, failed
            if held:  # XC-18 (5), changed in 0.15.0: a date to come stays, so the old rule goes on from it
                assert new.facts.no_end_date or new.facts.maturity_on == saved, case
                end = {"maturity_on": new.facts.maturity_on, "no_end_date": new.facts.no_end_date}
                before = replace(before, **end)
            for later in range(4):
                on = day + dt.timedelta(days=later)
                shown, then = warnings(new.facts, on), warnings(before, on)
                assert all(one >= other for one, other in zip(shown, then, strict=True)), case
                dangers += then[-1] and rating_story.in_danger(new.heard.rows, on)
            plain = joining.join(stored, answers, day, now_ms).answer
            assert (new.answer.rating, new.answer.story) == (plain.rating, plain.story)
            cycle, credit_day = new.facts.payout_cycle, new.facts.credit_day
            assert (cycle, credit_day) in pairs or (credit_day in alone and cycle != "atMaturity"), case
            stored = joining.Stored(new.facts, new.sources, new.unrated, True, new.heard.rows, new.said_on)
    assert dangers > 1000, "the run meets enough bonds in Danger"
