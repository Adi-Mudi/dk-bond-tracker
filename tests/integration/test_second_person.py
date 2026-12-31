"""A second person counts only with a true and new deed of a maker (kit point 4.3 of 01-01-07)."""

import datetime
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "config/scripts"))
import second_person

TODAY = datetime.date(2026, 12, 31)
USED = {"mutmut", "import-linter"}
MERGED = {"what": "merged", "on": "2026-09-12", "page": "https://github.com/boxed/mutmut/pull/569"}
PUBLISHED = {
    "what": "published",
    "on": "2026-09-12",
    "page": "https://github.com/boxed/mutmut/releases/tag/3.8.0",
}
ROW = {
    "package": "mutmut",
    "maker": "boxed",
    "maker_at_github": "Boxed-Code",
    "same_human": "both pages name the same human",
    "project": "boxed/mutmut",
    "person": "nicklafleur",
    "deeds": [MERGED, PUBLISHED],
}


def test_a_second_person_with_a_new_deed_counts():
    assert second_person.gaps([ROW], USED, TODAY) == []
    assert second_person.counted([ROW], USED, TODAY) == {"mutmut"}


@pytest.mark.parametrize(
    ("changed", "said"),
    [
        ({"deeds": []}, "no deed of nicklafleur"),
        ({"deeds": [MERGED | {"what": "wrote"}]}, "is no deed of a maker"),
        ({"deeds": [MERGED, MERGED | {"what": "reviewed"}]}, "is no deed of a maker"),
        ({"deeds": [MERGED | {"page": "https://github.com/boxed/mutmut/commit/569"}]}, "is no page of GitHub"),
        ({"deeds": [MERGED | {"page": "https://example.org/boxed/mutmut/pull/569"}]}, "is no page of GitHub"),
        ({"deeds": [MERGED | {"page": PUBLISHED["page"]}]}, "is no page of GitHub"),
        ({"deeds": [MERGED | {"on": "2027-01-01"}]}, "is no day that has been"),
        ({"deeds": [MERGED | {"on": "2026-09-31"}]}, "is no day that has been"),
        ({"deeds": [MERGED | {"on": None}]}, "is no day that has been"),
        ({"deeds": [MERGED | {"on": "2025-12-30"}]}, "more than 12 months ago"),
        ({"deeds": [MERGED | {"page": "https://github.com/pytest-dev/pytest-cov/pull/760"}]}, "in another project"),
        ({"project": "pytest-dev/pytest-cov"}, "in another project"),
        ({"person": "Boxed"}, "is the owner"),
        ({"person": "boxed-code"}, "is the owner"),
        ({"person": "dependabot[bot]"}, "is a robot"),
        ({"person": "pre-commit-ci-bot"}, "is a robot"),
        ({"person": "Dependabot"}, "is a robot"),
        ({"person": "github-actions"}, "is a robot"),
        ({"person": ""}, "the row needs"),
        ({"person": "boxed "}, "the row needs"),
        ({"maker": None}, "the row needs"),
        ({"maker_at_github": None}, "the row needs"),
        ({"same_human": ""}, "the row needs"),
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


def github(login="nicklafleur", kind="User", day="2026-09-12", writer="t-roi33", **more):
    who = {"login": login, "type": kind}
    told = {
        "repos/boxed/mutmut/pulls/569": {
            "user": {"login": writer},
            "merged_by": who,
            "merged_at": f"{day}T10:00:00Z",
        },
        "repos/boxed/mutmut/releases/tags/3.8.0": {"author": who, "published_at": f"{day}T22:05:54Z"},
        "repos/boxed/mutmut": {"full_name": "boxed/mutmut"},
        "repos/old/mutmut": {"full_name": "boxed/mutmut"},
        "repos/other/mutmut": {"full_name": "other/mutmut"},
    }
    return (told | more).get


def pypi(*owners, page="https://github.com/boxed/mutmut/issues"):
    roles = [{"role": "Owner", "user": owner} for owner in owners or ("boxed",)]
    return {"mutmut": {"ownership": {"roles": roles}, "info": {"project_urls": {"Issues": page}}}}.get


def test_a_true_row_is_true_at_pypi_and_github():
    assert second_person.untrue([ROW], github(), pypi()) == []


def test_a_project_that_moved_is_the_same_project():
    assert second_person.untrue([ROW], github(), pypi(page="https://github.com/old/mutmut")) == []


@pytest.mark.parametrize(
    "ask",
    [
        github(login="boxed"),
        github(kind="Bot"),
        github(day="2026-09-13"),
        github(**{"repos/boxed/mutmut/pulls/569": None, "repos/boxed/mutmut/releases/tags/3.8.0": {"author": None}}),
    ],
)
def test_a_deed_that_github_does_not_know_is_found(ask):
    found = second_person.untrue([ROW], ask, pypi())
    assert len(found) == 2 and all("second person of mutmut" in one for one in found)


def test_the_own_work_of_the_person_is_no_deed():
    assert ["is the own work" in one for one in second_person.untrue([ROW], github(writer="NickLaFleur"), pypi())] == [
        True
    ]


@pytest.mark.parametrize(
    ("registry", "said"),
    [
        (pypi("nobody"), "PyPI names the owner nobody"),
        (pypi("boxed", "nicklafleur"), "PyPI names the owner boxed, nicklafleur"),
        (pypi(page="https://github.com/other/mutmut"), "does not name the project"),
        (pypi(page="https://example.org/boxed/mutmut"), "does not name the project"),
    ],
)
def test_a_wrong_maker_or_project_is_found(registry, said):
    found = second_person.untrue([ROW], github(), registry)
    assert len(found) == 1 and said in found[0]


def test_no_answer_proves_nothing():
    assert len(second_person.untrue([ROW], lambda _: None, lambda _: None)) == 4
