"""The supply chain check passes the project as it is and finds each planted mistake."""

import copy
import datetime
import importlib.util
import json
import re
from pathlib import Path

import pytest
import yaml

FILE = Path(__file__).resolve().parents[2] / "config/scripts/check_supply_chain.py"
SPEC = importlib.util.spec_from_file_location("check_supply_chain", FILE)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)
REAL_TEXT = check.text
REC = check.record()


def with_files(monkeypatch, **changes):
    """Makes the check read changed copies of some files; the files on disk stay as they are."""
    files = {k.replace("__", "/").replace("_DOT_", "."): v for k, v in changes.items()}
    monkeypatch.setattr(check, "text", lambda rel: files[rel] if rel in files else REAL_TEXT(rel))


def test_the_project_as_it_is_passes():
    assert check.main([]) == 0


def test_unpinned_or_unlisted_action_is_found(tmp_path, monkeypatch):
    wf = tmp_path / "x.yml"
    wf.write_text("steps:\n  - uses: actions/checkout@v7\n  - uses: actions/cache@" + "a" * 40 + " # v9.9.9\n")
    monkeypatch.setattr(check, "workflows", lambda: [wf])
    found = check.check_actions(REC)
    assert any("actions/checkout@v7 is not pinned" in p for p in found)
    assert any("is not listed" in p for p in found)


def test_unlisted_secret_is_found(tmp_path, monkeypatch):
    wf = tmp_path / "x.yml"
    wf.write_text("env:\n  K: ${{ secrets.NEW_CLOUD_KEY }}\n")
    monkeypatch.setattr(check, "workflows", lambda: [wf])
    assert any("NEW_CLOUD_KEY is not in docs/security/secrets.json" in p for p in check.check_secrets(REC))


@pytest.mark.parametrize(
    "rel, add, said",
    [
        ("apps/backend/requirements.txt", "--extra-index-url https://example.org/simple\n", "another package source"),
        ("apps/backend/requirements-dev.txt", "evil @ git+https://example.org/evil.git\n", "another package source"),
        (
            "apps/backend/requirements.lock",
            "#   --extra-index-url https://pypi.flet.dev --x\n",
            "another package source",
        ),
    ],
)
def test_other_python_source_is_found(monkeypatch, rel, add, said):
    with_files(monkeypatch, **{rel.replace("/", "__"): REAL_TEXT(rel) + add})
    assert any(said in p for p in check.check_sources(REC))


def test_flet_index_only_in_the_android_lock_passes():
    assert not [p for p in check.check_sources(REC) if "flet" in p]


def test_other_pub_source_and_gradle_repository_are_found(monkeypatch):
    lock = REAL_TEXT("apps/frontend/pubspec.lock").replace(
        "sdks:", "  evil:\n    dependency: transitive\n    source: git\nsdks:", 1
    )
    gradle = REAL_TEXT("apps/frontend/android/build.gradle.kts").replace(
        "mavenCentral()", "mavenCentral()\n        jcenter()", 1
    )
    monkeypatch.setattr(
        check,
        "text",
        lambda rel: (
            {"apps/frontend/pubspec.lock": lock, "apps/frontend/android/build.gradle.kts": gradle}.get(rel)
            or REAL_TEXT(rel)
        ),
    )
    found = check.check_sources(REC)
    assert any("evil comes from source 'git'" in p for p in found)
    assert any("jcenter()" in p for p in found)


def test_undeclared_and_unused_packages_are_found(monkeypatch):
    real = check.py_imports
    monkeypatch.setattr(
        check, "py_imports", lambda folder: real(folder) | ({"requests"} if folder.endswith("src") else set())
    )
    rec = copy.deepcopy(REC)
    rec["imports"]["tools"].remove("ruff")
    found = check.check_imports(rec)
    assert any("src imports requests" in p for p in found)
    assert any("ruff is declared but never imported" in p for p in found)


