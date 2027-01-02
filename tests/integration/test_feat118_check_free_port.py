"""config/scripts/check_free_port.py sees each fault that it is there for (FEAT-118 XC-9)."""

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "config/scripts"))

import check_free_port as check

LIB, KOTLIN = "apps/frontend/lib/core/network", "apps/frontend/android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt"
MANIFEST = "apps/frontend/android/app/src/main/AndroidManifest.xml"


@pytest.fixture(scope="module")
def whole(tmp_path_factory):
    """Only the files that the check reads."""
    root = tmp_path_factory.mktemp("project")
    for name in (*check.CODE, check.APP_SETTINGS):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        if (ROOT / name).is_dir():
            shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns("__pycache__", "res", "goldens"))
        else:
            shutil.copy(ROOT / name, root / name)
    return root


def planted(root, name, old, new):
    """What the check says with this one fault; the file is as before afterwards."""
    file = root / name
    text = file.read_text(encoding="utf-8")
    assert text.count(old) >= 1, f"{old} is no more in {name}"
    file.write_text(text.replace(old, new, 1), encoding="utf-8")
    try:
        return check.problems(root)
    finally:
        file.write_text(text, encoding="utf-8")


def test_FEAT118_XC9_TC49_the_project_has_no_fixed_port(whole, capsys):
    assert check.problems(ROOT) == [] == check.problems(whole)
    assert check.main([str(whole)]) == 0
    assert "0 problem(s)" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("name", "old", "new"),
    [
        (check.ENGINE_SETTINGS, '"port": 0', '"port": 5000'),
        (check.ENGINE_SETTINGS, '"port": 0', '"port": 5001'),
        (check.ENGINE_SETTINGS, '"port": 0,', ""),
        (check.APP_SETTINGS, '"host": "127.0.0.1",', '"host": "127.0.0.1", "port": 5000,'),
        (check.APP_SETTINGS, '"host": "127.0.0.1",', '"host": "127.0.0.1", "engine_port": 7001,'),
        (f"{LIB}/engine.dart", "required this.client,", "required this.client, this.port = 5001,"),
        (f"{LIB}/engine.dart", "'DKBT_DATA_DIR': dataDir.path,", "'DKBT_DATA_DIR': dataDir.path, 'DKBT_PORT': '5001',"),
        (f"{LIB}/engine.dart", "final at = door;", "final at = door ?? (port: 5001, nonce: '');"),
        (f"{LIB}/web_client.dart", ":$port$path", ":5001$path"),
        (f"{LIB}/web_client.dart", "class EngineLine", "const enginePort = 6001;\nclass EngineLine"),
        (KOTLIN, '"DKBT_DATA_DIR",', '"DKBT_DATA_DIR", "DKBT_PORT" to "5001",'),
        ("apps/backend/src/app.py", "settings.port, Serving()", "5000, Serving()"),
        ("apps/backend/src/shared/config/__init__.py", 'str(_SERVER["port"])', '"5000"'),
        ("apps/backend/src/shared/web_server.py", "bind_sockets(port,", "bind_sockets(port=5001,"),
        (MANIFEST, "<manifest ", '<manifest android:sharedUserId="com.dkbondtracker" '),
        (MANIFEST, "${applicationId}.share", "com.dkbondtracker.app.share"),
        (MANIFEST, "${applicationId}.share", "${applicationId}.share;com.dkbondtracker.more"),
        (MANIFEST, "<application", '<permission android:name="com.dkbondtracker.app.OWN"/><application'),
    ],
)
def test_FEAT118_XC9_TC49_each_planted_fault_is_seen(whole, name, old, new):
    found = planted(whole, name, old, new)
    assert found and all(one.startswith(name) for one in found), found


def test_FEAT118_XC9_TC49_a_fault_ends_the_check_and_an_empty_folder_is_no_pass(whole, capsys):
    file = whole / check.ENGINE_SETTINGS
    text = file.read_text(encoding="utf-8")
    file.write_text(text.replace('"port": 0', '"port": 5000'), encoding="utf-8")
    assert check.main([str(whole)]) == 1
    file.write_text(text, encoding="utf-8")
    shutil.move(whole / "apps/frontend/lib", whole / "away")
    assert check.problems(whole) == ["apps/frontend/lib: no file was read"]
    shutil.move(whole / "away", whole / "apps/frontend/lib")
    assert "a fixed port" in capsys.readouterr().out


def test_FEAT118_XC9_TC49_make_check_runs_it():
    assert "\t$(PY) config/scripts/check_free_port.py\n" in (ROOT / "Makefile").read_text(encoding="utf-8")
