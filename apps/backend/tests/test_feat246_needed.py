from decimal import Decimal

import pytest
from backend.src.features.sync.gateways.client import SourceFailed
from stored import ISIN, d, rated, whole_bond
from watchlist_help import NO_OWN, isin_of, money

GOOD = rated("AA", "care", d(1))
ALL = [
    "expectedYieldPercent",
    "company",
    "rating",
    "agency",
    "couponPercent",
    "faceValue",
    "payoutCycle",
    "issuerType",
    "listingStatus",
    "maturityDate",
    "creditDay",
    "secured",
]
TWELVE = {
    "company": "Own Limited",
    "rating": "AA",
    "agency": "care",
    "unrated": False,
    "couponPercent": 9,
    "faceValue": money(1000),
    "payoutCycle": "annual",
    "issuerType": "ncd",
    "listingStatus": "listed",
    "maturityDate": "2030-01-01",
    "noEndDate": False,
    "creditDay": 1,
    "secured": True,
}


def missing(answer):
    assert (answer.status_code, answer.json["refusal"]["reason"]) == (409, "detailsMissing"), answer.json
    return answer.json["refusal"]["missing"]


def test_FEAT246_AC1_TC1_without_a_website_every_box_is_missing_and_nothing_is_stored(engine):
    before = engine.everything()
    assert missing(engine.save(expectedYieldPercent=None)) == ALL
    assert engine.everything() == before


def test_FEAT246_AC1_TC2_twelve_typed_boxes_save_a_bond_that_no_website_knows(engine):
    engine.websites(everyone=SourceFailed("unreachable"))
    engine.fetch()
    body = engine.save(ownValues=TWELVE)
    assert (body.status_code, body.json["company"], body.json["missing"]) == (201, "Own Limited", [])


@pytest.mark.parametrize(
    ("fact", "names"),
    [
        ("coupon_percent", ["couponPercent"]),
        ("face_value_minor", ["faceValue"]),
        ("payout_cycle", ["payoutCycle"]),
        ("issuer_type", ["issuerType"]),
        ("listing_status", ["listingStatus"]),
        ("maturity_on", ["maturityDate"]),
        ("credit_day", ["creditDay"]),
        ("secured", ["secured"]),
        ("company", ["company"]),
    ],
)
def test_FEAT246_AC1_TC3_each_box_that_the_websites_leave_empty_is_named(engine, fact, names):
    engine.fetch(whole_bond("nsdl", GOOD, **{fact: None}))
    assert missing(engine.save()) == names


def test_FEAT246_AC1_TC4_an_unknown_listing_is_an_empty_box(engine):
    engine.fetch(whole_bond("nsdl", GOOD, listing_status="unknown"))
    assert missing(engine.save()) == ["listingStatus"]


def test_FEAT246_AC2_TC5_unrated_no_end_date_at_maturity_and_a_coupon_of_0_are_full(engine):
    engine.fetch(whole_bond("nsdl", GOOD, coupon_percent=Decimal(0)))
    assert engine.save(broker="Grip").status_code == 201
    own = NO_OWN | {"unrated": True, "noEndDate": True, "payoutCycle": "atMaturity"}
    other = isin_of("1A1A")
    engine.fetch(whole_bond("nsdl", isin=other, company="Other Limited", credit_day=None, maturity_on=None), isin=other)
    body = engine.save(other, ownValues=own)
    assert (body.status_code, body.json["missing"]) == (201, [])


def test_FEAT246_AC3_TC6_the_order_of_the_refusals(engine):
    engine.saved(whole_bond("nsdl", GOOD), broker="Grip")
    other = isin_of("1A1A")
    engine.fetch(whole_bond("nsdl", isin=other, company="Old Limited", maturity_on=d(1)), isin=other)
    assert engine.save(other, risk=None).json["refusal"]["reason"] == "bondEnded"
    assert engine.save(broker="Grip", expectedYieldPercent=None).json["refusal"]["reason"] == "alreadyWatched"
    assert missing(engine.save(broker="Wint", risk=None, expectedYieldPercent=None)) == ["expectedYieldPercent"]
    third = isin_of("2B2B")
    engine.fetch(whole_bond("nsdl", rated("BB", "care"), isin=third, company="Low Limited"), isin=third)
    assert missing(engine.save(third, risk=None, expectedYieldPercent=None)) == ["expectedYieldPercent"]
    assert engine.save(third, risk=None).json["refusal"]["reason"] == "riskNotConfirmed"


def test_FEAT246_AC4_TC7_save_changes_uses_the_same_check_without_a_wait(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD, credit_day=None), ownValues=NO_OWN | {"creditDay": 5})
    before = engine.everything()
    assert missing(engine.change(bond["id"], ownValues=NO_OWN)) == ["creditDay"]
    assert missing(engine.change(bond["id"], expectedYieldPercent=None)) == ["expectedYieldPercent"]
    assert engine.everything() == before
    low = engine.change(bond["id"], ownValues=NO_OWN | {"creditDay": 6, "rating": "D", "agency": "care"})
    assert (low.status_code, low.json["rating"]) == (200, "D")


def incomplete(engine):
    """A bond that an earlier version saved without all details."""
    bond = engine.saved(whole_bond("nsdl", GOOD), broker="Grip")
    engine.phone.run("UPDATE bond_position SET offered_yield_percent = NULL")
    engine.phone.run("UPDATE bond_instrument SET credit_day = NULL")
    return bond


