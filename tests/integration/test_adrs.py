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


@pytest.mark.parametrize("words", ["android-version-catalog", "right-to-left", "http-inside-the-phone"])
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
    assert "weekly, grouped by kind" in old["reason"]
    assert BOT in old["status"]
    assert "once a month" in DATA[BOT]["reason"]
    assert "each big step alone" in DATA[BOT]["reason"]


@pytest.mark.parametrize("name", [one for one in NAMES if one.startswith("design/db/adr/")])
def test_a_changed_sentence_of_every_database_decision_is_found(name):
    text = json.dumps(DATA[name], ensure_ascii=False)
    word = max(adrs.core(DATA[name]).split(), key=lambda one: len(one) if one.isalpha() else 0)
    assert adrs.rewritten(name, DATA[name], json.loads(text.replace(word, "otherwise")))


def test_a_replaced_decision_keeps_its_words_and_an_option_its_reason():
    new = copy.deepcopy(DATA[BOT])
    new["status"] = "superseded by docs/adr/0099-new.json"
    assert adrs.rewritten(BOT, DATA[BOT], new) == []
    new["reason"] = "another one"
    assert adrs.rewritten(BOT, DATA[BOT], new)
    http = "docs/adr/0045-http-inside-the-phone.json"
    old = {**DATA[http], "status": "accepted"}   # it was replaced on 2026-12-31
    new = copy.deepcopy(old)
    new["considered_options"][1]["result"] = "rejected: too much work"
    assert adrs.rewritten(http, old, new)


def test_a_record_that_is_gone_and_an_unknown_base_are_found():
    less = [name for name in NAMES if "/0020-" not in name]
    assert any("0020-" in one for one in adrs.taken_away(ROOT, "HEAD", less))
    assert adrs.taken_away(ROOT, "HEAD", NAMES) == []
    assert "is gone" not in str(adrs.list_gaps(NAMES, (ROOT / "docs/adr/README.md").read_text(encoding="utf-8")))
    assert any("0020-" in one for one in adrs.list_gaps(less, (ROOT / "docs/adr/README.md").read_text(encoding="utf-8")))
    assert adrs.main(["--base", "origin/none"]) == 1


def test_an_accepted_record_without_a_decision_is_found(monkeypatch):
    monkeypatch.setattr(adrs.rt, "load", lambda path: {"status": "accepted", "considered_options": []})
    assert adrs.main([]) == 1
    assert adrs.core({"status": "accepted"}) == ""


@pytest.mark.parametrize(("line", "count"), [("- Rejected: a file for each year.", 1), ("- Alternatives: none was better (refused)", 1), ("- Options: (1) a; (2) b", 1), ("- Decision: x", 0)])
def test_the_options_of_a_text_record_may_be_a_point(line, count):
    record = adrs.rt.new("design/db/adr/0099-x.json", f"# ADR\n\n- Status: accepted\n{line}\n", "x", "2026-12-31")
    assert adrs.rejected(record) == count


def test_the_check_runs_with_all_others():
    assert "check_adrs.py --base origin/feat" in (ROOT / "Makefile").read_text(encoding="utf-8")


@pytest.mark.parametrize(("today", "found"), [("2028-12-30", []), ("2028-12-31", ["0064"]), ("2029-12-31", ["0063", "0064"])])
def test_a_decision_on_hold_is_looked_at_again_on_its_day(today, found):
    data = {name: adrs.rt.load(ROOT / name) for name in NAMES}
    assert [one.split("/")[-1][:4] for one in adrs.over(data, today)] == found
    assert adrs.over({"a": {"status": "superseded by b", "revisit_when": "2028-12-31"}}, today) == []
