"""The settings check finds every difference between the written and the live settings."""

import datetime
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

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


@pytest.mark.parametrize(("end", "today", "in_the_job", "says"), [
    ("2027-03-22", "2027-03-07", True, []),
    ("2027-03-22", "2027-03-08", True, ["in 14 days"]),
    ("2027-03-22", "2027-03-23", True, ["in -1 days"]),
    ("2027-03-21", "2027-01-01", True, ["ends 2027-03-21 on GitHub, written 2027-03-22"]),
    (None, "2027-01-01", True, ["names no end date"]),
    (None, "2027-01-01", False, []),
])
def test_the_key_of_the_weekly_check_never_ends_unseen(end, today, in_the_job, says):
    found = check.key_gaps(end, "2027-03-22", datetime.date.fromisoformat(today), in_the_job)
    assert len(found) == len(says)
    assert all(word in one for word, one in zip(says, found, strict=True))


@pytest.mark.parametrize(("head", "end"), [
    ("HTTP/2.0 200 OK\r\nGithub-Authentication-Token-Expiration: 2027-03-22 10:00:00 UTC\r\n", "2027-03-22"),
    ("HTTP/2.0 200 OK\r\nServer: github.com\r\n", None),
])
def test_the_end_of_the_key_is_read_only_from_the_head_of_the_answer(monkeypatch, head, end):
    body = "github-authentication-token-expiration: 2099-01-01"
    answer = SimpleNamespace(returncode=0, stdout=f"{head}\r\n{body}", stderr="")
    monkeypatch.setattr(check.subprocess, "run", lambda *_, **__: answer)
    assert check.end_of_key("owner/name") == end


def test_the_written_key_has_its_end_date():
    keys = check.json.loads(check.KEYS.read_text(encoding="utf-8"))
    assert [k["expires"] for k in keys["secrets"] if k["name"] == check.KEY]
