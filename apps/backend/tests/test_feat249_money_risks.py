import re

import pytest
from backend.src.features.sync import money_risks
from backend.src.features.sync.rules import Subject
from sources import ask
from stored import Phone, bond_a, d, rated, whole_bond
from test_feat009_bondcentral import look_up as bondcentral
from test_feat009_indiabondinfo import BONDS as SAME_BONDS
from test_feat009_indiabondinfo import website as india_bond_info
from test_feat237_cdsl import BOND as CDSL_BOND
from test_feat237_cdsl import website as cdsl

GOOD = rated("AA", "care", d(1))


@pytest.mark.parametrize(
    ("said", "found"),
    [
        (("Senior", None), "senior"),
        (("SUBORDINATED",), "subordinated"),
        (("Subordinate Debt - Tier 2",), "subordinated"),
        (("Unsubordinated",), "senior"),
        (("Non-Subordinated",), "senior"),
        (("Senior", "Perpetual"), "perpetual"),
        (("Subordinated", "Perpetual Debt"), "perpetual"),
        ((None, ""), None),
        (("Secured",), None),
    ],
)
def test_FEAT249_AC2_TC1_who_is_paid_last_by_the_words_of_a_website(said, found):
    assert money_risks.rank(*said) == found


@pytest.mark.parametrize(
    ("said", "found"),
    [
        ((None, ""), None),
        (("N.A.",), None),
        (("NA", "-"), None),
        (("No",), False),
        (("Not applicable",), None),
        (("Yes",), True),
        (("Call on 20-06-2028",), True),
        (("No", "Call Option"), True),
    ],
)
def test_FEAT249_AC1_TC2_whether_a_website_names_a_call_option(said, found):
    assert money_risks.may_end_early(*said) is found


def test_FEAT249_AC1_TC3_the_days_in_a_text():
    assert money_risks.written_days("Call: 20-06-2028, then 2029-06-20 and 1 Jul 2030") == [
        "20-06-2028",
        "2029-06-20",
        "1 Jul 2030",
    ]


def test_FEAT249_AC1_TC4_the_signs_reach_the_form_and_the_details(engine):
    days = (d(20, 6, 2026), d(20, 6, 2028), d(20, 6, 2027))
    facts = whole_bond("nsdl", GOOD, can_end_early=True, call_days=days, payment_rank="subordinated")
    body = engine.fetch(facts).json
    assert (body["earlyEnd"], body["paidLast"]) == ({"from": "2027-06-20"}, "subordinated")
    assert (body["factSources"]["earlyEnd"], body["factDays"]["paidLast"]) == ("nsdl", "2026-12-20")
    bond = engine.saved()["id"]
    assert engine.detail(bond).json["facts"]["earlyEnd"] == {"from": "2027-06-20"}


@pytest.mark.parametrize(
    ("facts", "early", "last"),
    [
        ({}, None, None),
        ({"can_end_early": False, "payment_rank": "senior"}, None, None),
        ({"can_end_early": True}, {"from": None}, None),
        ({"can_end_early": True, "call_days": (d(1, 1, 2020),)}, {"from": None}, None),
        ({"can_end_early": None, "call_days": (d(1, 1, 2030),), "payment_rank": "perpetual"}, None, "perpetual"),
    ],
)
def test_FEAT249_AC1_TC5_only_what_a_website_says_makes_a_sign(engine, facts, early, last):
    body = engine.fetch(whole_bond("nsdl", GOOD, **facts)).json
    assert (body["earlyEnd"], body["paidLast"]) == (early, last)


def test_FEAT249_AC3_TC6_one_website_that_warns_is_enough_and_silence_keeps_the_sign(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    found = phone.fetch(
        bond_a("nsdl", can_end_early=False, payment_rank="senior"),
        bond_a("cdsl", can_end_early=True, call_days=(d(1, 6, 2028),), payment_rank="subordinated"),
    )
    assert (found.facts.can_end_early, found.facts.payment_rank) == (True, "subordinated")
    found = phone.fetch(bond_a("nsdl"))
    assert (found.facts.can_end_early, found.facts.call_days, found.facts.payment_rank) == (
        True,
        (d(1, 6, 2028),),
        "subordinated",
    )
    assert phone.rows("SELECT * FROM instrument_change") == []


def test_FEAT250_AC1_TC1_each_fact_tells_its_website_and_the_day_it_was_said(engine):
    first = engine.fetch(whole_bond("nsdl", GOOD, rated("AA-", "icra", d(1)))).json
    assert (first["factSources"]["couponPercent"], first["factDays"]["couponPercent"]) == ("nsdl", "2026-12-20")
    assert (first["factDays"]["earlyEnd"], first["agencyRatings"][0]["saidOn"]) == (None, "2026-12-20")
    engine.phone.now = engine.phone.now.replace(day=22)
    later = engine.fetch(bond_a("nse", credit_day=19)).json
    assert (later["factSources"]["creditDay"], later["factDays"]["creditDay"]) == ("nse", "2026-12-22")
    assert (later["factSources"]["secured"], later["factDays"]["secured"]) == ("nsdl", "2026-12-20")


@pytest.mark.parametrize(
    ("bond", "found"),
    [("quarterly", "senior"), ("at_maturity", "subordinated"), ("unlisted_unrated", None)],
)
def test_FEAT249_AC2_TC7_bondcentral_says_who_is_paid_last(bond, found):
    facts, _ = bondcentral(bond)
    assert (facts.payment_rank, facts.can_end_early, facts.call_days) == (found, None, None)


def test_FEAT249_AC1_TC8_bondcentral_names_a_call_day():
    def call(row):
        row["data"] |= {"option_call_put_call_put": "Call", "call_description": "Call option on 20-06-2028"}

    facts, _ = bondcentral("quarterly", call)
    assert (facts.can_end_early, facts.call_days) == (True, (d(20, 6, 2028),))
    facts, _ = bondcentral("quarterly", lambda row: row["data"].update(option_call_put_call_put="Put"))
    assert facts.can_end_early is None, "a put option helps the owner"


def test_FEAT249_AC1_TC9_india_bond_info_marks_the_call_in_its_schedule():
    def call(page, body):
        if page == "coupondetail":
            row = next(one for one in every_row(body) if "putCallOth" in one)
            row["putCallOth"] = "Call"

    isin = SAME_BONDS["quarterly"][0]
    facts, _ = ask("indiabondinfo", Subject(isin), india_bond_info("quarterly", call))
    assert (facts.can_end_early, len(facts.call_days), facts.payment_rank) == (True, 1, "senior")
    facts, _ = ask("indiabondinfo", Subject(isin), india_bond_info("quarterly"))
    assert (facts.can_end_early, facts.call_days) == (None, None)


def every_row(body):
    if isinstance(body, dict):
        yield body
        body = list(body.values())
    if isinstance(body, list):
        for one in body:
            yield from every_row(one)


def test_FEAT249_AC1_TC10_cdsl_names_a_call_and_its_first_day():
    def call(file, page):
        for label, said in (("lblCallOption", "Yes"), ("lblCallFromDt", "20-Jun-2028")):
            page = re.sub(rf'(id="[^"]*{label}"[^>]*>)[^<]*<', rf"\g<1>{said}<", page)
        return page

    facts, _ = ask("cdsl", CDSL_BOND, cdsl(call))
    assert (facts.can_end_early, facts.call_days) == (True, (d(20, 6, 2028),))
    facts, _ = ask("cdsl", CDSL_BOND, cdsl())
    assert (facts.can_end_early, facts.call_days) == (None, None)
