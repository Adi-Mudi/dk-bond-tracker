"""A package that its makers did not sign, or that stands in no list, stops the pull request."""

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_origin", ROOT / "config/scripts/check_origin.py")
origin = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(origin)

FILE = {"filename": "flask-3.1.3-py3-none-any.whl", "url": "https://files/flask"}
BODY = b"the package"
SUMS = {hashlib.sha256(BODY).hexdigest()}


def test_every_locked_package_stands_in_one_list():
    assert origin.main([]) == 0
    origins = json.loads(origin.text(origin.ORIGINS))
    packages = origin.python_packages().keys() | origin.android_packages().keys()
    gone = {k: v for k, v in origins["signed"].items() if k != "flask"}
    assert "flask is in no list" in origin.list_gaps(origins | {"signed": gone}, packages)[0]
    more = origins["unsigned"] | {"radio": "its makers publish nothing"}
    assert "in no lock file" in origin.list_gaps(origins | {"unsigned": more}, packages)[0]
    assert "both lists" in origin.list_gaps(origins | {"unsigned": origins["unsigned"] | {"flask": "no signature known"}}, packages)[0]
    empty = {name: "" for name in origins["unsigned"]}
    assert "no reason" in origin.list_gaps(origins | {"unsigned": empty}, packages)[0]


def python(monkeypatch, tmp_path, maker="pallets/flask", lines="{}", now="pallets/flask", code=0, sums=SUMS):
    monkeypatch.setattr(origin, "of_python", lambda name, version: (FILE, lines, now))
    monkeypatch.setattr(origin, "get", lambda address: BODY)
    done = type("Done", (), {"returncode": code, "stderr": "wrong maker"})
    monkeypatch.setattr(origin.subprocess, "run", lambda *a, **k: done)
    return origin.verify_python("flask", "3.1.3", sums, maker, tmp_path)


def test_a_python_package_is_signed_by_its_makers(monkeypatch, tmp_path):
    assert python(monkeypatch, tmp_path) == []
    assert "not signed by pallets/flask" in python(monkeypatch, tmp_path, code=1)[0]
    assert "is gone" in python(monkeypatch, tmp_path, lines=None)[0]
    assert "not the file of our lock" in python(monkeypatch, tmp_path, sums={"0" * 64})[0]
    assert "signs it now" in python(monkeypatch, tmp_path, maker=None)[0]
    assert python(monkeypatch, tmp_path, maker=None, now=None) == []


def android(monkeypatch, tmp_path, maker="A" * 40, signature=b"sig", said="A" * 40, code=0, checksum=next(iter(SUMS))):
    monkeypatch.setattr(origin, "of_android", lambda *a: (BODY, checksum, signature))
    done = type("Done", (), {"returncode": code, "stdout": f"[GNUPG:] VALIDSIG {said} 2026 1 0 4 0 1 10 00 {said}"})
    monkeypatch.setattr(origin.subprocess, "run", lambda *a, **k: done)
    return origin.verify_android("a.b:c", "1.0", {}, maker, tmp_path)


def test_an_android_package_is_signed_with_the_key_of_its_makers(monkeypatch, tmp_path):
    assert android(monkeypatch, tmp_path) == []
    assert "not signed with the key" in android(monkeypatch, tmp_path, said="B" * 40)[0]
    assert "not signed with the key" in android(monkeypatch, tmp_path, code=1)[0]
    assert "is gone" in android(monkeypatch, tmp_path, signature=None)[0]
    assert "is not the one of" in android(monkeypatch, tmp_path, checksum="0" * 64)[0]
    assert "signed now" in android(monkeypatch, tmp_path, maker=None)[0]


def test_the_form_of_pypi_becomes_the_form_that_gh_reads():
    proof = {"certificate": "QQ==", "transparency_entries": [{"logIndex": "1"}]}
    one = {"verification_material": proof, "envelope": {"statement": "Qg==", "signature": "Qw=="}}
    [(maker, lines)] = origin.bundles({"attestation_bundles": [{"publisher": {"kind": "GitHub"}, "attestations": [one]}]})
    told = json.loads(lines)
    assert maker == {"kind": "GitHub"}
    assert told["verificationMaterial"]["certificate"] == {"rawBytes": "QQ=="}
    assert told["dsseEnvelope"]["signatures"] == [{"sig": "Qw=="}]


def test_only_public_keys_are_kept():
    kept = (ROOT / origin.KEYS).read_text(encoding="utf-8")
    assert set(re.findall(r"BEGIN PGP (.*?)-----", kept)) == {"PUBLIC KEY BLOCK"}


@pytest.mark.parametrize("name", ["security.yml", "weekly.yml"])
def test_the_signatures_are_verified_on_every_pull_request_and_every_day(name):
    jobs = yaml.safe_load((ROOT / ".github/workflows" / name).read_text(encoding="utf-8"))["jobs"]
    assert any("check_origin.py --verify" in str(step.get("run")) for job in jobs.values() for step in job["steps"])


def test_the_npm_tools_come_from_their_lock_file():
    folder = ROOT / "config/settings/api-tools"
    wanted = json.loads((folder / "package.json").read_text(encoding="utf-8"))["dependencies"]
    locked = json.loads((folder / "package-lock.json").read_text(encoding="utf-8"))["packages"]
    assert all(locked[f"node_modules/{name}"]["version"] == version for name, version in wanted.items())
    assert all(one["integrity"] for path, one in locked.items() if path)
    text = (ROOT / ".github/workflows/contract-lint.yml").read_text(encoding="utf-8")
    assert "npm audit signatures" in text
    for file in (*(ROOT / ".github/workflows").glob("*.yml"), ROOT / "Makefile", *(ROOT / "config/scripts").glob("*.sh")):
        assert "npx --yes" not in file.read_text(encoding="utf-8"), file


def test_the_signed_tools_are_verified_before_they_run():
    text = (ROOT / "config/scripts/security.sh").read_text(encoding="utf-8")
    assert text.index("signed rhysd/actionlint") < text.index('"$TOOL" -shellcheck')
    assert text.index("signed zizmorcore/zizmor") < text.index('"$TOOL" .github')
    assert "api-tools/package-lock.json" in text
