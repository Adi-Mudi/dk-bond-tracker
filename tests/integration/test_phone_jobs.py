"""A red phone test stops a merge, and the long phone tests wait for the short ones (issue 705, points 6 and 7)."""

import copy
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "config/scripts/phone_jobs.py"
SPEC = importlib.util.spec_from_file_location("phone_jobs", SCRIPT)
phone_jobs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(phone_jobs)
GREEN, FIRST, CHANGED = "journeys-green", "first", "changed"
WHEN = "needs.changed.outputs.phones == 'yes'"
MATRIX = [28, 36]  # the oldest and the newest supported Android


def gaps(flow):
    """Why this workflow could let a red phone test through, or start the long tests after a red short one."""
    jobs, out = flow["jobs"], []
    if missing := [
        one for one in (CHANGED, FIRST, "journeys", GREEN) if one not in jobs
    ]:
        return [f"no job {one}" for one in missing]
    asked = flow.get("on", flow.get(True))  # YAML 1.1 reads the word "on" as true
    if "pull_request" not in asked:
        out.append("it does not run for a pull request")
    elif asked["pull_request"]:
        out.append(
            "a filter of the pull request: without a run GitHub waits for ever for journeys-green"
        )
    green, others = (
        jobs[GREEN],
        {name: one for name, one in jobs.items() if name != GREEN},
    )
    if "name" in green or "strategy" in green:
        out.append("journeys-green has another name on GitHub")
    out += [
        f"{GREEN} forgets {one}" for one in others if one not in green.get("needs", [])
    ]
    if green.get("if") != "always()":
        out.append(
            f"{GREEN} is skipped after a red job, and GitHub takes skipped for green"
        )
    asks = [
        one for one in green["steps"] if "phone_jobs.py green" in one.get("run", "")
    ]
    if (
        not asks
        or asks[0].get("env", {}).get("NEEDS") != "${{ toJSON(needs) }}"
        or "if" in asks[0]
    ):
        out.append(f"{GREEN} does not look at the results")
    if (
        jobs[CHANGED].get("outputs", {}).get("phones")
        != "${{ steps.look.outputs.phones }}"
        or "if" in jobs[CHANGED]
    ):
        out.append("nobody says whether the phones run")
    for name, one in others.items():
        if "continue-on-error" in json.dumps(one):
            out.append(f"{name} is green although it failed")
        if name == CHANGED:
            continue
        before = one.get("needs", [])
        if CHANGED not in before or one.get("if") != WHEN:
            out.append(f"{name} does not run exactly when the phones are needed")
        if "emulator.sh" in json.dumps(one):
            if one.get("strategy", {}).get("matrix") != {"api": MATRIX}:
                out.append(f"{name} does not run on Android {MATRIX}")
            if name != FIRST and FIRST not in before:
                out.append(f"{name} does not wait for the short tests")
    first = "\n".join(one.get("run", "") for one in jobs[FIRST]["steps"])
    for what, words in (
        ("start and lock", r"journeys\.sh \S+ finished \S+"),
        ("both apps together", r"two_apps\.sh \S+ \S+"),
    ):
        if not re.search(words, first):
            out.append(f"the short tests do not hold: {what}")
    return out


def test_the_real_workflow_lets_no_red_phone_test_through():
    assert (
        gaps(
            yaml.safe_load(
                (ROOT / ".github/workflows/journey-tests.yml").read_text(
                    encoding="utf-8"
                )
            )
        )
        == []
    )


def small():
    phone = {
        "needs": [CHANGED],
        "if": WHEN,
        "strategy": {"fail-fast": False, "matrix": {"api": MATRIX}},
    }
    short = "bash emulator.sh 28\nbash journeys.sh a.apk finished b.apk\nbash two_apps.sh a.apk b.apk"
    look = {
        "env": {"NEEDS": "${{ toJSON(needs) }}"},
        "run": "python3 phone_jobs.py green",
    }
    return copy.deepcopy(
        {
            True: {"pull_request": None, "workflow_dispatch": None},
            "jobs": {
                CHANGED: {
                    "outputs": {"phones": "${{ steps.look.outputs.phones }}"},
                    "steps": [],
                },
                FIRST: {**phone, "steps": [{"run": short}]},
                "journeys": {
                    **phone,
                    "needs": [CHANGED, FIRST],
                    "steps": [{"run": "bash emulator.sh 28"}],
                },
                "pictures": {
                    "needs": [CHANGED],
                    "if": WHEN,
                    "steps": [{"run": "flutter test"}],
                },
                GREEN: {
                    "needs": [CHANGED, FIRST, "journeys", "pictures"],
                    "if": "always()",
                    "steps": [look],
                },
            },
        }
    )


def test_a_good_workflow_has_no_gap():
    assert gaps(small()) == []


