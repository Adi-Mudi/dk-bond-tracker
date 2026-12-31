"""The second look before a release: one check red or missing means no release (docs/source-policy.json, before_a_release)."""

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_green", ROOT / "config/scripts/check_green.py")
look = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(look)
NEEDED = ["code", "test"]


def runs(**results):
    return [{"name": name.replace("_", " "), "status": "completed", "conclusion": result, "id": n} for n, (name, result) in enumerate(results.items())]


def test_all_green_is_a_release():
    assert look.problems([("PR 2", runs(code="success", test="success", settings="skipped"))], NEEDED) == ([], [])


def test_red_and_missing_checks_stop_the_release():
    bad, waiting = look.problems([("PR 2", runs(code="failure"))], NEEDED)
    assert bad == ["code: failure in PR 2", "test: missing in PR 2"]
    assert waiting == []


def test_a_needed_check_that_was_skipped_is_missing():
    assert look.problems([("PR 2", runs(code="skipped", test="success"))], NEEDED)[0] == ["code: missing in PR 2"]


def test_the_journeys_count_when_they_ran():
    green = runs(code="success", test="success")
    for result in ("failure", "cancelled", "timed_out", "action_required"):
        assert look.problems([("PR 2", green + runs(Android_API_36=result))], NEEDED)[0] == [f"Android API 36: {result} in PR 2"]


def test_a_later_change_does_not_hide_the_red_journeys_of_an_earlier_one():
    green = runs(code="success", test="success")
    older = ("PR 1", green + runs(pictures="failure"))
    assert look.problems([("PR 2", green), older], NEEDED)[0] == ["pictures: failure in PR 1"]
    assert look.problems([("PR 2", green + runs(pictures="success")), older], NEEDED)[0] == []


def test_the_newest_run_of_a_check_counts():
    old, new = runs(code="failure")[0] | {"id": 1}, runs(code="success")[0] | {"id": 9}
    assert look.problems([("PR 2", [new, old, *runs(test="success")])], NEEDED)[0] == []


def test_a_check_that_still_runs_is_waited_for():
    running = [{"name": "Android API 28", "status": "in_progress", "conclusion": None, "id": 5}]
    assert look.problems([("PR 2", runs(code="success", test="success") + running)], NEEDED) == ([], ["Android API 28 in PR 2"])


def test_a_change_without_a_pull_request_has_no_checks():
    assert look.problems([("commit abc", [])], NEEDED)[0] == ["code: missing in commit abc", "test: missing in commit abc"]


def test_the_commits_since_the_last_release():
    log = "c3 Merge pull request #3\nb2 Merge pull request #2\na1 chore(release): 1.0.0+x\n90 Merge pull request #1"
    assert look.since_release(log) == ["c3", "b2"]


def test_the_needed_checks_are_those_of_the_rule():
    policy = json.loads((ROOT / "docs/source-policy.json").read_text(encoding="utf-8"))
    names = look.needed(policy)
    assert "code" in names
    assert all(name in policy["merge"][0] for name in names)


def test_the_release_waits_for_the_look():
    text = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    look_job, rest = re.split(r"\n  look:.*\n", text)[1].split("\n  reminder:")
    job = rest.split("\n  release:\n")[1]
    assert "needs: look" in job
    assert "always()" not in job
    assert "check_green.py" in look_job
