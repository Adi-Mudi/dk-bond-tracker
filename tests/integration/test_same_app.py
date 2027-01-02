"""The real app is made only from the commit that the Developer tried as TEST app: a small false project with planted changes."""

import base64
import importlib.util
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "config/scripts"))
import check_product_audit as audit
import check_same_app as same

SPEC = importlib.util.spec_from_file_location("built_app", Path(__file__).with_name("test_built_app.py"))
built_app = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(built_app)

KEY = (ROOT / "config/settings/security/app-fingerprint.txt").read_text(encoding="utf-8").strip()
WHO = ["user.name=t", "user.email=t@example.org", "commit.gpgsign=false", "core.hooksPath=/dev/null"]
CODE = "apps/frontend/lib/page.dart"
PARTS = [
    "apps/backend/requirements.lock",
    "apps/backend/requirements-dev.lock",
    "apps/backend/requirements-android.lock",
    "apps/frontend/pubspec.lock",
    "apps/frontend/android/app/gradle.lockfile",
    "apps/frontend/android/gradle/verification-metadata.xml",
    "apps/backend/python-android.sha256",
]
OTHERS = [
    "db/on-device/001.sql",
    "config/scripts/build_android.sh",
    ".github/workflows/app-release.yml",
    "tests/test_page.py",
    "contracts/openapi.yaml",
    "AGENTS.md",
]
BUILD = {
    "apps/frontend/pubspec.yaml": "flutter:\n  assets:\n    - assets/images/\n",
    "apps/frontend/android/app/build.gradle.kts": "// the look: design/tokens.json\nandroid { }\n",
    "apps/backend/src/shared/packed.py": 'FILES = ("shared/config/engine-settings.json",)\n',
    "config/scripts/pack_engine.py": "pass\n",
}


class Project:
    def __init__(self, place):
        self.place = place
        self.git("init", "-q", "-b", "feat")
        names = {CODE, "docs/guide.json", "design/page.json", "observability/alarms.json", "CHANGELOG.md", *PARTS, *OTHERS}
        self.tried = self.commit({name: "one\n" for name in names} | BUILD)

    def git(self, *args):
        who = [part for one in WHO for part in ("-c", one)]
        done = subprocess.run(["git", *who, *args], cwd=self.place, check=True, capture_output=True, text=True)
        return done.stdout.strip()

    def commit(self, files):
        for name, text in files.items():
            (self.place / name).parent.mkdir(parents=True, exist_ok=True)
            (self.place / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "docs: a change")
        return self.git("rev-parse", "HEAD")

    def row(self, **other):
        row = {"commit": self.tried, "version": "3.3.0", "sha256": "a" * 64, "at": "2026-12-31 20:08", "words": "okay"}
        return row | other

    def record(self, *rows):
        return self.commit({same.RECORD: json.dumps({"rows": list(rows)})})

    def says(self, real="HEAD"):
        return same.problems(same.Clone(self.place), self.git("rev-parse", real))


@pytest.fixture
def project(tmp_path):
    return Project(tmp_path)


def test_only_records_changed(project):
    project.record(project.row())
    project.commit({one: "two\n" for one in ("docs/guide.json", "design/page.json", "observability/alarms.json", "CHANGELOG.md")})
    assert project.says() == []


@pytest.mark.parametrize("file", [CODE, *PARTS, *OTHERS])
def test_any_other_file_stops_it_and_is_named(project, file):
    project.commit({file: "two\n"})
    project.record(project.row())
    assert any(file in one for one in project.says())


def test_a_new_file_a_gone_one_and_a_new_right_stop_it(project):
    project.record(project.row())
    project.commit({"apps/frontend/lib/new.dart": "x"})
    (project.place / "tests/test_page.py").unlink()
    (project.place / CODE).chmod(0o755)
    project.commit({})
    said = " ".join(project.says())
    assert "apps/frontend/lib/new.dart" in said and "tests/test_page.py" in said and CODE in said


def test_a_name_that_only_looks_like_a_record_stops_it(project):
    project.record(project.row())
    project.commit({"docs.py": "x", "apps/docs/x.json": "x", "sub/CHANGELOG.md": "x"})
    assert len([one for one in project.says() if "docs.py" in one or "apps/docs" in one or "sub/" in one]) == 3