def test_first_use_date_that_passed_is_found(monkeypatch):
    monkeypatch.setattr(check, "TODAY", datetime.date(2027, 2, 1))
    rec = copy.deepcopy(REC)
    rec["imports"]["not_imported_yet"] = [{"package": "flask", "step": "step 8", "by": "2027-01-31"}]
    assert any("flask: its first use was due" in p for p in check.check_imports(rec))


def test_expired_or_long_waiver_is_found(monkeypatch):
    monkeypatch.setattr(check, "TODAY", datetime.date(2027, 1, 10))
    rec = copy.deepcopy(REC)
    rec["waivers"]["list"] = [
        {
            "finding": "GHSA-old",
            "reason": "r",
            "protection": "p",
            "owner": "o",
            "opened": "2026-12-01",
            "expires": "2027-01-01",
        },
        {
            "finding": "GHSA-long",
            "reason": "r",
            "protection": "p",
            "owner": "o",
            "opened": "2027-01-01",
            "expires": "2027-06-01",
        },
    ]
    found = check.check_waivers(rec)
    assert any("GHSA-old expired" in p for p in found)
    assert any("GHSA-long runs 151 days" in p for p in found)


def test_component_past_its_support_is_found(monkeypatch):
    monkeypatch.setattr(check, "TODAY", datetime.date(2030, 1, 1))
    assert any("CPython" in p and "support ended 2029-10-31" in p for p in check.check_support(REC))


def test_two_major_versions_are_found(monkeypatch):
    lock = (
        REAL_TEXT("apps/frontend/android/app/gradle.lockfile")
        + "com.example:lib:1.0.0=releaseRuntimeClasspath\ncom.example:lib:2.0.0=releaseRuntimeClasspath\n"
    )
    with_files(monkeypatch, apps__frontend__android__app__gradle_DOT_lockfile=lock)
    assert any("com.example:lib in major versions" in p for p in check.check_duplicates(REC))


def test_record_lists_every_registry_of_the_register():
    reg = json.loads(REAL_TEXT("docs/stack/stack-register.json"))
    assert all(c.get("registry") in check.REGISTRIES for c in reg["components"])


def test_install_without_wheels_only_is_found(tmp_path, monkeypatch):
    wf = tmp_path / "x.yml"
    wf.write_text("run: pip install --require-hashes -r apps/backend/requirements-dev.lock\n")
    monkeypatch.setattr(check, "workflows", lambda: [wf])
    assert any("must use --only-binary" in p for p in check.check_installs(REC))


@pytest.mark.parametrize(
    "line",
    [
        "run: pip3 install --require-hashes -r apps/backend/requirements-dev.lock",
        "run: pip install --only-binary=:none: --require-hashes -r x.lock",
        "run: pip install --requirement x.lock --only-binary=:all:",
        "run: python3 -m pip install somepackage",
        "run: pip install --only-binary=:all: --no-binary=:all: --require-hashes -r x.lock",
        "run: pip install \\\n          --require-hashes -r x.lock",
    ],
)
def test_every_unsafe_install_form_is_found(tmp_path, monkeypatch, line):
    wf = tmp_path / "x.yml"
    wf.write_text(line + "\n")
    monkeypatch.setattr(check, "workflows", lambda: [wf])
    assert check.check_installs(REC)


def test_flet_line_with_an_added_index_is_found(monkeypatch):
    rel = "apps/backend/requirements-android.lock"
    changed = REAL_TEXT(rel).replace(check.FLET_LINE, check.FLET_LINE + " --extra-index-url https://evil.example", 1)
    with_files(monkeypatch, **{rel.replace("/", "__").replace(".", "_DOT_"): changed})
    assert any("another package source" in p for p in check.check_sources(REC))


