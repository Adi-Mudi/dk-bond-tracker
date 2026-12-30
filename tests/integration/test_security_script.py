"""The proof who made a check program: true for a signed file, red for another one, and never silent on GitHub."""

import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (ROOT / "config/scripts/security.sh").read_text(encoding="utf-8")
FUNCTIONS = SCRIPT[SCRIPT.index("login() {") : SCRIPT.index("fetch() {")]
GH = """#!/usr/bin/env bash
if [ "$1 $2" = "auth token" ]; then exit "${NO_LOGIN:-1}"; fi
for word in "$@"; do case "$word" in *proof*) [[ "$word" = *.json || "$word" = *.jsonl ]] || { echo "extension not supported"; exit 1; };; esac; done
exit "${GH_SAYS:-0}"
"""


@pytest.fixture
def ask(tmp_path):
    for name, text in {"gh": GH, "curl": "#!/usr/bin/env bash\nexit 0\n"}.items():
        (tmp_path / name).write_text(text)
        (tmp_path / name).chmod(0o755)

    def run(call, **env):
        words = {"PATH": f"{tmp_path}:{os.environ['PATH']}", "RUN": str(tmp_path), "FILE": "x", **env}
        return subprocess.run(["bash", "-euc", f"{FUNCTIONS}\n{call}"], env=words, capture_output=True, text=True, check=False)

    return run


CALLS = ["signed rhysd/actionlint", "proven google/osv-scanner v1/multiple.intoto.jsonl"]


@pytest.mark.parametrize("call", CALLS)
def test_a_file_of_its_makers_passes_and_another_one_does_not(ask, call):
    assert ask(call, GH_TOKEN="x").returncode == 0
    wrong = ask(call, GH_TOKEN="x", GH_SAYS="1")
    assert wrong.returncode == 1
    assert "by its makers" in wrong.stdout


@pytest.mark.parametrize("call", CALLS)
def test_on_github_a_check_without_a_login_is_red(ask, call):
    without = ask(call, GITHUB_ACTIONS="true")
    assert without.returncode == 1
    assert "no GH_TOKEN" in without.stdout
    assert ask(call).returncode == 0  # on a computer without a login it says so and goes on


def test_every_step_that_proves_a_maker_has_the_login():
    proving = re.compile(r"security\.sh(\s+(packages|workflows|sbom)|\s*$)", re.MULTILINE)
    seen = 0
    for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
        for name, job in yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"].items():
            for step in job.get("steps", []):
                if proving.search(str(step.get("run", ""))):
                    seen += 1
                    assert "GH_TOKEN" in step.get("env", {}), f"{path.name} {name}: {step.get('name')}"
    assert seen >= 5