@pytest.mark.parametrize(
    ("file", "text"),
    [
        ("apps/frontend/pubspec.yaml", "  assets:\n    - ../../docs/guide.json\n"),
        ("apps/frontend/pubspec.yaml", "  assets:\n    - ../../d*s/guide.json\n"),
        ("apps/backend/src/shared/packed.py", 'FILES = ("../../../docs/guide.json",)\n'),
        ("apps/frontend/android/app/build.gradle.kts", 'assets.srcDir("../../../../design/")\n'),
        ("config/scripts/pack_engine.py", 'extra = root / "docs" / "guide.json"\n'),
        ("config/scripts/build_android.sh", 'cp "$ROOT/CHANGELOG.md" build/\n'),
    ],
)
def test_a_record_that_goes_into_the_app_stops_it(project, file, text):
    project.tried = project.commit({file: text})
    project.record(project.row())
    assert any(file in one and "goes into the app" in one for one in project.says())


def test_a_link_from_the_app_to_a_record_stops_it(project):
    (project.place / "apps/frontend/assets").mkdir()
    (project.place / "apps/frontend/assets/guide.json").symlink_to("../../../docs/guide.json")
    project.tried = project.commit({})
    project.record(project.row())
    assert any("apps/frontend/assets/guide.json" in one for one in project.says())


def test_a_build_file_that_is_gone_is_no_silence(project):
    (project.place / "config/scripts/pack_engine.py").unlink()
    project.tried = project.commit({})
    project.record(project.row())
    assert any("config/scripts/pack_engine.py" in one for one in project.says())


def test_no_record_no_row_and_no_words(project):
    assert "tried" in project.says()[0]
    project.record()
    assert "tried" in project.says()[0]
    project.record(project.row(words="  "))
    assert "words" in project.says()[0]


@pytest.mark.parametrize(
    "wrong",
    [{"commit": "abc1234"}, {"sha256": "a"}, {"at": "2026-13-31 20:08"}, {"at": "today"}, {"version": "3.3"}, {"words": None}],
)
def test_a_wrong_row_stops_it(project, wrong):
    project.record(project.row(**wrong))
    assert project.says()


def test_a_missing_field_and_a_broken_record_stop_it(project):
    row = project.row()
    del row["sha256"]
    project.record(row)
    assert "sha256" in project.says()[0]
    project.commit({same.RECORD: "{"})
    assert project.says()


def test_the_newest_row_counts(project):
    old = project.row(at="2026-12-30 10:00")
    project.tried = project.commit({CODE: "two\n"})
    project.record(old, project.row())
    assert project.says() == []
    project.record(project.row(), old)
    assert "order" in project.says()[0]


def test_a_commit_of_another_line_stops_it(project):
    project.git("checkout", "-q", "-b", "other")
    other = project.commit({"docs/guide.json": "other\n"})
    project.git("checkout", "-q", "feat")
    project.record(project.row(commit=other))
    assert "history" in project.says()[0]


def test_a_commit_that_nobody_knows_stops_it(project):
    project.record(project.row(commit="b" * 40))
    assert project.says()


class Answers:
    """GitHub, answered from the false project."""

    def __init__(self, project):
        self.project, self.cut, self.silent = project, False, False

    def __call__(self, path):
        if self.silent:
            raise same.Unreadable("GitHub gave no answer")
        kind, _, rest = path.partition("/")
        if kind == "compare":
            old, new = rest.split("...")
            done = subprocess.run(["git", "merge-base", "--is-ancestor", old, new], cwd=self.project.place, check=False)
            return {"status": "diverged" if done.returncode else "ahead"}
        name = rest.split("/")[1].split("?")[0]
        if rest.startswith("blobs"):
            raw = subprocess.run(["git", "cat-file", "blob", name], cwd=self.project.place, check=True, capture_output=True)
            return {"encoding": "base64", "content": base64.encodebytes(raw.stdout).decode()}
        rows = [line.split(None, 3) for line in self.project.git("ls-tree", "-r", name).splitlines()]
        return {"truncated": self.cut, "tree": [{"mode": m, "type": t, "sha": s, "path": p} for m, t, s, p in rows]}


@pytest.fixture
def github(project, monkeypatch):
    answers = Answers(project)
    monkeypatch.setattr(same, "ask", answers)
    return answers


def test_github_says_the_same_as_the_clone(project, github):
    real = project.record(project.row())
    assert same.problems(same.GitHub(), real) == []
    real = project.commit({CODE: "two\n"})
    assert same.problems(same.GitHub(), real) == project.says()


def test_no_answer_and_a_cut_answer_stop_it(project, github):
    real = project.record(project.row())
    github.cut = True
    assert "whole" in same.problems(same.GitHub(), real)[0]
    github.silent = True
    assert "no answer" in same.problems(same.GitHub(), real)[0]


def test_the_gate_of_the_release_asks_it(project, monkeypatch):
    monkeypatch.setattr(audit, "ROOT", project.place)
    monkeypatch.setattr(audit, "compared", lambda: [])
    project.commit({CODE: "two\n"})
    project.record(project.row())
    assert any(CODE in one for one in audit.gate())


