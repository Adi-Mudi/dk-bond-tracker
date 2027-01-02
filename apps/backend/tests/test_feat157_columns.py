"""The three columns of the pause in version 8: every older file gets them empty, and the database refuses half a pause."""

import sqlite3
from contextlib import closing

import pytest
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, add, content, older, version

PAUSE = ("lock_pause_ends_at", "lock_pause_boot_at", "lock_pause_boot_number")


@pytest.fixture(params=range(1, 9), ids=[f"from {n}" for n in range(1, 9)])
def file(request, tmp_path):
    """The settings of an owner in a file of each older version (8: a new phone)."""
    changelog = older(tmp_path, f"v{request.param + 1:03d}") if request.param < 8 else CHANGELOG
    database = Database(tmp_path / "bonds.db", changelog)
    database.prepare()
    with closing(database.connect()) as conn:
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26, is_amounts_hidden=1)
    return tmp_path / "bonds.db"


@pytest.mark.parametrize("on", [1, 0])
def test_FEAT157_TC15_every_older_version_gets_a_lock_without_a_pause(file, on):
    with closing(sqlite3.connect(file)) as conn, conn:
        conn.execute("UPDATE app_settings SET is_biometric_lock_on = ?", (on,))
    (was,) = content(file)["app_settings"]
    Database(file, CHANGELOG).prepare()
    (now,) = content(file)["app_settings"]
    assert (version(file), now["is_biometric_lock_on"], *(now[name] for name in PAUSE)) == (8, on, None, None, None)
    assert {name: now[name] for name in was} == was


@pytest.mark.parametrize(
    ("on", "ends", "boot", "starts"),
    [
        *((1, 5, None, 5), (1, None, 5, 5), (1, 5, 5, None), (1, None, None, 5), (0, 5, 5, 5)),
        *((1, 0, 5, 5), (1, 5, 0, 5), (1, 5, 5, -1), (1, "soon", 5, 5), (1, 5, 5, "often")),
    ],
)
def test_FEAT157_TC16_the_database_refuses_half_a_pause(file, on, ends, boot, starts):
    Database(file, CHANGELOG).prepare()
    change = f"UPDATE app_settings SET is_biometric_lock_on = ?, {', '.join(f'{name} = ?' for name in PAUSE)}"  # noqa: S608 - names of this file
    with closing(sqlite3.connect(file)) as conn:
        conn.execute(change, (1, 5, 5, 0))
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(change, (on, ends, boot, starts))
