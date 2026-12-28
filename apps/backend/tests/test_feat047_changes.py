"""Sync shows what changed (FE-D-51): what is new, what it was before, and when it is seen."""

import datetime as dt
from decimal import Decimal

import pytest
from backend.src.features.sync.gateways.client import SourceFailed
from backend.src.features.sync.news import changed
from stored import CRISIL, ISIN, d, rated, whole_bond
from watchlist_help import isin_of, money

OTHER = isin_of("1B1B")
GOOD = rated("AA", "care", d(1))


def later(engine, *facts, isin=ISIN, **more):
    """The same Fetch or Sync of the websites some time later."""
    engine.phone.now += dt.timedelta(hours=1)
    engine.websites(*facts, **more)
    engine.fetch(isin=isin)


def news(engine, bond):
    """Whether the bond is new, and the old values of its changed facts."""
    body = engine.detail(bond).json
    old = {name: value for name, value in body["before"].items() if value not in (None, False)}
    return body["bond"]["hasNewDetails"], old


def new_ones(engine):
    page = engine.bonds().json
    return page["counts"]["newDetails"], {one["isin"] for one in page["items"] if one["hasNewDetails"]}


def seen(engine, bond, **more):
    engine.phone.now += dt.timedelta(minutes=1)
    return engine.ask("markChangesSeen", "POST", f"/watch/bonds/{bond}/seen", **more)