def test_docker_action_and_bracket_secret_are_found(tmp_path, monkeypatch):
    wf = tmp_path / "x.yml"
    wf.write_text("steps:\n  - uses: docker://alpine:3\n  - run: echo ${{ secrets['HIDDEN_KEY'] }}\n")
    monkeypatch.setattr(check, "workflows", lambda: [wf])
    assert any("docker://alpine:3" in p for p in check.check_actions(REC))
    assert any("HIDDEN_KEY" in p for p in check.check_secrets(REC))


def test_python_lock_with_two_major_versions_is_found(monkeypatch):
    rel = "apps/backend/requirements.lock"
    with_files(monkeypatch, **{rel.replace("/", "__").replace(".", "_DOT_"): REAL_TEXT(rel) + "flask==2.0.0 \\\n"})
    assert any("flask in major versions" in p for p in check.check_duplicates(REC))


def test_install_with_another_index_is_found(tmp_path, monkeypatch):
    wf = tmp_path / "x.yml"
    wf.write_text(
        "run: pip install --only-binary=:all: --require-hashes --extra-index-url https://evil.example -r x.lock\n"
    )
    monkeypatch.setattr(check, "workflows", lambda: [wf])
    assert any("another package source" in p for p in check.check_installs(REC))


def test_secrets_inherit_is_found(tmp_path, monkeypatch):
    wf = tmp_path / "x.yml"
    wf.write_text("jobs:\n  call:\n    uses: ./.github/workflows/y.yml\n    secrets: inherit\n")
    monkeypatch.setattr(check, "workflows", lambda: [wf])
    assert any("secrets: inherit" in p for p in check.check_secrets(REC))


def test_a_library_without_a_release_for_a_year_needs_an_open_issue(monkeypatch):
    old = (check.TODAY - datetime.timedelta(days=366)).isoformat()
    new = (check.TODAY - datetime.timedelta(days=300)).isoformat()
    monkeypatch.setattr(check, "issue_is_open", lambda number: number == 7)
    rec = {"replacement_issues": [{"package": "waiting", "issue": 7}, {"package": "closed", "issue": 8}]}
    found = check.without_release({"fresh": new, "waiting": old, "closed": old, "alone": old, "gone": None}, rec)
    assert [p.split(":")[0] for p in found] == ["alone", "closed", "gone"]


def test_a_replacement_issue_that_is_no_longer_needed_is_found(monkeypatch):
    monkeypatch.setattr(check, "issue_is_open", lambda number: True)
    rec = {"replacement_issues": [{"package": "fresh", "issue": 7}]}
    assert "take it out" in check.without_release({"fresh": check.TODAY.isoformat()}, rec)[0]


def test_npm_tools_that_may_run_install_scripts_are_found(tmp_path, monkeypatch):
    wf = tmp_path / "x.yml"
    wf.write_text("run: npx --yes @stoplight/spectral-cli@6.17.1 lint a.yaml\n")
    monkeypatch.setattr(check, "workflows", lambda: [wf])
    assert any("install scripts" in p for p in check.check_installs(REC))
    wf.write_text("run: npm_config_ignore_scripts=true npx --yes @stoplight/spectral-cli@6.17.1 lint a.yaml\n")
    assert not check.check_installs(REC)


@pytest.mark.parametrize(
    "version, span, inside",
    [
        ("9.3.1", ">= 9.0.0, <= 9.9.3", True),
        ("9.9.4", ">= 9.0.0, <= 9.9.3", False),
        ("3.47.1.0", "3.6.14.1-3.41.2.1", False),
        ("3.40.0.0", "3.6.14.1-3.41.2.1", True),
        ("8.12", "= 8.12", True),
        ("v2025.11.09", "< 2026.1", True),
        ("1.0", "all of them", None),
    ],
)
def test_a_version_is_compared_with_the_versions_of_a_warning(version, span, inside):
    assert check.touches(version, span) is inside


