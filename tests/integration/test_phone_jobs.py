"""A red phone test stops a merge, and the long phone tests wait for the short ones (issue 705, points 6 and 7;
FEAT-236, FEAT-118)."""

import copy
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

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


def command(job, words):
    """Does a step of this job run this command, always, and does its failure end the step?"""
    for step in job["steps"]:
        lines = [
            one.partition(" #")[0]
            for one in step.get("run", "").splitlines()
            if not one.lstrip().startswith("#")
        ]
        if "if" not in step and any(
            re.search(words, one) and "|| " not in one for one in lines
        ):
            return True
    return False


def gaps(flow):
    """Why this workflow could let a red phone test through, or start the other tests after a red short one."""
    jobs, out = flow["jobs"], []
    if missing := [
        one
        for one in (CHANGED, FIRST, "journeys", "pictures", GREEN)
        if one not in jobs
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
        not command(green, r"^(run: )?python3 (-B )?\S*phone_jobs\.py green$")
        or asks[0].get("env", {}).get("NEEDS") != "${{ toJSON(needs) }}"
    ):
        out.append(f"{GREEN} does not look at the results")
    if (
        jobs[CHANGED].get("outputs", {}).get("phones")
        != "${{ steps.look.outputs.phones }}"
        or "if" in jobs[CHANGED]
    ):
        out.append("nobody says whether the phones run")
    for name, one in jobs.items():
        if "continue-on-error" in json.dumps(one):
            out.append(f"{name} is green although it failed")
        if name in (CHANGED, GREEN):
            continue
        before = one.get("needs", [])
        if CHANGED not in before or one.get("if") != WHEN:
            out.append(f"{name} does not run exactly when the phones are needed")
        if name != FIRST and FIRST not in before:
            out.append(f"{name} does not wait for the short tests")
        if "emulator.sh" in json.dumps(one):
            if one.get("strategy", {}).get("matrix") != {"api": MATRIX}:
                out.append(f"{name} does not run on Android {MATRIX}")
    for job, what, words in (
        (FIRST, "start and lock of the finished apps", r"build_android\.sh finished$"),
        (FIRST, "both apps together", r"two_apps\.sh \S+ \S+$"),
        ("journeys", "the journeys", r"build_android\.sh journeys$"),
        ("journeys", "the update of an older app", r"update_test\.sh \S+ \S+$"),
        ("pictures", "the pictures", r"flutter test .*--tags pictures$"),
    ):
        if not command(jobs[job], words):
            out.append(f"{job} does not run: {what}")
    return out


