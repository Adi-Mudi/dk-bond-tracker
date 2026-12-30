"""Each old fault names its repair and its test, and Git has both: planted mistakes must be found."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_closed_faults", ROOT / "config/scripts/check_closed_faults.py")
faults = importlib.util.module_from_spec(spec)
spec.loader.exec_module(faults)
ALL = json.loads((ROOT / faults.RECORD).read_text(encoding="utf-8"))["faults"]
ONE = next(one for one in ALL if one["issue"] == 523)


def test_git_proves_the_whole_record():
    assert [gap for one in ALL for gap in faults.fault_gaps(one)] == []


def test_the_checks_run_on_every_change_and_every_day():
    assert "check_closed_faults.py\n" in (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "check_closed_faults.py --github" in (ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8")


@pytest.mark.parametrize(("change", "words"), [
    (lambda one: one["repair"].update(commit="0123456789"), "of the repair is not in our history"),
    (lambda one: one["test"].update(file="0123456789:tests/a.py"), "of the test is not in our history"),
    (lambda one: one["repair"].update(commit="3e22d95b0d"), "names neither the issue nor the pull request"),
    (lambda one: one["test"].update(name="test_nobody_wrote"), "has no test 'test_nobody_wrote'"),
    (lambda one: one["test"].update(file="484624c9d8:tests/none.py"), "484624c9d8:tests/none.py has no test"),
    (lambda one: one.update(test=None), "no test, and no note"),
])
def test_a_false_link_is_found(change, words):
    one = copy.deepcopy(ONE)
    change(one)
    assert any(words in gap for gap in faults.fault_gaps(one))


def test_github_is_compared_with_the_record():
    said = {ONE["issue"]: "Done.\n" + faults.words(ONE)}
    assert faults.github_gaps([ONE], [523], said.get) == []
    assert "#77: a closed fault that is not in" in faults.github_gaps([ONE], [523, 77], said.get)[0]
    assert "does not name the repair" in faults.github_gaps([ONE], [523], lambda _: "Done.")[0]