def test_our_own_record_is_right_and_no_record_goes_into_the_app():
    book = json.loads((ROOT / same.RECORD).read_text(encoding="utf-8"))
    assert same.record_gaps(book) == []
    clone = same.Clone(ROOT)
    assert same.goes_in(clone, clone.files("HEAD")) == []


def stand_ins(tmp_path, commit, digest=KEY, package="com.dkbondtracker.app"):
    """A stand-in gh and Android tools: no network, no SDK and no key."""
    tools, bin_dir = tmp_path / "sdk/build-tools/36.0.0", tmp_path / "bin"
    texts = {
        bin_dir / "gh": f'#!/bin/sh\ncase "$*" in *attestation*) echo "{commit}";; *) echo asked >> {tmp_path}/asked; exit 1;; esac\n',
        tools / "apksigner": f'#!/bin/sh\necho "$*" >> {tmp_path}/called\necho "Number of signers: 1"\n'
        f'echo "Signer #1 certificate SHA-256 digest: {digest}"\n'
        'while [ $# -gt 1 ]; do [ "$1" = --out ] && cp "$3" "$2"; shift; done; exit 0\n',
        tools / "aapt2": f"#!/bin/sh\necho {package}\n",
    }
    for file, text in texts.items():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
        file.chmod(0o755)
    return {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "ANDROID_HOME": str(tmp_path / "sdk")}


def test_the_last_check_before_publishing_asks_it_too(tmp_path):
    env = stand_ins(tmp_path, "c" * 40)
    done = subprocess.run(
        ["bash", str(ROOT / "config/scripts/verify_release.sh"), "app.apk"],
        cwd=tmp_path, env=env, capture_output=True, text=True, check=False,
    )
    assert done.returncode == 1 and (tmp_path / "asked").exists()
    assert "stamped with the app's key" not in done.stdout


def signing(tmp_path, project, package="com.dkbondtracker.app", built=None, terminal=True, digest=KEY, debug=False):
    """Runs the signing script of the false project the way a person does, in a terminal."""
    for name in ("sign_app.sh", "check_same_app.py", "check_built_app.py", "compare_built_apps.py"):
        (project.place / "config/scripts" / name).write_bytes((ROOT / "config/scripts" / name).read_bytes())
    words = "apps/frontend/lib/l10n/app_en.arb"  # check_built_app.py looks for the text of the lock page
    (project.place / words).parent.mkdir(parents=True, exist_ok=True)
    (project.place / words).write_bytes((ROOT / words).read_bytes())
    (project.place / "config/settings/security").mkdir(parents=True, exist_ok=True)
    (project.place / "config/settings/security/app-fingerprint.txt").write_text(KEY, encoding="utf-8")
    project.tried = project.commit({})
    real = project.record(project.row())
    out = tmp_path.parent / f"{tmp_path.name}-sign"
    out.mkdir()
    with zipfile.ZipFile(out / "engine.zip", "w") as engine:
        engine.writestr("build_info.json", json.dumps({"buildCommit": (built or real)[:9]}))
    with zipfile.ZipFile(out / "in.apk", "w") as app:
        app.write(out / "engine.zip", "assets/app.zip")
        app.writestr("AndroidManifest.xml", built_app.manifest_of(package, debug, built_app.NAME_OF[package]))
        app.writestr("resources.arsc", built_app.MARK_OF[package])
        app.writestr(built_app.LIBRARY, built_app.KNOWS)
    env = stand_ins(out, real, digest, package)
    command = ["bash", str(project.place / "config/scripts/sign_app.sh"), str(out / "in.apk"), str(out / "out.apk"), "no.key", "alias"]
    if terminal:
        command = ["script", "-qec", " ".join(command), "/dev/null"]
    done = subprocess.run(command, cwd=out, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False, timeout=60)
    return done, out


def test_the_signing_script_signs_what_was_tried(tmp_path, project):
    done, out = signing(tmp_path, project)
    assert done.returncode == 0, done.stdout
    assert (out / "out.apk").is_file()


@pytest.mark.parametrize(
    ("other", "says"),
    [
        ({"package": "com.dkbondtracker.app.test"}, "TEST"),
        ({"built": "d" * 40}, "commit"),
        ({"terminal": False}, "only the Developer"),
        ({"debug": True}, "release is never a debug file"),
        ({"digest": "0" * 64}, "not the app's key"),
    ],
)
def test_the_signing_script_refuses(tmp_path, project, other, says):
    done, out = signing(tmp_path, project, **other)
    assert done.returncode != 0 and says in done.stdout
    assert not (out / "out.apk").exists()
    assert (out / "called").exists() == ("digest" in other)
