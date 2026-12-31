"""The list of settings holds no dead name: a listed setting that no code reads is found."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("gen_settings", ROOT / "tools/be-design/gen_settings.py")
settings = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(settings)


def run(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["gen_settings.py", "--check"])
    return settings.main(), capsys.readouterr().out


def test_every_listed_setting_is_read(monkeypatch, capsys):
    assert run(monkeypatch, capsys)[0] == 0


def test_a_setting_that_no_code_reads_is_found(monkeypatch, capsys, tmp_path):
    book = json.loads(settings.LIST.read_text(encoding="utf-8"))
    row = next(r for r in book["settings"] if "engine" in r["read_by"])
    book["settings"].append(row | {"name": "DKBT_DEAD_SETTING"})
    planted = tmp_path / "settings.json"
    planted.write_text(json.dumps(book), encoding="utf-8")
    monkeypatch.setattr(settings, "LIST", planted)
    code, told = run(monkeypatch, capsys)
    assert code == 1
    assert "DKBT_DEAD_SETTING is listed and never read" in told


def test_a_name_in_a_message_is_no_reading(monkeypatch, capsys, tmp_path):
    config = settings.SRC / "shared/config/__init__.py"
    whole = config.read_text(encoding="utf-8")
    planted = tmp_path / "config.py"
    planted.write_text(whole.replace('env.get("DKBT_SECRETS_PORT", "0")', '"0"'), encoding="utf-8")
    files = [planted if one == config else one for one in sorted(settings.SRC.rglob("*.py"))]
    monkeypatch.setattr(settings, "SRC", type("Src", (), {"rglob": lambda self, _: files})())
    code, told = run(monkeypatch, capsys)
    assert code == 1
    assert "DKBT_SECRETS_PORT is listed and never read" in told


def test_a_switch_that_waits_says_for_what(monkeypatch, capsys, tmp_path):
    text = settings.LIST.read_text(encoding="utf-8")
    planted = tmp_path / "settings.json"
    planted.write_text(text.replace('"waits_for": "FEAT-163, the backup to Google Drive: its code reads the switch"', '"waits_for": ""'))
    monkeypatch.setattr(settings, "LIST", planted)
    assert "DRIVE_BACKUP is listed and never read" in run(monkeypatch, capsys)[1]
