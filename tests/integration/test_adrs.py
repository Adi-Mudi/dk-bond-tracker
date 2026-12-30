"""Every decision has its page with the options that were rejected, and an accepted one is never rewritten."""

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "design/architecture/adr"), str(ROOT / "tools/records")]
import check_adrs as adrs  # noqa: E402 - the folders stand in the path only now

NAMES = adrs.records(ROOT)
DATA = {name: json.loads((ROOT / name).read_text(encoding="utf-8")) for name in NAMES}
BOT = "docs/adr/0042-update-bot-big-updates-alone.json"
OLD = "docs/adr/0002-stage-locks.json"
PAGE = "docs/adr/0046-other-options-of-seven-old-decisions.json"


def test_all_decisions_of_the_project_are_complete():
    assert len(NAMES) > 90
    assert adrs.main([]) == 0


@pytest.mark.parametrize("words", ["android-versions", "right-to-left", "http-inside-the-phone"])
def test_the_three_missing_decisions_have_their_page(words):
    name = next(one for one in NAMES if words in one)
    assert adrs.rejected(DATA[name]) >= 2
    assert DATA[name]["revisit_when"]


def test_a_decision_without_a_rejected_option_is_found():
    data = copy.deepcopy(DATA)
    data[BOT]["considered_options"] = data[BOT]["considered_options"][:1]
    assert adrs.option_gaps(data) == [f"{BOT}: names no option that was rejected"]


def test_an_old_decision_needs_the_later_page():
    data = copy.deepcopy(DATA)
    data[PAGE]["decisions"] = [one for one in data[PAGE]["decisions"] if one["record"] != OLD]
    assert adrs.option_gaps(data) == [f"{OLD}: names no option that was rejected"]


@pytest.mark.parametrize("field", ["reason", "decision_outcome"])
def test_an_accepted_decision_that_was_rewritten_is_found(field):
    new = copy.deepcopy(DATA[BOT])
    new[field] += " and something else"
    assert "rewritten" in adrs.rewritten(BOT, DATA[BOT], new)[0]
    new["status"] = "superseded by docs/adr/0099-new.json"
    assert adrs.rewritten(BOT, DATA[BOT], new) == []


def test_a_new_option_and_changed_words_of_a_text_record_are_found():
    new = copy.deepcopy(DATA[BOT])
    new["considered_options"].append({"option": "another robot", "result": "rejected"})
    assert adrs.rewritten(BOT, DATA[BOT], new)
    text = json.loads(json.dumps(DATA[OLD]).replace("open for revision", "closed for ever"))
    assert text != DATA[OLD]
    assert adrs.rewritten(OLD, DATA[OLD], text)


def test_a_moved_file_and_a_raised_version_are_no_new_decision():
    name = "docs/adr/0022-android-toolchain.json"
    old = json.loads(json.dumps(DATA[name], ensure_ascii=False).replace("9.9.4", "9.3.1"))
    old["reason"] = old["reason"] + " see docs/old/place.md"
    new = copy.deepcopy(DATA[name])
    new["reason"] = new["reason"] + " see docs/new/place.json"
    assert adrs.rewritten(name, old, new) == []


def test_a_double_number_and_a_record_that_the_list_does_not_name_are_found():
    found = adrs.list_gaps(["docs/adr/0001-a.json", "docs/adr/0001-b.json"], "0001-a.json")
    assert len(found) == 2


def test_the_robot_decision_of_december_22_stands_as_it_was_decided():
    old = DATA["docs/adr/0033-update-bot.json"]
    assert "grouped by kind" in old["reason"]
    assert BOT in old["status"]


def test_the_check_runs_with_all_others():
    assert "check_adrs.py --base origin/feat" in (ROOT / "Makefile").read_text(encoding="utf-8")
