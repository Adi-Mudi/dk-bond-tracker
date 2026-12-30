"""Every table has one writer, and only data access files run statements (config/scripts/check_table_owners.py)."""

import importlib.util
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_table_owners", ROOT / "config/scripts/check_table_owners.py")
owners = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(owners)

SERVICE = "features/watchlist/service.py"
STORE = "features/watchlist/repository.py"


def test_the_engine_keeps_to_the_list():
    assert owners.problems() == []


@pytest.fixture
def copy(tmp_path):
    for one in ("design/db/schema.sql", "design/backend/layers/layers.json", "apps/backend/.importlinter.all.ini"):
        (tmp_path / one).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / one, tmp_path / one)
    shutil.copytree(ROOT / "apps/backend/src", tmp_path / "apps/backend/src", ignore=shutil.ignore_patterns("__pycache__"))
    return tmp_path


@pytest.mark.parametrize(
    ("file", "line", "word"),
    [
        (STORE, "X = 'UPDATE bond_instrument SET series = 1'", "writes bond_instrument, which belongs to"),
        (STORE, "X = 'insert or replace into alert (id) values (1)'", "writes alert, which belongs to"),
        (STORE, 'X = "DELETE FROM \\"holding\\""', "writes holding, which belongs to"),
        (STORE, "X = 'REPLACE INTO goal VALUES (1)'", "writes goal, which belongs to"),
        (STORE, "X = 'INSERT INTO ' + 'alert (id) VALUES (1)'", "a table that its text does not name"),
        (STORE, "def f(name):\n    return f'DELETE FROM {name}'", "a table that its text does not name"),
        (SERVICE, "def f(conn):\n    conn.execute('SELECT 1')", "runs a statement outside"),
        (SERVICE, "def f(conn):\n    return conn.executemany('SELECT 1', [])", "runs a statement outside"),
    ],
)
def test_a_planted_mistake_is_found(copy, file, line, word):
    place = copy / "apps/backend/src" / file
    place.write_text(place.read_text(encoding="utf-8") + "\n" + line + "\n", encoding="utf-8")
    found = owners.problems(copy)
    assert len(found) == 1 and word in found[0], found


@pytest.mark.parametrize(
    ("old", "new", "word"),
    [
        ('"goal": ["features/maintenance/repository.py"]', '"goals": []', "goal: the design names no writer"),
        ('"job_run": []', '"job_run": ["features/sync/repository.py"]', "does not write it"),
        ('"goal": [', '"goal": ["features/sync/repository.py", ', "in more than one folder"),
    ],
)
def test_a_wrong_list_is_found(copy, old, new, word):
    place = copy / "design/backend/layers/layers.json"
    text = place.read_text(encoding="utf-8")
    assert text.count(old) == 1
    place.write_text(text.replace(old, new), encoding="utf-8")
    assert any(word in one for one in owners.problems(copy))