@pytest.mark.parametrize(
    ("fault", "said"),
    [
        (
            lambda flow: flow["jobs"][GREEN]["needs"].remove("journeys"),
            "journeys-green forgets journeys",
        ),
        (
            lambda flow: flow["jobs"][GREEN]["needs"].remove(CHANGED),
            "journeys-green forgets changed",
        ),
        (
            lambda flow: flow["jobs"].update(tablet={**flow["jobs"]["journeys"]}),
            "journeys-green forgets tablet",
        ),
        (lambda flow: flow["jobs"].pop(GREEN), "no job journeys-green"),
        (lambda flow: flow["jobs"][GREEN].pop("if"), "takes skipped for green"),
        (lambda flow: flow["jobs"][GREEN].update(name="All journeys"), "another name"),
        (
            lambda flow: flow["jobs"][GREEN]["steps"].clear(),
            "does not look at the results",
        ),
        (
            lambda flow: flow[True].update(pull_request={"paths": ["apps/**"]}),
            "waits for ever",
        ),
        (
            lambda flow: flow["jobs"]["journeys"].update({"continue-on-error": True}),
            "green although it failed",
        ),
        (
            lambda flow: flow["jobs"]["pictures"].update({"if": "false"}),
            "exactly when the phones are needed",
        ),
        (
            lambda flow: flow["jobs"]["journeys"]["needs"].remove(FIRST),
            "does not wait for the short tests",
        ),
        (
            lambda flow: flow["jobs"]["journeys"]["strategy"]["matrix"]["api"].remove(
                28
            ),
            "does not run on Android",
        ),
        (
            lambda flow: flow["jobs"][FIRST]["steps"][0].update(
                run="emulator.sh 28; two_apps.sh a b"
            ),
            "start and lock",
        ),
        (
            lambda flow: flow["jobs"][FIRST]["steps"][0].update(
                run="emulator.sh 28; journeys.sh a finished b"
            ),
            "both apps together",
        ),
    ],
)
def test_a_workflow_with_a_gap_is_named(fault, said):
    flow = small()
    fault(flow)
    assert any(said in one for one in gaps(flow)), gaps(flow)


def ended(phones="yes", **results):
    needs = {name: {"result": one, "outputs": {}} for name, one in results.items()}
    return {CHANGED: {"result": "success", "outputs": {"phones": phones}}, **needs}


@pytest.mark.parametrize(
    ("needs", "green"),
    [
        (ended(first="success", journeys="success", pictures="success"), True),
        (ended(first="success", journeys="failure", pictures="success"), False),
        (ended(first="success", journeys="cancelled", pictures="success"), False),
        (ended(first="success", journeys="skipped", pictures="success"), False),
        (ended(first="failure", journeys="skipped", pictures="success"), False),
        (ended(first="success", journeys="", pictures="success"), False),
        (ended("no", first="skipped", journeys="skipped", pictures="skipped"), True),
        (ended("no", first="skipped", journeys="failure", pictures="skipped"), False),
        (ended(""), False),
        (ended("", first="skipped", journeys="skipped"), False),
        (ended(), False),
        ({"journeys": {"result": "success", "outputs": {}}}, False),
        (
            {
                **ended(first="skipped"),
                CHANGED: {"result": "failure", "outputs": {"phones": "no"}},
            },
            False,
        ),
    ],
)
def test_green_only_when_all_that_had_to_run_is_green(needs, green):
    done = subprocess.run(
        [sys.executable, "-B", SCRIPT, "green"],
        env={"NEEDS": json.dumps(needs)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode == 0) is green, done.stdout + done.stderr
    assert ("RED" in done.stdout) is not green


@pytest.mark.parametrize(
    ("names", "run"),
    [
        (
            [
                "docs/records.json",
                "design/db/erd/a.json",
                "contracts/openapi.yaml",
                "README.md",
            ],
            False,
        ),
        (["docs/records.json", "apps/backend/src/main.py"], True),
        (["apps/frontend/assets/images/README.md"], True),
        (["db/on-device/changes/1.sql"], True),
        (["config/scripts/two_apps.sh"], True),
        ([".github/workflows/journey-tests.yml"], True),
        (["docs/stack/stack-register.json"], True),
        (["something/new.txt"], True),
        ([], True),
    ],
)
def test_only_documents_need_no_phone(names, run):
    assert phone_jobs.phones(names) is run


def test_every_document_that_a_build_reads_starts_the_phones():
    read = set()
    for script in (
        "build_android.sh",
        "check_built_app.py",
        "pack_engine.py",
        "compile_engine.py",
        "journeys.sh",
        "update_test.sh",
    ):
        text = (ROOT / "config/scripts" / script).read_text(encoding="utf-8")
        read |= set(
            re.findall(
                r'ROOT(?: / "|/)((?:docs|design|contracts|legacy)/[^"\s]+)', text
            )
        )
    assert read, "the builds read the register of the stack"
    assert read <= set(phone_jobs.READ_BY_THE_BUILD)


def test_the_files_of_the_pull_request_are_read_from_its_merge(tmp_path):
    def git(*args):
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=a",
                "-c",
                "user.email=a@example.com",
                "-c",
                "core.hooksPath=",
                *args,
            ],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    def commit(name, text="a\nb\nc\n"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", name)

    git("init", "-qb", "base")
    commit("apps/a.py")
    git("checkout", "-qb", "work")
    (tmp_path / "apps/a.py").unlink()
    commit("docs/a.py")
    git("checkout", "-q", "base")
    commit("config/of_somebody_else.py", "other\n")
    git("merge", "-q", "--no-ff", "-m", "merge", "work")
    assert sorted(phone_jobs.changed(tmp_path)) == ["apps/a.py", "docs/a.py"]
