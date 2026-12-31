"""The component inventory lists the parts of other people exactly as the register does (kit: Adding a Library 9.7, ADR-0065)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("handoff", ROOT / "docs/reviews/requirements/gen_handoff_files.py")
handoff = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(handoff)
FACTS = ("name", "version", "owner", "decision")


def record(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def checked(monkeypatch, capsys, change):
    """What --check says when one of the two lists was changed."""
    load = handoff.rt.load

    def changed(path):
        data = load(path)
        change(Path(path).name, data)
        return data

    monkeypatch.setattr(handoff.rt, "load", changed)
    monkeypatch.setattr(sys, "argv", ["gen_handoff_files.py", "--check"])
    with pytest.raises(SystemExit) as end:
        handoff.main()
    return end.value.code, capsys.readouterr().out


def test_both_lists_name_the_same_parts_with_version_owner_and_decision():
    register = [{fact: part[fact] for fact in FACTS} for part in record(handoff.REGISTER)["components"]]
    assert record(handoff.INVENTORY)["libraries"] == register
    assert all((ROOT / part["decision"].split(" (")[0]).is_file() for part in register)


def test_the_two_lists_of_today_pass(monkeypatch, capsys):
    assert checked(monkeypatch, capsys, lambda name, data: None)[0] == 0


@pytest.mark.parametrize("fact", FACTS)
def test_a_part_that_differs_in_one_fact_is_found(monkeypatch, capsys, fact):
    def change(name, data):
        if name == "stack-register.json":
            data["components"][0][fact] = "another"

    code, said = checked(monkeypatch, capsys, change)
    assert code == 1
    assert "component-inventory.json (libraries)" in said


@pytest.mark.parametrize("file, key", [("stack-register.json", "components"), ("component-inventory.json", "libraries")])
def test_a_part_that_stands_in_one_list_only_is_found(monkeypatch, capsys, file, key):
    code, said = checked(monkeypatch, capsys, lambda name, data: data[key].pop() if name == file else None)
    assert code == 1
    assert "component-inventory.json (libraries)" in said


def test_a_part_without_an_owner_is_an_error(monkeypatch, capsys):
    def change(name, data):
        if name == "stack-register.json":
            data["components"][0]["owner"] = ""

    code, said = checked(monkeypatch, capsys, change)
    assert code == 1
    assert "has no owner" in said


def test_a_new_part_leaves_the_pieces_of_the_pages_alone(monkeypatch, tmp_path):
    before = record(handoff.INVENTORY)
    target = tmp_path / handoff.INVENTORY
    target.parent.mkdir(parents=True)
    target.write_text((ROOT / handoff.INVENTORY).read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(handoff, "ROOT", tmp_path)
    part = dict.fromkeys(FACTS, "a new part")
    handoff.save_libraries([*before["libraries"], part])
    after = json.loads(target.read_text(encoding="utf-8"))
    assert after["libraries"] == [*before["libraries"], part]
    assert (after["columns"], after["rows"]) == (before["columns"], before["rows"])
