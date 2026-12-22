"""The settings check finds every difference between the written and the live settings."""

import importlib.util
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "config/scripts/check_settings.py"
SPEC = importlib.util.spec_from_file_location("check_settings", FILE)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

WRITTEN = {"read_on": "2026-12-21", "squash": False, "rulesets": [{"name": "feat", "rules": [{"type": "a"}, {"type": "b"}]}]}


def test_same_settings_pass():
    found = {"squash": False, "rulesets": [{"name": "feat", "rules": [{"type": "b"}, {"type": "a"}]}]}
    assert check.differences(WRITTEN, found) == []


def test_changed_setting_is_found():
    found = {"squash": True, "rulesets": WRITTEN["rulesets"]}
    assert check.differences(WRITTEN, found) == ["squash: written False, on GitHub True"]


def test_removed_rule_and_extra_ruleset_are_found():
    found = {"squash": False, "rulesets": [{"name": "feat", "rules": [{"type": "a"}]}, {"name": "new", "note": "x"}]}
    assert len(check.differences(WRITTEN, found)) == 1
    assert check.differences(WRITTEN, found)[0].startswith("rulesets:")


def test_setting_that_cannot_be_read_fails(monkeypatch, capsys):
    def refuse(path):
        raise LookupError(f"{path}: HTTP 403")

    monkeypatch.setattr(check, "api", refuse)
    monkeypatch.setattr(check.sys, "argv", ["check_settings.py", "--repo", "owner/name"])
    assert check.main() == 1
    assert "cannot be read, so not checked" in capsys.readouterr().out
