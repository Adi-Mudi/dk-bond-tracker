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

WORKFLOW = ROOT / ".github/workflows/journey-tests.yml"


def form(text):
    """The workflow without its lines of comment and without the pinned numbers of the actions, which a robot raises."""
    lines = [
        re.sub(r"(uses: \S+@)[0-9a-f]{40}( # v[\d.]+)?$", r"\1PIN", line)
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    return "\n".join(lines) + "\n"


# The one form that a person has read: gaps() names the known faults, this finds every other one. Whoever changes the workflow
# changes the same lines here.
FORM = r'''
name: journey-tests
on:
  pull_request:   # no filter of files: journeys-green must always be there. The job "changed" says whether the phones run
  workflow_dispatch:
permissions:
  contents: read
concurrency:
  group: journey-tests-${{ github.ref }}
  cancel-in-progress: true
env:
  FLUTTER_COMMIT: c197ca5199e9ee5661e865596c9c07294dfab51c   # version 3.47.9, apps/frontend/.flutter-version
jobs:
  changed:   # do the phones have to run? Only for a change of documents alone they do not
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    outputs:
      phones: ${{ steps.look.outputs.phones }}
    steps:
      - uses: actions/checkout@PIN
        with:
          fetch-depth: 2   # the merge of the pull request and what it is merged into
          persist-credentials: false
      - id: look
        run: python3 -B config/scripts/phone_jobs.py needed >> "$GITHUB_OUTPUT"
  first:
    needs: [changed]
    if: needs.changed.outputs.phones == 'yes'
    name: Start, lock and both apps, Android API ${{ matrix.api }}
    runs-on: ubuntu-24.04
    timeout-minutes: 45
    strategy:
      fail-fast: false
      matrix:
        api: [28, 36]   # the oldest and the newest supported Android
    steps:
      - &checkout
        uses: actions/checkout@PIN
        with:
          fetch-depth: 2   # check_ran.py asks which files the pull request changes
          persist-credentials: false
      - &flutter-store
        name: Saved Flutter and app packages
        uses: actions/cache@PIN
        with:
          path: |
            ~/flutter
            ~/.pub-cache
          key: flutter-${{ env.FLUTTER_COMMIT }}-${{ hashFiles('apps/frontend/pubspec.lock') }}
      - &flutter
        name: Flutter, exactly the pinned commit
        run: |
          if [ ! -d ~/flutter/.git ]; then
            git clone --quiet --depth 1 --branch "$(cat apps/frontend/.flutter-version)" https://github.com/flutter/flutter ~/flutter
          fi
          test "$(git -C ~/flutter rev-parse HEAD)" = "$FLUTTER_COMMIT"
          echo "$HOME/flutter/bin" >> "$GITHUB_PATH"
          ~/flutter/bin/flutter config --no-analytics >/dev/null
          cd apps/frontend && ~/flutter/bin/flutter pub get --enforce-lockfile
      - &emulator
        name: Emulator
        env:
          API: ${{ matrix.api }}
        run: |
          echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm.rules >/dev/null
          sudo udevadm control --reload-rules
          sudo udevadm trigger --name-match=kvm --settle
          df -h /
          bash config/scripts/emulator.sh "$API"
      - &android-store
        name: Saved Android packages of code-checks, only read here
        uses: actions/cache/restore@PIN
        with:
          path: |
            ~/.gradle/caches
            ~/.gradle/wrapper
            ~/.flet/cache
          key: android-${{ hashFiles('apps/frontend/android/**/*.gradle*', 'apps/frontend/android/**/*.lockfile', 'apps/frontend/android/gradle/**', 'apps/backend/requirements-android.lock', 'apps/backend/python-android.sha256') }}
      - name: Both finished apps start, and only the real one has a lock
        env:
          API: ${{ matrix.api }}
          DKBT_RAN: ${{ runner.temp }}/ran   # what the phone really did, for check_ran.py
        run: |
          export JAVA_HOME="$JAVA_HOME_21_X64" PATH="$ANDROID_HOME/platform-tools:$PATH"
          mkdir -p "$RUNNER_TEMP/seen"
          (while sleep 5; do adb exec-out screencap -p > "$RUNNER_TEMP/seen/$(date +%H%M%S).png" || true; done) &
          DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh finished
      - name: Both finished apps open together, each with its own engine and bonds
        env:
          API: ${{ matrix.api }}
          DKBT_RAN: ${{ runner.temp }}/ran   # what the phone really did, for check_ran.py
        run: |   # the step before has built both files
          export PATH="$ANDROID_HOME/platform-tools:$PATH"
          APKS=apps/frontend/build/app/outputs/flutter-apk
          DKBT_DEVICE=emulator-5554 timeout -k 5 1200 bash config/scripts/two_apps.sh "$APKS/app-x86_64-test-saved.apk" "$APKS/app-x86_64-release-saved.apk"
      - name: The named tests really ran and passed
        if: always()
        env:
          API: ${{ matrix.api }}
        run: python3 -I -B config/scripts/check_ran.py phone-first "$RUNNER_TEMP/ran"
      - name: Keep the report of this run
        if: always()
        uses: actions/upload-artifact@PIN
        with:
          name: report-phone-first-api-${{ matrix.api }}-${{ github.run_attempt }}
          path: ${{ runner.temp }}/test-report.json
          if-no-files-found: error
          retention-days: 90
      - &new-checksums
        name: Checksums of new Android packages, a proposal to be read
        if: failure() && matrix.api == 36 && hashFiles('apps/frontend/android/build/reports/dependency-verification/**') != ''
        run: |
          export JAVA_HOME="$JAVA_HOME_21_X64"
          WRITE_LOCKS=1 bash config/scripts/build_android.sh journeys
          mkdir -p "$RUNNER_TEMP/seen"
          diff --suppress-common-lines <(git show HEAD:apps/frontend/android/gradle/verification-metadata.xml) apps/frontend/android/gradle/verification-metadata.xml > "$RUNNER_TEMP/seen/new-checksums.diff" || true
      - &phone-log
        name: Log of the phone
        if: always()
        run: |
          mkdir -p "$RUNNER_TEMP/seen"
          timeout 60 "$ANDROID_HOME/platform-tools/adb" logcat -d > "$RUNNER_TEMP/seen/logcat.txt" || true
          cp "$RUNNER_TEMP/emulator.log" "$RUNNER_TEMP/seen/" || true
          find "$RUNNER_TEMP/seen" -name '*.png' | sort | head -n -12 | xargs -r rm --
          df -h /
      - name: Keep pictures and log
        if: always()
        uses: actions/upload-artifact@PIN
        with:
          name: seen-first-api-${{ matrix.api }}
          path: ${{ runner.temp }}/seen
          retention-days: 7
  journeys:
    needs: [changed, first]
    if: needs.changed.outputs.phones == 'yes'
    name: Android API ${{ matrix.api }}
    runs-on: ubuntu-24.04
    timeout-minutes: 60
    strategy:
      fail-fast: false
      matrix:
        api: [28, 36]   # the oldest and the newest supported Android
    steps:   # skipped when one phone of the job first is red
      - *checkout
      - *flutter-store
      - *flutter
      - *emulator
      - *android-store
      - name: Journeys in the real app
        env:
          API: ${{ matrix.api }}
          DKBT_RAN: ${{ runner.temp }}/ran   # what the phone really did, for check_ran.py
          DKBT_FINISHED_APPS: before   # by the job first
        run: |
          export JAVA_HOME="$JAVA_HOME_21_X64" PATH="$ANDROID_HOME/platform-tools:$PATH"
          mkdir -p "$RUNNER_TEMP/seen"
          (while sleep 5; do adb exec-out screencap -p > "$RUNNER_TEMP/seen/$(date +%H%M%S).png" || true; done) &
          DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh journeys
      - name: Source of the first app that can save bonds (database version 3)
        uses: actions/checkout@PIN
        with:
          ref: 3132d631084abf8768a0e42fc11328abe268431c
          path: tmp/older
          persist-credentials: false
      - name: Update of the older app with its bonds
        env:
          API: ${{ matrix.api }}
          DKBT_RAN: ${{ runner.temp }}/ran   # what the phone really did, for check_ran.py
        run: |
          export JAVA_HOME="$JAVA_HOME_21_X64" PATH="$ANDROID_HOME/platform-tools:$PATH"
          DKBT_DEVICE=emulator-5554 bash config/scripts/update_test.sh tmp/older apps/frontend/build/app/outputs/flutter-apk/app-debug.apk
      - name: The named tests really ran and passed
        if: always()
        env:
          API: ${{ matrix.api }}
        run: python3 -I -B config/scripts/check_ran.py phone-journeys "$RUNNER_TEMP/ran"
      - name: Keep the report of this run
        if: always()
        uses: actions/upload-artifact@PIN
        with:
          name: report-phone-journeys-api-${{ matrix.api }}-${{ github.run_attempt }}
          path: ${{ runner.temp }}/test-report.json
          if-no-files-found: error
          retention-days: 90
      - *new-checksums
      - *phone-log
      - name: Keep pictures and log
        if: always()
        uses: actions/upload-artifact@PIN
        with:
          name: seen-api-${{ matrix.api }}
          path: ${{ runner.temp }}/seen
          retention-days: 7
  pictures:   # golden tests; new pictures are made only here, so they always compare equal
    needs: [changed, first]
    if: needs.changed.outputs.phones == 'yes'
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - *checkout
      - *flutter-store
      - *flutter
      - name: Every page against its approved picture
        working-directory: apps/frontend
        run: flutter test --no-pub --tags pictures
      - name: New pictures, to be looked at before one is approved
        if: failure()
        working-directory: apps/frontend
        run: |
          mkdir -p "$RUNNER_TEMP/pictures"
          find test -name failures -type d -exec cp -r {} "$RUNNER_TEMP/pictures/" \;
          flutter test --no-pub --tags pictures --update-goldens || true
          cp -r test/goldens "$RUNNER_TEMP/pictures/"
      - name: Keep the new pictures
        if: failure()
        uses: actions/upload-artifact@PIN
        with:
          name: new-pictures
          path: ${{ runner.temp }}/pictures
          retention-days: 7
  journeys-green:   # the one check of this file that a merge needs: red when a job above is red, cancelled or did not run although it had to
    needs: [changed, first, journeys, pictures]
    if: always()
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    steps:
      - *checkout
      - name: Every job that had to run is green
        env:
          NEEDS: ${{ toJSON(needs) }}
        run: python3 -B config/scripts/phone_jobs.py green
'''.lstrip("\n")


def test_the_real_workflow_has_exactly_this_form():
    assert form(WORKFLOW.read_text(encoding="utf-8")) == FORM


def test_a_raised_action_keeps_the_form():
    text = WORKFLOW.read_text(encoding="utf-8")
    raised = re.sub(r"@[0-9a-f]{40} # v[\d.]+", f"@{'a' * 40} # v99.0.0", text)
    assert raised != text
    assert form(raised) == FORM


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("phone_jobs.py needed >>", "phone_jobs.py --help >>"),
        ("run: python3 -B config/scripts/phone_jobs.py needed >>", "run: echo phones=no >>"),
        ("run: python3 -B config/scripts/phone_jobs.py green", "run: echo phone_jobs.py green"),
        ("run: python3 -B config/scripts/phone_jobs.py green", "shell: bash {0}\n        run: python3 -B config/scripts/phone_jobs.py green"),
        ("          DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh finished", "          exit 0\n          DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh finished"),
        ("          DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh finished", "          set +e\n          DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh finished\n          true"),
        ("          DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh journeys", "          if ! DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh journeys; then echo red; fi"),
        ("          DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh journeys", "          echo DKBT_DEVICE=emulator-5554 bash config/scripts/build_android.sh journeys"),
        ("DKBT_FINISHED_APPS: before", "DKBT_JOURNEYS_FOR: phone"),
        ("api: [28, 36]", "api: [36, 36]"),
        ("$APKS/app-x86_64-release-saved.apk", "$APKS/app-x86_64-test-saved.apk"),
        ("--tags pictures\n      - name: New", "--tags pictures --update-goldens\n      - name: New"),
        ("permissions:", "defaults: {run: {shell: 'bash {0}'}}\npermissions:"),
        ("uses: actions/checkout@", "uses: somebody/checkout@"),
        ('        run: python3 -I -B config/scripts/check_ran.py phone-first "$RUNNER_TEMP/ran"\n', "        run: 'true'\n"),
        ('check_ran.py phone-journeys "$RUNNER_TEMP/ran"', 'check_ran.py phone-journeys "$RUNNER_TEMP/ran" || true'),
        ("        if: always()\n        env:\n          API: ${{ matrix.api }}\n        run: python3 -I", "        env:\n          API: ${{ matrix.api }}\n        run: python3 -I"),
        ("          DKBT_RAN: ${{ runner.temp }}/ran   # what the phone really did, for check_ran.py\n", ""),
        ("name: report-phone-first-api-${{ matrix.api }}-${{ github.run_attempt }}", "name: report"),
    ],
)
def test_a_workflow_that_cannot_fail_has_another_form(old, new):
    """READER-26: gaps() accepted ten of these."""
    text = WORKFLOW.read_text(encoding="utf-8")
    assert old in text
    changed = text.replace(old, new)
    yaml.safe_load(changed)
    assert form(changed) != FORM