def test_FEAT246_AC5_TC8_a_bond_saved_before_stays_and_says_what_is_missing(engine):
    bond = incomplete(engine)
    assert engine.bonds().json["items"][0]["missing"] == ["expectedYieldPercent", "creditDay"]
    assert missing(engine.change(bond["id"], qty=2)) == ["expectedYieldPercent", "creditDay"]
    full = engine.change(bond["id"], qty=2, expectedYieldPercent=9, ownValues=NO_OWN | {"creditDay": 4})
    assert (full.status_code, full.json["missing"]) == (200, [])
    assert engine.remove(bond["id"]).status_code == 204


def test_FEAT246_AC7_TC42_the_day_of_the_end_date_is_no_credit_day(engine):
    bond = incomplete(engine)
    shown = [engine.bonds().json["items"][0], engine.detail(bond["id"]).json["bond"]]
    assert [(one["maturityDate"], one["creditDay"]) for one in shown] == [("2032-01-19", None)] * 2
    plan = shown[1]["payoutPlan"]
    assert (plan["nextInterestDate"], plan["nextInterestEstimated"]) == ("2027-01-19", True)
    typed = engine.change(bond["id"], expectedYieldPercent=9, ownValues=NO_OWN | {"creditDay": 19}).json
    assert (typed["creditDay"], typed["fieldSources"]["creditDay"], typed["missing"]) == (19, "user", [])


def test_FEAT246_AC7_TC43_save_asks_for_the_day_that_no_website_names(engine):
    found = engine.fetch(whole_bond("nsdl", GOOD, credit_day=None)).json
    assert (found["creditDay"], found["nextInterestDate"], found["nextInterestEstimated"]) == (None, "2027-01-19", True)
    assert missing(engine.save()) == ["creditDay"]
    body = engine.save(ownValues=NO_OWN | {"creditDay": 19}).json
    assert (body["creditDay"], body["fieldSources"]["creditDay"], body["missing"]) == (19, "user", [])


def test_FEAT246_AC7_TC44_a_bond_that_pays_at_maturity_needs_no_day(engine):
    engine.fetch(whole_bond("nsdl", GOOD, payout_cycle="atMaturity", credit_day=None))
    body = engine.save().json
    assert (body["creditDay"], body["missing"]) == (None, [])


def test_FEAT246_AC5_TC9_a_second_broker_of_an_incomplete_bond_needs_all_boxes(engine):
    incomplete(engine)
    assert missing(engine.save(broker="Wint")) == ["creditDay"]


def test_FEAT246_AC6_TC10_a_sync_never_empties_a_box(engine):
    engine.saved(whole_bond("nsdl", GOOD))
    for later in ([], [whole_bond("nse", GOOD, credit_day=None, secured=None, coupon_percent=None)]):
        engine.websites(*later)
        engine.phone.service(engine.answers).look_up(ISIN, "refreshIcon")
        assert engine.bonds().json["items"][0]["missing"] == []


@pytest.mark.parametrize("isin", [ISIN, "IN0020200294"])
@pytest.mark.parametrize("ratings", [{}, {"ended_ratings": (rated("AA", "care", d(1)),)}], ids=["told", "withdrawn"])
def test_FEAT246_AC2_TC11_a_rating_not_known_is_full_and_waits_30_seconds(engine, isin, ratings):
    engine.fetch(whole_bond("nsdl", isin=isin, **ratings), isin=isin)
    refusal = engine.save(isin, risk=None).json["refusal"]
    assert (refusal["reason"], refusal["risk"], refusal["waitSeconds"]) == ("riskNotConfirmed", "high", 30)
    assert (refusal["rating"], refusal["agency"], refusal["unrated"]) == (None, None, False)
    body = engine.save(isin)
    assert (body.status_code, body.json["missing"], body.json["rating"], body.json["agency"]) == (201, [], None, None)


def test_FEAT246_AC2_TC12_the_rating_of_another_agency_counts_when_one_withdrew(engine):
    engine.fetch(whole_bond("nsdl", rated("AA", "crisil", d(1)), ended_ratings=(rated("AA", "care", d(1)),)))
    body = engine.save(risk=None)
    assert (body.status_code, body.json["rating"], body.json["agency"]) == (201, "AA", "crisil")


def test_FEAT246_AC2_TC13_an_own_rating_counts_when_the_websites_withdrew_theirs(engine):
    engine.fetch(whole_bond("nsdl", ended_ratings=(rated("AA", "care", d(1)),)))
    body = engine.save(ownValues=NO_OWN | {"rating": "A", "agency": "icra"})
    assert (body.status_code, body.json["rating"], body.json["agency"]) == (201, "A", "icra")


def test_FEAT246_AC2_TC14_a_sync_that_withdraws_the_rating_leaves_nothing_missing(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD))
    engine.websites(whole_bond("nsdl", ended_ratings=(rated("AA", "care", d(1)),)))
    engine.phone.service(engine.answers).look_up(ISIN, "refreshIcon")
    now = engine.bonds().json["items"][0]
    assert (now["rating"], now["missing"]) == (None, [])
    assert "withdrawn" in str(engine.fetch().json["ratingHistory"])
    assert engine.change(bond["id"], qty=2).status_code == 200


def test_FEAT246_AC2_TC15_a_second_broker_of_a_typed_bond_still_needs_a_rating(engine):
    engine.save(ownValues=TWELVE, broker="Grip")
    assert missing(engine.save(broker="Wint", ownValues=TWELVE | {"rating": None, "agency": None})) == [
        "rating",
        "agency",
    ]