def github_says(monkeypatch, archived=False, day="2099-01-01", warnings=()):
    repo = {"isArchived": archived, "releases": {"nodes": [{"publishedAt": f"{day}T00:00:00Z"}]}, "refs": {"nodes": []}}
    monkeypatch.setattr(check, "ask_github", lambda *a: {"data": {"repository": repo}} if a[0] == "graphql" else list(warnings))
    monkeypatch.setattr(check, "issue_is_open", lambda number: number == 561)


def warning(span, package="Gradle", weight="high"):
    vulnerable = [{"package": {"name": package}, "vulnerable_version_range": span}]
    return {"ghsa_id": "GHSA-1", "severity": weight, "vulnerabilities": vulnerable}


def tool_says(rec=None):
    state = check.tool_state(("Gradle", "9.3.1", "gradle/gradle", "GitHub"))
    return check.tool_gaps([state], REC | {"replacement_issues": [], "advisories_read": []} | (rec or {}))


def test_a_closed_or_old_tool_needs_an_open_issue(monkeypatch):
    github_says(monkeypatch)
    assert tool_says() == []
    github_says(monkeypatch, archived=True)
    assert "its makers closed the project" in tool_says()[0]
    assert tool_says({"replacement_issues": [{"package": "Gradle", "issue": 561}]})[1:] == []
    github_says(monkeypatch, day="2020-01-01")
    assert "last release 2020-01-01" in tool_says()[0]


def test_a_weak_tool_is_found(monkeypatch):
    github_says(monkeypatch, warnings=[warning("<= 9.9.3")])
    assert "known weakness GHSA-1" in tool_says()[0]
    assert tool_says({"advisories_read": [{"finding": "GHSA-1"}]}) == []
    for harmless in (warning("<= 9.9.3", weight="low"), warning("< 9.0")):
        github_says(monkeypatch, warnings=[harmless])
        assert tool_says() == []
    github_says(monkeypatch, warnings=[warning("some versions")])
    assert "read it" in tool_says()[0]


def test_a_tool_that_cannot_be_read_is_a_problem(monkeypatch):
    monkeypatch.setattr(check, "ask_github", lambda *a: None)
    assert "cannot be read" in tool_says()[0]


def test_every_tool_of_the_register_is_searched():
    names = {name for name, *_ in check.tools()}
    assert {"Gradle", "@stoplight/prism-cli", "Liquibase"} <= names
    register = json.loads(check.text("docs/stack/stack-register.json"))["components"]
    hand = json.loads(check.text("docs/stack/library-judgements.json"))
    own = {c["name"] for c in register if c["registry"] not in ("PyPI", "pub.dev") and c["id"] not in hand["without_marks"]}
    assert names == own


def test_the_search_runs_every_day():
    text = (check.ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8")
    assert "cron: '17 3 * * 0,2-6'" in text
    assert "cron: '17 3 * * 1'" in text


def test_the_update_robot_offers_big_updates_alone_and_leaves_out_what_follows_another_part():
    robot = yaml.safe_load(REAL_TEXT(".github/dependabot.yml"))
    for one in robot["updates"]:
        assert one["schedule"] == {"interval": "monthly"}
        assert one["open-pull-requests-limit"] > 0
        assert one["cooldown"]["default-days"] >= 7
        assert [group["update-types"] for group in one["groups"].values()] == [["minor", "patch"]]
        for left_out in one.get("ignore", []):  # a repair of a weak part still comes
            assert all(kind.startswith("version-update:") for kind in left_out["update-types"])

    def names(file):
        lines = REAL_TEXT(f"apps/backend/{file}").splitlines()
        return {re.split(r"[=\[ ;]", line)[0].lower() for line in lines if re.match(r"[A-Za-z]", line)}

    python = next(one for one in robot["updates"] if one["package-ecosystem"] == "pip")
    follow = names("constraints-android.txt") - names("requirements.txt") - names("requirements-dev.txt")
    assert {one["dependency-name"] for one in python["ignore"]} == follow