def test_FEAT047_AC6_TC14_a_changed_fact_is_new_with_its_old_value(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    assert (new_ones(engine), news(engine, bond)) == ((0, set()), (False, {}))
    later(engine, whole_bond("nse", GOOD, coupon_percent=Decimal("9.10")))
    assert (new_ones(engine), news(engine, bond)) == ((1, {ISIN}), (True, {"couponPercent": 9.5}))
    assert engine.detail(bond).json["facts"]["couponPercent"] == 9.1


def test_FEAT047_AC6_TC15_every_fact_of_the_page_has_its_old_value(engine):
    first = whole_bond("nse", GOOD, secured=True, cover_percent=Decimal(105), cover_kind="principal")
    bond = engine.saved(first)["id"]
    other = {
        "coupon_percent": Decimal("9.10"),
        "face_value_minor": 100_000,
        "payout_cycle": "annual",
        "maturity_on": d(19, 1, 2033),
        "issuer_type": "corporate_bond",
        "listing_status": "unlisted",
        "credit_day": 20,
        "secured": True,
        "cover_percent": Decimal(110),
        "cover_kind": "principal",
    }
    later(engine, whole_bond("nse", rated("AA+", "care", d(15)), **other))
    fresh, old = news(engine, bond)
    assert fresh
    assert old == {
        "rating": "AA",
        "couponPercent": 9.5,
        "faceValue": money(100_000),
        "payoutCycle": "monthly",
        "maturityDate": "2032-01-19",
        "issuerType": "ncd",
        "listingStatus": "listed",
        "creditDay": 19,
        "coverPercent": 105,
    }


def test_FEAT047_AC6_TC16_no_end_date_before(engine):
    bond = engine.saved(whole_bond("nse", GOOD, maturity_on=None, no_end_date=True))["id"]
    later(engine, whole_bond("nse", GOOD))
    assert news(engine, bond) == (True, {"noEndDate": True})
    assert seen(engine, bond).status_code == 204
    later(engine, whole_bond("nse", GOOD, maturity_on=None, no_end_date=True))
    assert news(engine, bond) == (True, {"maturityDate": "2032-01-19"})


def test_FEAT047_AC7_TC17_open_details_take_new_away_at_every_broker(engine):
    first = engine.saved(whole_bond("nse", GOOD), broker="Grip")["id"]
    second = engine.saved(broker="GoldenPi")["id"]
    engine.saved(whole_bond("nse", GOOD, isin=OTHER, company="Other Limited"), isin=OTHER)
    later(engine, whole_bond("nse", GOOD, credit_day=7))
    later(engine, whole_bond("nse", GOOD, isin=OTHER, company="Other Limited", credit_day=8), isin=OTHER)
    assert new_ones(engine) == (2, {ISIN, OTHER})
    assert engine.bonds(status="Danger").json["counts"]["newDetails"] == 2, "a filter does not change the number"
    assert news(engine, first)[0], "reading the Details marks nothing by itself"
    assert seen(engine, first).status_code == 204
    assert new_ones(engine) == (1, {OTHER})
    for bond in (first, second):
        assert news(engine, bond) == (False, {"creditDay": 19}), "the old value stays until the next Sync"


def test_FEAT047_AC7_TC18_the_next_sync_takes_the_old_value_away(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    later(engine, whole_bond("nse", GOOD, credit_day=7))
    seen(engine, bond)
    later(engine, whole_bond("nse", GOOD, credit_day=7))
    assert (new_ones(engine), news(engine, bond)) == ((0, set()), (False, {}))


def test_FEAT047_AC8_TC19_what_was_not_seen_stays_new_and_adds_up(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    later(engine, whole_bond("nse", GOOD, coupon_percent=Decimal("9.60")))
    later(engine, whole_bond("nse", GOOD, coupon_percent=Decimal("9.70")))
    later(engine, whole_bond("nse", GOOD, coupon_percent=Decimal("9.70")))
    later(engine, everyone=SourceFailed("unreachable"))
    assert news(engine, bond) == (True, {"couponPercent": 9.5})
    later(engine, whole_bond("nse", GOOD))
    assert (new_ones(engine), news(engine, bond)) == ((0, set()), (False, {})), "it came back"


def test_FEAT047_AC8_TC20_nothing_from_before_the_first_save_is_new(engine):
    engine.fetch(whole_bond("nse", GOOD, credit_day=5))
    later(engine, whole_bond("nse", GOOD, credit_day=6))
    bond = engine.save().json["id"]
    assert (new_ones(engine), news(engine, bond)) == ((0, set()), (False, {}))


def test_FEAT047_AC8_TC21_an_own_value_stays_and_the_website_change_is_told(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    own = {name: None for name in ("company", "rating", "agency", "faceValue", "payoutCycle", "issuerType")}
    own |= dict.fromkeys(("listingStatus", "maturityDate", "creditDay", "secured"))
    version = engine.detail(bond).headers["ETag"]
    typed = own | {"couponPercent": 9.6, "unrated": False, "noEndDate": False}
    assert engine.change(bond, headers={"If-Match": version}, ownValues=typed).status_code == 200
    later(engine, whole_bond("nse", GOOD, coupon_percent=Decimal("9.55")))
    body = engine.detail(bond).json
    assert (body["bond"]["couponPercent"], body["bond"]["ownValues"]["couponPercent"]) == (9.6, 9.6)
    assert (body["before"]["couponPercent"], body["facts"]["couponPercent"]) == (9.5, 9.55)


def test_FEAT047_AC8_TC22_a_lowered_rating_is_new_and_keeps_its_alert(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    later(engine, whole_bond("nse", GOOD, rated("BB", "care", d(15))))
    assert news(engine, bond) == (True, {"rating": "AA"})
    assert len(engine.alerts().json["items"]) == 1
    seen(engine, bond)
    assert len(engine.alerts().json["items"]) == 1, "only Dismiss takes the alert away"


def test_FEAT047_XC3_TC23_a_repeat_is_stored_once_and_a_bond_that_is_gone_is_404(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    later(engine, whole_bond("nse", GOOD, credit_day=7))
    key = "00000000-0000-4000-8000-000000000001"
    seen(engine, bond, key=key)
    first = engine.rows("SELECT changes_seen_at FROM bond_instrument WHERE isin = ?", ISIN)
    seen(engine, bond, key=key)
    assert engine.rows("SELECT changes_seen_at FROM bond_instrument WHERE isin = ?", ISIN) == first
    engine.remove(bond)
    assert seen(engine, bond).status_code == 404


@pytest.mark.parametrize(
    ("rows", "old"),
    [
        ([(None, "90000")], {}),
        ([(None, "90000"), ("90000", "91000")], {"coupon_percent": Decimal(9)}),
        ([("unknown", "90000")], {}),
        ([("90000", "91000"), ("91000", "90000")], {}),
        ([("90000", None)], {}),
        ([], {}),
    ],
    ids=["was empty", "empty, then changed", "was not known", "came back", "no longer told", "nothing"],
)
def test_FEAT047_AC8_TC24_empty_before_and_back_again_are_no_change(rows, old):
    assert changed(("coupon_percent", before, now, at) for at, (before, now) in enumerate(rows)) == old
    assert changed([("no_such_fact", "1", "2", 1)]) == {}


def test_FEAT047_AC6_TC25_the_same_grade_of_another_agency_is_no_change(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    later(engine, whole_bond("nse", GOOD, CRISIL, rated("AA", "icra", d(18))))
    assert news(engine, bond) == (False, {})


def test_FEAT047_XC3_TC48_two_changes_in_one_millisecond_are_both_kept(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    later(engine, whole_bond("nse", GOOD, coupon_percent=Decimal("9.60")))
    engine.phone.step, now = dt.timedelta(0), engine.phone.now
    for coupon in ("9.70", "9.80"):
        engine.phone.now = now
        engine.websites(whole_bond("nse", GOOD, coupon_percent=Decimal(coupon)))
        engine.fetch(isin=ISIN)
    told = engine.rows("SELECT new_value FROM instrument_change ORDER BY changed_at")
    assert told == [("96000",), ("97000",), ("98000",)]
    assert news(engine, bond) == (True, {"couponPercent": 9.5})


def test_FEAT047_AC7_TC49_new_goes_away_also_after_the_clock_was_ahead(engine):
    bond, right = engine.saved(whole_bond("nse", GOOD))["id"], engine.phone.now
    engine.phone.now += dt.timedelta(days=400)
    later(engine, whole_bond("nse", GOOD, credit_day=7))
    engine.phone.now = right
    assert new_ones(engine) == (1, {ISIN})
    assert seen(engine, bond).status_code == 204
    assert new_ones(engine) == (0, set())


def test_FEAT047_AC7_TC51_a_change_in_the_millisecond_of_the_look_is_new(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    assert seen(engine, bond).status_code == 204
    at = engine.rows("SELECT changes_seen_at FROM bond_instrument WHERE isin = ?", ISIN)[0][0]
    engine.phone.step = dt.timedelta(0)
    engine.phone.now = dt.datetime.fromtimestamp((at + 0.3) / 1000, engine.phone.now.tzinfo)
    engine.websites(whole_bond("nse", GOOD, credit_day=7))
    engine.fetch(isin=ISIN)
    assert news(engine, bond) == (True, {"creditDay": 19})


def test_FEAT047_AC6_TC52_a_clock_that_goes_back_hides_no_change(engine):
    bond = engine.saved(whole_bond("nse", GOOD))["id"]
    seen(engine, bond)
    engine.phone.now -= dt.timedelta(days=2)
    later(engine, whole_bond("nse", GOOD, coupon_percent=Decimal("9.10")))
    assert news(engine, bond) == (True, {"couponPercent": 9.5})
    later(engine, whole_bond("nse", GOOD, coupon_percent=Decimal("9.20")))
    assert news(engine, bond) == (True, {"couponPercent": 9.5})
    assert seen(engine, bond).status_code == 204
    assert new_ones(engine) == (0, set())
