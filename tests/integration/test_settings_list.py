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
