"""Every part of the architecture has one ID in the list, the model and the pictures (config/scripts/check_nodes.py)."""

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_nodes", ROOT / "config/scripts/check_nodes.py")
check_nodes = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_nodes)
FILES = ("nodes.json", "workspace.dsl", "containers.svg", "context.svg")


@pytest.fixture
def folder(tmp_path):
    for name in FILES:
        shutil.copy(ROOT / "design/architecture" / name, tmp_path / name)
    return tmp_path


def change(file, old, new):
    text = file.read_text(encoding="utf-8")
    assert old in text
    file.write_text(text.replace(old, new), encoding="utf-8")


def test_the_architecture_passes():
    assert check_nodes.main() == 0


@pytest.mark.parametrize(
    ("name", "old", "new", "told"),
    [
        ("workspace.dsl", '"CNT-02: ', '"', "Engine: no ID in workspace.dsl"),
        ("workspace.dsl", '"CNT-02: ', '"CNT-09: ', "Engine CNT-09: only in workspace.dsl"),
        ("containers.svg", "CNT-03:", "", "CNT-03: containers.svg does not show it"),
        ("nodes.json", '"id": "CNT-05"', '"id": "CNT-04"', "CNT-04: used 2 times"),
        ("nodes.json", '"parent": "SYS-01"', '"parent": "SYS-02"', "CNT-01: its parent SYS-02 is not in the list"),
    ],
)
def test_a_wrong_or_missing_id_is_named(folder, name, old, new, told):
    change(folder / name, old, new)
    assert told in check_nodes.problems(folder)


def test_front_end_back_end_and_database_have_one_record_each(folder):
    register = json.loads((folder / "nodes.json").read_text(encoding="utf-8"))
    register["nodes"] = [row for row in register["nodes"] if row.get("part") != "database"]
    (folder / "nodes.json").write_text(json.dumps(register), encoding="utf-8")
    assert "database: 0 records, not 1" in check_nodes.problems(folder)