def small():
    phone = {
        "needs": [CHANGED],
        "if": WHEN,
        "strategy": {"fail-fast": False, "matrix": {"api": MATRIX}},
    }
    short = [
        {"run": one}
        for one in (
            "bash emulator.sh 28",
            "bash build_android.sh finished",
            "bash two_apps.sh a.apk b.apk",
        )
    ]
    long = [
        {"run": one}
        for one in (
            "bash emulator.sh 28",
            "bash build_android.sh journeys",
            "bash update_test.sh old new.apk",
        )
    ]
    look = {
        "env": {"NEEDS": "${{ toJSON(needs) }}"},
        "run": "python3 -B phone_jobs.py green",
    }
    return copy.deepcopy(
        {
            True: {"pull_request": None, "workflow_dispatch": None},
            "jobs": {
                CHANGED: {
                    "outputs": {"phones": "${{ steps.look.outputs.phones }}"},
                    "steps": [],
                },
                FIRST: {**phone, "steps": short},
                "journeys": {
                    **phone,
                    "needs": [CHANGED, FIRST],
                    "steps": long,
                },
                "pictures": {
                    "needs": [CHANGED, FIRST],
                    "if": WHEN,
                    "steps": [{"run": "flutter test --no-pub --tags pictures"}],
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
            lambda flow: flow["jobs"]["pictures"]["needs"].remove(FIRST),
            "pictures does not wait for the short tests",
        ),
        (
            lambda flow: flow["jobs"]["journeys"]["strategy"]["matrix"]["api"].remove(
                28
            ),
            "does not run on Android",
        ),
        (
            lambda flow: flow["jobs"][FIRST]["steps"].pop(1),
            "first does not run: start and lock",
        ),
        (
            lambda flow: flow["jobs"][FIRST]["steps"].pop(2),
            "first does not run: both apps together",
        ),
        (
            lambda flow: flow["jobs"]["journeys"]["steps"].pop(1),
            "journeys does not run: the journeys",
        ),
        (
            lambda flow: flow["jobs"]["journeys"]["steps"].pop(2),
            "journeys does not run: the update",
        ),
        (
            lambda flow: flow["jobs"]["pictures"]["steps"].clear(),
            "pictures does not run: the pictures",
        ),
        (
            lambda flow: flow["jobs"][FIRST]["steps"][1].update({"if": "false"}),
            "start and lock",
        ),
        (
            lambda flow: flow["jobs"][FIRST]["steps"][1].update(
                run="# bash build_android.sh finished"
            ),
            "start and lock",
        ),
        (
            lambda flow: flow["jobs"][FIRST]["steps"][1].update(
                run="bash build_android.sh finished || true"
            ),
            "start and lock",
        ),
        (
            lambda flow: flow["jobs"][GREEN]["steps"][0].update(
                run="python3 -B phone_jobs.py green || true"
            ),
            "look at the results",
        ),
        (
            lambda flow: flow["jobs"][GREEN].update({"continue-on-error": True}),
            "green although it failed",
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
        (ended(first="failure", journeys="skipped", pictures="skipped"), False),
        (ended(first="cancelled", journeys="skipped", pictures="skipped"), False),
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
        (["config/scripts/check_built_app.py"], True),
        (["docs/records.json", "config/scripts/check_built_app.py"], True),
        ([".github/workflows/journey-tests.yml"], True),
        (["docs/stack/stack-register.json"], True),
        (["something/new.txt"], True),
        ([], True),
    ],
)
def test_only_documents_need_no_phone(names, run):
    assert phone_jobs.phones(names) is run


def test_a_run_that_a_person_started_always_needs_the_phones():
    for event, said in (("workflow_dispatch", "phones=yes"), ("", "phones=yes")):
        done = subprocess.run(
            [sys.executable, "-B", SCRIPT, "needed"],
            env={"GITHUB_EVENT_NAME": event},
            capture_output=True,
            text=True,
            check=True,
        )
        assert done.stdout.strip() == said


def test_every_document_that_a_build_reads_starts_the_phones():
    read = set()
    for script in (
        "build_android.sh",
        "check_built_app.py",
        "compare_built_apps.py",
        "two_apps.sh",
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


@pytest.fixture
def github(tmp_path):
    """A project on GitHub with the branches feat and base, and the merge of a pull request as the workflow gets it."""
    there, here = tmp_path / "there", tmp_path / "here"
    who = ("-c", "user.name=a", "-c", "user.email=a@example.com", "-c", "core.hooksPath=")

    def git(*args, at=there):
        subprocess.run(["git", *who, *args], cwd=at, check=True, capture_output=True)

    def commit(name, text="a\nb\nc\n"):
        (there / name).parent.mkdir(parents=True, exist_ok=True)
        (there / name).write_text(text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", name)

    def merged(base):
        """The merge of the branch work into this base, two commits deep as in the workflow."""
        git("checkout", "-q", "--detach", base)
        git("merge", "-q", "--no-ff", "-m", "merge", "work")
        git("branch", "-f", "pull")
        subprocess.run(
            ["git", "clone", "-q", "--depth=2", "--branch=pull", there.as_uri(), here],
            check=True,
            capture_output=True,
        )
        return here

    there.mkdir()
    git("init", "-qb", "feat")
    commit("apps/a.py")
    git("checkout", "-qb", "base")
    return SimpleNamespace(git=git, commit=commit, merged=merged, there=there)


@pytest.mark.parametrize("base", ["feat", "base"])
@pytest.mark.parametrize("red_app", [False, True])
def test_documents_on_a_branch_with_another_app_than_feat_need_the_phones(github, base, red_app):
    """A pull request with only documents on a branch with a red app was green, and stayed green with the base feat."""
    if red_app:
        github.commit("apps/a.py", "a fault\n")
    github.git("checkout", "-qb", "work")
    github.commit("docs/a.json")
    assert phone_jobs.needed(github.merged(base)) is red_app


def test_a_change_of_the_app_against_the_base_alone_needs_the_phones(github):
    """The pull request brings the app of its base back to the one of feat: against feat only a document is new."""
    github.commit("apps/a.py", "a fault\n")
    github.git("checkout", "-qb", "work")
    github.commit("apps/a.py")
    github.commit("docs/a.json")
    here = github.merged("base")
    assert phone_jobs.needed(here) is True
    assert phone_jobs.changed(here, "HEAD^1") == ["apps/a.py", "docs/a.json"]
    subprocess.run(phone_jobs.FETCH, cwd=here, check=True)
    assert phone_jobs.changed(here, "FETCH_HEAD") == ["docs/a.json"]


def test_without_the_newest_feat_the_phones_run(github):
    github.git("checkout", "-qb", "work")
    github.commit("docs/a.json")
    here = github.merged("feat")
    assert phone_jobs.needed(here) is False
    github.git("branch", "-M", "feat", "gone")
    assert phone_jobs.needed(here) is True


def test_the_fetch_of_feat_uses_no_login():
    assert "credential.helper=" in phone_jobs.FETCH
    assert phone_jobs.FETCH[-2:] == ("origin", "refs/heads/feat")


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