TESTED = "The named tests really ran and passed"
KEPT = "Keep the report of this run"
SWITCHES = ("if", "continue-on-error", "shell", "env", "working-directory")  # of a step: each can let a red one pass


def frame(text, whole):
    """What decides about green in a workflow: its start, its jobs without their length and machine, in each step the words
    that can switch it off, and the steps whose name stands in "whole" with every word but the pinned number."""
    flow = yaml.safe_load(re.sub(r"(uses: \S+@)[0-9a-f]{40}", r"\1PIN", text))
    out = {key: one for key, one in flow.items() if key not in ("name", "jobs", "concurrency")}
    for name, job in flow["jobs"].items():
        steps = [
            step if step.get("name") in whole else {key: step[key] for key in SWITCHES if key in step}
            for step in job["steps"]
        ]
        out[name] = {key: one for key, one in job.items() if key not in ("steps", "runs-on", "timeout-minutes")}
        out[name]["steps"] = [step for step in steps if step]
    return out


def look(check, ran):
    """The two steps behind the tests, the same for every check."""
    return [
        {"name": TESTED, "if": "always()", "run": f'python3 -I -B config/scripts/check_ran.py {check} "$RUNNER_TEMP/{ran}"'},
        {
            "name": KEPT,
            "if": "always()",
            "uses": "actions/upload-artifact@PIN",
            "with": {
                "name": f"report-{check}-${{{{ github.run_attempt }}}}",
                "path": "${{ runner.temp }}/test-report.json",
                "if-no-files-found": "error",
                "retention-days": 90,
            },
        },
    ]


