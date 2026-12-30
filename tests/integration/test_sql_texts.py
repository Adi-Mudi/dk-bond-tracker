"""No SQL text is put together while the engine runs (config/scripts/check_sql.py, audit CR-AUDIT-12)."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_sql", ROOT / "config/scripts/check_sql.py")
check_sql = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_sql)

HEAD = 'BASE = "SELECT id FROM goal"\nBY = {"a": "SELECT 1", "b": "SELECT 2"}\n'


def found(body, head=HEAD):
    return check_sql.problems("one.py", head + "def f(conn, x):\n    " + body + "\n", ROOT)


def test_the_engine_holds_fixed_texts_only():
    assert check_sql.main(()) == 0


@pytest.mark.parametrize(
    "body",
    [
        'conn.execute("SELECT 1 WHERE id = ?", (x,))',
        "conn.execute(BASE)",
        "conn.execute(BY[x])",
        'asked = "SELECT 1"\n    conn.execute(asked)',
    ],
)
def test_a_fixed_text_passes(body):
    assert found(body) == []


@pytest.mark.parametrize(
    "body",
    [
        'conn.execute(f"SELECT {x}")',
        'conn.execute("SELECT " + x)',
        'conn.execute("SELECT %s" % x)',
        'conn.execute("SELECT {}".format(x))',
        "conn.executemany(x, [])",
        "conn.executescript(x)",
        'asked = "SELECT 1"\n    asked = x\n    conn.execute(asked)',
        'asked = f"SELECT {x}"\n    conn.execute(asked)',
    ],
)
def test_a_text_made_while_it_runs_is_named(body):
    assert len(found(body)) == 1


def test_a_constant_made_of_a_changing_part_is_named():
    assert len(found("conn.execute(BAD)", 'import os\nBAD = "SELECT " + os.name\n')) == 1
