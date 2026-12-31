"""The release check passes only an app with valid proof of origin, from the tried commit, with the app's own stamp."""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "config/scripts/verify_release.sh"
KEY = (ROOT / "config/settings/security/app-fingerprint.txt").read_text().strip()


def run(tmp_path, proof_ok, signers, digest, args=("app.apk",), commit="c" * 40, tried=True):
    """Runs the script with a stand-in gh, apksigner and comparison (test_same_app.py tests the real one), so no network and no SDK are needed."""
    bin_dir = tmp_path / "bin"
    tools = tmp_path / "sdk/build-tools/36.0.0"
    bin_dir.mkdir(exist_ok=True)
    tools.mkdir(parents=True, exist_ok=True)
    (bin_dir / "gh").write_text(f"#!/bin/sh\necho '{commit}'\nexit {0 if proof_ok else 1}\n")
    (bin_dir / "python3").write_text(f"#!/bin/sh\necho \"$@\" >> {tmp_path}/compared\nexit {0 if tried else 1}\n")
    (tools / "apksigner").write_text(
        f"#!/bin/sh\necho 'Verifies'\necho 'Number of signers: {signers}'\necho 'Signer #1 certificate SHA-256 digest: {digest}'\n")
    for f in (bin_dir / "gh", bin_dir / "python3", tools / "apksigner"):
        f.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "ANDROID_HOME": str(tmp_path / "sdk")}
    return subprocess.run(["bash", str(SCRIPT), *args], cwd=tmp_path, env=env, capture_output=True, text=True)


def test_app_with_proof_and_our_stamp_passes(tmp_path):
    r = run(tmp_path, True, 1, KEY)
    assert r.returncode == 0 and "stamped with the app's key" in r.stdout
    assert f"check_same_app.py --github {'c' * 40}" in (tmp_path / "compared").read_text()


def test_an_app_that_was_not_tried_is_refused(tmp_path):
    r = run(tmp_path, True, 1, KEY, tried=False)
    assert r.returncode == 1 and "not the app that the Developer tried" in r.stdout


@pytest.mark.parametrize("commit", ["", "c" * 40 + " " + "d" * 40])
def test_a_proof_without_one_commit_is_refused(tmp_path, commit):
    r = run(tmp_path, True, 1, KEY, commit=commit)
    assert r.returncode == 1 and "no single commit" in r.stdout


@pytest.mark.parametrize("proof_ok, signers, digest, said", [
    (False, 1, KEY, "no valid proof"),
    (True, 1, "0" * 64, "not stamped with the app's key"),
    (True, 2, KEY, "not exactly one stamp"),
])
def test_wrong_app_is_refused(tmp_path, proof_ok, signers, digest, said):
    r = run(tmp_path, proof_ok, signers, digest)
    assert r.returncode == 1 and said in r.stdout


def test_no_app_given_is_refused(tmp_path):
    r = run(tmp_path, True, 1, KEY, args=())
    assert r.returncode == 1 and "usage" in r.stdout