NOT_THE_ROBOT = "github.event_name != 'push' || !startsWith(github.event.head_commit.message, 'chore(release)')"
SUITE = "Run test suite (new code only, never legacy/)"
RUNS = """\
if [ ! -d tests ]; then echo "no tests/ folder yet — nothing to test (legacy/ is reference only)"; exit 0; fi
rc=0; python3 -m pytest tests -q -m 'not remote' -o junit_family=xunit1 --junitxml="$RUNNER_TEMP/ran.xml" || rc=$?
if [ "$rc" -eq 5 ]; then echo "no test files in tests/ yet (only folder READMEs) — nothing to run"; exit 0; fi
exit "$rc"
"""
ENGINE, APP, BOTH = "Every engine test", "Every app test", "Engine tests and app tests are green"
READ_ONLY = {"permissions": {"contents": "read"}}
# file: (the steps that are compared whole, the frame that a person has read). YAML 1.1 reads the word "on" as true
FRAMES = {
    "ci.yml": (
        {SUITE, TESTED, KEPT},
        {
            True: {"push": {"branches": ["dev", "main"]}, "pull_request": None},
            **READ_ONLY,
            "test": {"steps": [{"name": SUITE, "run": RUNS}, *look("test", "ran.xml")]},
            "layer-guard": {"steps": []},
        },
    ),
    "code-checks.yml": (
        {ENGINE, APP, BOTH, TESTED, KEPT},
        {
            True: {"pull_request": None, "push": {"branches": ["feat"]}, "workflow_dispatch": None},
            **READ_ONLY,
            "env": {"FLUTTER_COMMIT": "c197ca5199e9ee5661e865596c9c07294dfab51c"},
            "code": {
                "needs": ["engine-tests", "app-tests"],
                "if": f"always() && ({NOT_THE_ROBOT})",
                "steps": [
                    {
                        "name": BOTH,
                        "env": {"ENGINE": "${{ needs.engine-tests.result }}", "APP": "${{ needs.app-tests.result }}"},
                        "run": 'echo "engine tests: $ENGINE, app tests: $APP"\ntest "$ENGINE" = success && test "$APP" = success\n',
                    }
                ],
            },
            "engine-tests": {
                "if": NOT_THE_ROBOT,
                "steps": [
                    {"name": ENGINE, "run": 'make coverage-engine RAN="$RUNNER_TEMP/ran.xml"'},
                    *look("engine-tests", "ran.xml"),
                ],
            },
            "app-tests": {
                "if": NOT_THE_ROBOT,
                "steps": [
                    {"name": APP, "run": 'make coverage-app RAN="$RUNNER_TEMP/ran.json"'},
                    *look("app-tests", "ran.json"),
                    {"if": "github.event_name == 'pull_request'", "env": {"BASE": "${{ github.base_ref }}"}},
                ],
            },
            "android-build": {"if": NOT_THE_ROBOT, "steps": []},
        },
    ),
}


