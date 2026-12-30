"""The list of the source copies fits our lock files, and a wrong file never gets into the store (kit point 11.8)."""

import copy
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("copy_sources", ROOT / "config/scripts/copy_sources.py")
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)
BOOK = json.loads((ROOT / tool.LIST).read_text(encoding="utf-8"))


def told(change=None, wanted=None, versions=None):
    book = copy.deepcopy(BOOK)
    if change:
        change(book)
    return tool.gaps(
        book, tool.packages() if wanted is None else wanted, tool.fixed() if versions is None else versions
    )


def test_every_library_of_the_app_has_its_source_in_the_list():
    assert told() == []
    names = {name for _, name in tool.packages()}
    assert {"http", "flutter_riverpod", "flask", "pydantic-core", "androidx.biometric:biometric"} <= names
    assert set(BOOK["projects"]) == set(tool.PROJECTS)


def test_a_package_after_one_of_flutter_is_not_skipped():
    lock = (
        'packages:\n  flutter:\n    dependency: "direct main"\n    source: sdk\n    version: "0.0.0"\n'
        '  flutter_lints:\n    dependency: "direct dev"\n    source: hosted\n    version: "6.0.0"\n'
    )
    files = {tool.APP: lock}
    assert tool.packages(lambda path: files.get(path, "")) == {("pub", "flutter_lints"): "6.0.0"}


@pytest.mark.parametrize(
    ("change", "words"),
    [
        (lambda b: b["files"].pop(0), "is not in docs/stack/source-list.json"),
        (lambda b: b["files"][0].update(version="0.0.1"), "is not in docs/stack/source-list.json"),
        (lambda b: b["files"][0].update(sha256=""), "no SHA-256"),
        (lambda b: b["files"][0].update(url="http://a.example/x"), "no https address"),
        (lambda b: b["files"].append(b["files"][0]), "stands twice"),
        (lambda b: b["projects"].pop("flutter"), "project flutter is not in"),
        (lambda b: b.update(copies="approved") or b["projects"]["skia"].update(sha256=None), "no SHA-256 of the copy"),
        (lambda b: b["inside"].update({key: "" for key in b["inside"]}), "no reason"),
    ],
)
def test_a_hole_in_the_list_is_named(change, words):
    assert any(words in line for line in told(change))


def test_a_new_version_and_a_removed_package_are_seen():
    wanted = tool.packages()
    assert any("http 9.9.9 (pub) is not in" in line for line in told(wanted=wanted | {("pub", "http"): "9.9.9"}))
    del wanted["pub", "http"]
    assert any("http (pub) is in" in line for line in told(wanted=wanted))
    assert any(
        "for flutter, our files say 9.0.0" in line for line in told(versions=tool.fixed() | {"flutter": "9.0.0"})
    )


def test_nothing_is_copied_without_the_yes(monkeypatch, capsys):
    def never(*args):
        raise AssertionError("asked GitHub")

    monkeypatch.setattr(tool, "gh", never)
    book = json.dumps(BOOK | {"copies": "waiting"})
    monkeypatch.setattr(tool.origin, "text", lambda name: book)
    assert tool.main(["--store"]) == 1
    assert "nothing is copied: waiting" in capsys.readouterr().out


@pytest.fixture
def small(monkeypatch):
    """One package whose maker gives us the bytes b'good'."""

    def fetch(url, place):
        place.write_bytes(b"good")
        return hashlib.sha256(b"good").hexdigest()

    monkeypatch.setattr(tool, "fetch", fetch)
    row = {
        "registry": "pub",
        "name": "a",
        "version": "1.0.0",
        "url": "https://x/a.tar.gz",
        "sha256": hashlib.sha256(b"good").hexdigest(),
    }
    return {"files": [row], "projects": {}}


def test_only_the_right_file_gets_into_the_store(small):
    put = []
    assert tool.copy(small, {}, lambda place: put.append(place.name)) == []
    assert put == ["pub--a-1.0.0--a.tar.gz"]
    small["files"][0]["sha256"] = "0" * 64
    assert "gives another file" in tool.copy(small, {}, lambda place: put.append(place.name))[0]
    assert len(put) == 1


def test_a_changed_copy_in_the_store_is_seen(small):
    name = tool.file_name(small["files"][0])
    assert tool.copy(small, {name: small["files"][0]["sha256"]}, None) == []
    assert "is another file" in tool.copy(small, {name: "1" * 64}, None)[0]


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()  # noqa: S603, S607 - fixed words


def test_a_project_must_be_the_commit_of_the_list(small, monkeypatch, tmp_path):
    archive = tmp_path / "a.tar.gz"
    git("archive", "--format=tar.gz", "-o", str(archive), "HEAD", "README.md")
    assert tool.commit_of(archive) == git("rev-parse", "HEAD")
    monkeypatch.setattr(tool, "commit_of", lambda place: "b" * 40)
    book = {"files": [], "projects": {"x": {"repo": "a/x", "ref": "v1", "commit": "a" * 40, "sha256": None}}}
    assert "gives another file" in tool.copy(book, {}, None)[0]
