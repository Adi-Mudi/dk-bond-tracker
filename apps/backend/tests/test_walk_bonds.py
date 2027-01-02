"""The 13 invented bonds of the walk by hand (FEAT-033, apps/frontend/integration_test/walk_test.dart), on a computer."""

import pytest
import test_feat242_journey_engine as journeys
from journey_engine import GOVERNMENT, WALK

phone = journeys.phone  # the fixture of the journeys


@pytest.mark.parametrize("isin", WALK)
def test_FEAT033_every_bond_of_the_walk_has_all_facts(phone, isin):
    facts = journeys.look_up(phone, isin).get_json()
    assert facts["state"] == "found"
    company, grade, _, coupon, face, end, first = WALK[isin]
    assert (facts["company"], facts["rating"], facts["unrated"]) == (company, grade, grade is None)
    assert (facts["couponPercent"], facts["faceValue"]["amountMinor"]) == (coupon, face * 100)
    assert (facts["maturityDate"], facts["creditDay"]) == (end, int(first[-2:]))
    assert (facts["issuerType"] == "government") == (isin == GOVERNMENT)
    assert None not in (facts["payoutCycle"], facts["listingStatus"], facts["secured"], facts["issuerType"])


def test_FEAT033_the_walk_has_13_bonds_of_13_companies():
    assert len(WALK) == len({one[0] for one in WALK.values()}) == 13