def workflow(file):
    return (ROOT / ".github/workflows" / file).read_text(encoding="utf-8")


@pytest.mark.parametrize("file", FRAMES)
def test_the_checks_of_a_merge_have_exactly_this_frame(file):
    """Who changes one of these lines changes it here too, and a person reads both."""
    whole, wanted = FRAMES[file]
    assert frame(workflow(file), whole) == wanted
    raised = re.sub(r"@[0-9a-f]{40} # v[\d.]+", f"@{'a' * 40} # v99.0.0", workflow(file))
    assert raised != workflow(file) and frame(raised, whole) == wanted, "a robot raises an action"


LOOKS = [(file, check, ran) for file, check, ran in (("ci.yml", "test", "ran.xml"), ("code-checks.yml", "engine-tests", "ran.xml"), ("code-checks.yml", "app-tests", "ran.json"))]


@pytest.mark.parametrize(("file", "check", "ran"), LOOKS)
def test_the_look_at_the_result_list_cannot_be_taken_out(file, check, ran):
    text, (whole, wanted) = workflow(file), FRAMES[file]
    run = f'        run: python3 -I -B config/scripts/check_ran.py {check} "$RUNNER_TEMP/{ran}"\n'
    step = f"      - name: {TESTED}\n        if: always()\n{run}"
    name = f"          name: report-{check}-${{{{ github.run_attempt }}}}\n"
    for old, new in (
        (step, ""),
        (step, step.replace("        if: always()\n", "")),
        (step, step.replace("always()", "false")),
        (step, f"{step}        continue-on-error: true\n"),
        (step, f"{step}        shell: bash {{0}}\n"),
        (step, f"{step}        env:\n          GITHUB_EVENT_NAME: push\n"),
        (run, run.replace('"\n', '" || true\n')),
        (run, run.replace(check, "other", 1)),
        (name, "          name: report\n"),
        (f"RAN=\"$RUNNER_TEMP/{ran}\"" if file != "ci.yml" else ' --junitxml="$RUNNER_TEMP/ran.xml"', ""),
    ):
        assert old in text, old
        assert frame(text.replace(old, new, 1), whole) != wanted, new


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        ("ci.yml", "-m 'not remote'", "-m 'not remote' --ignore=tests/integration/test_built_app.py"),
        ("ci.yml", '          exit "$rc"', "          exit 0"),
        ("ci.yml", "  test:\n", "  test:\n    if: false\n"),
        ("ci.yml", "  test:\n", "  test:\n    continue-on-error: true\n"),
        ("ci.yml", "  test:\n", "  test:\n    env:\n      PYTEST_ADDOPTS: -k other\n"),
        ("ci.yml", "permissions:", "defaults:\n  run:\n    shell: bash {0}\npermissions:"),
        ("ci.yml", "  pull_request:\n", "  pull_request:\n    paths: [apps/**]\n"),
        ("code-checks.yml", "    if: always() && (", "    if: ("),
        ("code-checks.yml", "needs: [engine-tests, app-tests]", "needs: [app-tests]"),
        ("code-checks.yml", 'test "$ENGINE" = success && ', ""),
        ("code-checks.yml", "APP: ${{ needs.app-tests.result }}", "APP: success"),
        ("code-checks.yml", "env:\n  FLUTTER", "env:\n  PYTEST_ADDOPTS: -k other\n  FLUTTER"),
        ("code-checks.yml", "make coverage-app", "make -i coverage-app"),
        ("code-checks.yml", "  app-tests:", "  app-tests:\n    continue-on-error: true"),
    ],
)
def test_a_check_of_a_merge_that_cannot_fail_has_another_frame(file, old, new):
    text, (whole, wanted) = workflow(file), FRAMES[file]
    assert old in text
    assert frame(text.replace(old, new, 1), whole) != wanted
