"""The months of a goal that were over before it was made (FEAT-070)."""

import pytest
from goals_help import Goals


@pytest.fixture
def goals(engine):
    return Goals(engine)


def test_FEAT070_TC37_a_month_before_the_goal_was_made_is_not_counted(goals):
    row = goals.put("Late", "2026-07-15", "2027-12-31", 100, made_on="2026-10-20")
    found = goals.one(row).json
    states = [one["state"] for one in found["months"]]
    assert states[:6] == ["notCounted"] * 3 + ["missed"] * 2 + ["open"]
    assert set(states[6:]) == {"later"}
    assert goals.all().json["items"][0]["missedMonthsCount"] == 2
