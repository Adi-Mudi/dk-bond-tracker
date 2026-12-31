"""A second person counts only with a true and new deed of a maker (kit point 4.3 of 01-01-07)."""

import datetime
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "config/scripts"))
import second_person

TODAY = datetime.date(2026, 12, 31)
USED = {"mutmut", "import-linter"}
MERGED = {"what": "merged", "on": "2026-09-12", "page": "https://github.com/boxed/mutmut/pull/566"}
PUBLISHED = {
    "what": "published",
    "on": "2026-09-12",
    "page": "https://github.com/boxed/mutmut/releases/tag/3.8.0",
}
ROW = {"package": "mutmut", "maker": "boxed", "person": "nicklafleur", "deeds": [MERGED, PUBLISHED]}


def test_a_second_person_with_a_new_deed_counts():
    assert second_person.gaps([ROW], USED, TODAY) == []
    assert second_person.counted([ROW], USED, TODAY) == {"mutmut"}


@pytest.mark.parametrize(
    ("changed", "said"),
    [
        ({"deeds": []}, "no deed of nicklafleur"),
        ({"deeds": [MERGED | {"what": "wrote"}]}, "is no deed of a maker"),
        ({"deeds": [MERGED, MERGED | {"what": "reviewed"}]}, "is no deed of a maker"),
        ({"deeds": [MERGED | {"page": "https://github.com/boxed/mutmut/commit/566"}]}, "is no page of GitHub"),
        ({"deeds": [MERGED | {"page": "https://example.org/boxed/mutmut/pull/566"}]}, "is no page of GitHub"),
        ({"deeds": [MERGED | {"page": PUBLISHED["page"]}]}, "is no page of GitHub"),
        ({"deeds": [MERGED | {"on": "2027-01-01"}]}, "is no day that has been"),
        ({"deeds": [MERGED | {"on": "2026-09-31"}]}, "is no day that has been"),
        ({"deeds": [MERGED | {"on": None}]}, "is no day that has been"),
        ({"deeds": [MERGED | {"on": "2025-12-30"}]}, "more than 12 months ago"),
        ({"person": "Boxed"}, "is the owner"),
        ({"person": "dependabot[bot]"}, "is a robot"),
        ({"person": "pre-commit-ci-bot"}, "is a robot"),
        ({"person": ""}, "names no package"),
        ({"maker": None}, "names no package"),
        ({"package": "flask"}, "is used no more"),
    ],
)
def test_a_row_that_proves_nothing_is_refused_and_does_not_count(changed, said):
    row = ROW | changed
    found = second_person.gaps([row], USED, TODAY)
    assert found and said in found[0]
    assert second_person.counted([row], USED, TODAY) == set()


def test_the_last_day_of_the_twelve_months_still_counts():
    row = ROW | {"deeds": [MERGED | {"on": "2025-12-31"}]}
    assert second_person.gaps([row], USED, TODAY) == []
    assert "more than 12 months ago" in second_person.gaps([row], USED, TODAY + datetime.timedelta(days=1))[0]


def test_two_rows_for_one_part_are_refused():
    assert second_person.counted([ROW, ROW | {"package": "Mutmut"}], USED, TODAY) == set()


def github(login="nicklafleur", kind="User", day="2026-09-12"):
    who = {"login": login, "type": kind}
    told = {
        "repos/boxed/mutmut/pulls/566": {"merged_by": who, "merged_at": f"{day}T10:00:00Z"},
        "repos/boxed/mutmut/releases/tags/3.8.0": {"author": who, "published_at": f"{day}T22:05:54Z"},
    }
    return told.get


def test_a_true_deed_is_true_at_github():
    assert second_person.untrue([ROW], github()) == []


@pytest.mark.parametrize(
    "ask",
    [
        github(login="boxed"),
        github(kind="Bot"),
        github(day="2026-09-13"),
        lambda _: None,
        lambda _: {"merged_by": None},
    ],
)
def test_a_deed_that_github_does_not_know_is_found(ask):
    found = second_person.untrue([ROW], ask)
    assert len(found) == 2 and all("second person of mutmut" in one for one in found)
