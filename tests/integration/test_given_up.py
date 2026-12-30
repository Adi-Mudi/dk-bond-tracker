"""Parts that their makers gave up: planted parts in false registries, and the issue job against a false GitHub."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "config/scripts"))
SPEC = importlib.util.spec_from_file_location("check_supply_chain_for_given_up", ROOT / "config/scripts/check_supply_chain.py")
supply = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(supply)
given_up = supply.given_up

GOOGLE, CENTRAL, PLUGINS = given_up.MAVEN


def pom(inside="", project="o/good"):
    return f'<project xmlns="http://maven.apache.org/POM/4.0.0">{inside}<scm><url>https://github.com/{project}</url></scm></project>'


def listed(newest):
    return f"<metadata><versioning><release>{newest}</release></versioning></metadata>"


class Web:
    """False registries: address -> page. GitHub knows archived and gone projects; "silent" gets no answer."""

    def __init__(self, pages):
        self.pages = pages

    def json(self, url, headers=None):
        page = self.pages.get(url)
        if isinstance(page, Exception):
            raise page
        return page

    text = json

    def github(self, query):
        if "silent" in query:
            return None
        names = dict(given_up.re.findall(r'(r\d+): repository\(owner: "o", name: "(\w+)"\)', query))
        return {
            "data": {n: None if one == "gone" else {"isArchived": one == "archived"} for n, one in names.items()},
            "errors": [{"type": "NOT_FOUND", "path": [n]} for n, one in names.items() if one == "gone"],
        }


def say(part, pages):
    return given_up.ask({"it": part}, Web(pages), lambda task, items: [(one, task(one)) for one in items])


def pub(project="good", **more):
    return {"https://pub.dev/api/packages/a": {"latest": {"pubspec": {"repository": f"https://github.com/o/{project}/tree/main"}}, **more}}


def pypi(status="active", classifiers=(), project="good", summary=""):
    return {
        "https://pypi.org/simple/a/": {"project-status": {"status": status}},
        "https://pypi.org/pypi/a/json": {"info": {"summary": summary, "classifiers": list(classifiers), "project_urls": {"Source": f"https://github.com/o/{project}"}}},
    }


def npm(project="good", newest=None, **old):
    place = "https://registry.npmjs.org/a/"
    return {f"{place}1.0.0": old, f"{place}latest": {**(newest or {}), "repository": {"url": f"git+https://github.com/o/{project}.git"}}}


def gradle(new="", old="", project="o/good", where=GOOGLE):
    place = f"{where}/g/x/a"
    return {f"{place}/maven-metadata.xml": listed("2.0"), f"{place}/2.0/a-2.0.pom": pom(new, project), f"{place}/1.0/a-1.0.pom": pom(old, project)}


MOVED = "<distributionManagement><relocation><groupId>g.y</groupId></relocation></distributionManagement>"
PUB, PYPI = (given_up.of_pub, "a"), (given_up.of_pypi, "a")
NPM, GRADLE = (given_up.of_npm, ("a", ("1.0.0",))), (given_up.of_gradle, ("g.x", "a", "1.0"))


@pytest.mark.parametrize(
    ("part", "pages", "why"),
    [
        (PUB, pub(isDiscontinued=True, replacedBy="b"), "discontinued on pub.dev, replaced by b"),
        (PUB, pub("archived"), "o/archived is archived"),
        (PYPI, pypi("archived"), "archived on PyPI"),
        (PYPI, pypi(classifiers=["Development Status :: 7 - Inactive"]), "marked inactive on PyPI"),
        (PYPI, pypi(project="gone"), "o/gone is gone"),
        (NPM, npm(deprecated="use b"), "1.0.0 is deprecated on npm: use b"),
        (NPM, npm("archived"), "o/archived is archived"),
        (NPM, npm(newest={"deprecated": "use b"}), "latest is deprecated on npm: use b"),
        (PYPI, pypi(summary="DEPRECATED: use b instead"), "DEPRECATED: use b instead"),
        (GRADLE, gradle(new=MOVED), "moved to g.y"),
        (GRADLE, gradle(old=MOVED, where=PLUGINS), "moved to g.y"),
        (GRADLE, gradle(new="<description>This library is deprecated.</description>", where=CENTRAL), "This library is deprecated"),
        (GRADLE, gradle(project="o/archived"), "o/archived is archived"),
    ],
)
def test_a_part_that_was_given_up_is_found(part, pages, why):
    given, unread = say(part, pages)
    assert why in given["it"]
    assert unread == {}


@pytest.mark.parametrize(("part", "pages"), [(PUB, pub()), (PYPI, pypi()), (NPM, npm()), (GRADLE, gradle())])
def test_a_good_part_is_left_alone_and_a_missing_page_is_told(part, pages):
    assert say(part, pages) == ({}, {})
    assert say(part, {}) == ({}, {"it": "is not found where it comes from"})


@pytest.mark.parametrize(
    "words",
    ["This library is discontinued", "This project is archived", "end of life", "DEPRECATED: use b instead", "It is no longer maintained.",
     "[deprecated] old reader", "Deprecated in favour of b", "This module has been officially retired", "Deprecated", "not actively maintained",
     "It reached its end-of-life in 2025", "This library is now deprecated."],
)
def test_the_makers_own_words_are_understood(words):
    assert given_up.told(words)
    assert given_up.plain(words) in say(PYPI, pypi(summary=words))[0]["it"]
    assert say(GRADLE, gradle(new=f"<description>{words}</description>"))[0]


@pytest.mark.parametrize(
    "words",
    [None, "", "Python @deprecated decorator to deprecate old python classes, functions or methods.", "Reads archived files", "A maintained and supported library",
     "Warns about deprecated calls", "Finds obsolete files", "The library is maintained"],
)
def test_a_part_that_is_only_named_like_that_is_left_alone(words):
    assert given_up.told(words) == []


def test_a_refused_question_is_told_for_its_part_and_all_others_go_on():
    pages = {**pub(isDiscontinued=True), "https://pypi.org/simple/a/": supply.ask_web.Refused("pypi.org answers 429")}
    pages |= {f"{GOOGLE}/g/x/a/maven-metadata.xml": "<html>not a list", "https://registry.npmjs.org/a/1.0.0": []}
    given, unread = given_up.ask({"b": PYPI, "c": PUB, "d": GRADLE, "e": NPM}, Web(pages), lambda task, items: [(one, task(one)) for one in items])
    assert list(given) == ["c"]
    assert unread["b"] == "cannot be read: pypi.org answers 429"
    assert unread.keys() == {"b", "d", "e"}
    assert given_up.lines(given, unread).endswith("end\t\t\n")


def test_a_parent_page_names_the_project():
    parent = "<parent><groupId>g.x</groupId><artifactId>top</artifactId><version>3</version></parent>"
    pages = gradle()
    pages[f"{GOOGLE}/g/x/a/2.0/a-2.0.pom"] = f"<project>{parent}</project>"
    pages[f"{GOOGLE}/g/x/top/3/top-3.pom"] = pom(project="o/archived")
    assert "o/archived is archived" in say(GRADLE, pages)[0]["it"]


def test_github_without_an_answer_is_not_a_good_answer():
    assert say(PUB, pub("silent")) == ({}, {"it": "its GitHub project o/silent cannot be read"})


def test_the_registry_is_asked_and_not_the_lock_file():
    lock = json.dumps({"packages": {"": {}, "node_modules/a": {"version": "1.0.0"}, "node_modules/b/node_modules/a": {"version": "2.0.0", "deprecated": "x"}}})
    assert given_up.npm_parts(lambda _: lock) == {"a": ("1.0.0", "2.0.0")}
    assert say(NPM, npm(deprecated="since today"))[0]


def test_every_kind_of_part_we_use_is_asked():
    parts = given_up.ours(supply.text, supply.hosted(), ["actions/checkout"], [("Gradle", "gradle/gradle")])
    assert {"npm:glob", "npm:@stoplight/spectral-cli", "PyPI:waitress", "action:actions/checkout", "tool:Gradle"} <= parts.keys()
    assert {"Gradle:androidx.biometric:biometric", "Gradle:org.jetbrains.kotlin.android:org.jetbrains.kotlin.android.gradle.plugin"} <= parts.keys()
    assert {f"pub:{one}" for one in supply.hosted()} <= parts.keys()
    assert not [one for one in parts if "flutter-plugin" in one or ":io.flutter" in one]


def test_an_open_issue_quiets_only_its_own_part():
    given = {"npm:a": "old", "npm:ab": "old"}
    out = given_up.gaps(given, {"pub:c": "is not found"}, {"Replace: npm:ab", "Replace packages npm:a"})
    assert [one.split(" ")[0] for one in out] == ["npm:a", "pub:c"]


def test_the_words_of_a_stranger_call_nobody():
    assert given_up.plain("ask @someone\n`rm` <b>[x](http://y)\t#12") == "ask someone rm b x (http://y) 12"


STEPS = yaml.safe_load((ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8"))["jobs"]["replacement-issue"]["steps"]
GITHUB = """#!/usr/bin/env python3
import json, os, sys
home = os.environ["RUNNER_TEMP"]
issues = json.load(open(home + "/all.json"))
said = sys.argv[1:]
value = lambda name: said[said.index(name) + 1]
if said[1] == "list" and "--search" not in said:
    assert value("--state") == "all" and int(value("--limit")) >= 1000
    print("".join(f"{state}\\t{n}\\t{title}\\n" for n, (state, title) in issues.items() if title.startswith("Replace: ")), end="")
elif said[1] == "create":
    assert open(value("--body-file")).read()
    issues[str(len(issues) + 1000)] = ["OPEN", value("--title")]
elif said[1] in ("close", "reopen"):
    assert issues[said[2]][0] == {"close": "OPEN", "reopen": "CLOSED"}[said[1]]
    issues[said[2]][0] = {"close": "CLOSED", "reopen": "OPEN"}[said[1]]
json.dump(issues, open(home + "/all.json", "w"))
"""


@pytest.fixture
def github(tmp_path):
    """A false GitHub that keeps its issues in a file; run(given up, not read) gives the exit code and all issues."""
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/gh").write_text(GITHUB, encoding="utf-8")
    (tmp_path / "bin/gh").chmod(0o755)
    everything = tmp_path / "all.json"
    everything.write_text('{"7": ["OPEN", "Another issue"]}', encoding="utf-8")

    def run(given, unread=(), page=None, others=""):
        rows = given_up.lines(dict.fromkeys(given, "old"), dict.fromkeys(unread, "silent"))
        (tmp_path / "given-up.txt").write_text(rows if page is None else page, encoding="utf-8")
        (tmp_path / "online.txt").write_text(others, encoding="utf-8")
        env = {"PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path), "GITHUB_REPOSITORY": "o/r", "PAUSE": "0"}
        codes = [subprocess.run(["bash", "-e", "-c", one["run"]], env=env, capture_output=True, check=False).returncode for one in STEPS if "run" in one]
        found = json.loads(everything.read_text(encoding="utf-8")).values()
        return max(codes), sorted(f"{state} {title}" for state, title in found if title != "Another issue")

    return run


A, B = "npm:@x/a", "Gradle:g.x:b"


def test_each_part_gets_one_issue_and_never_a_second_one(github):
    both = [f"OPEN Replace: {B}", f"OPEN Replace: {A}"]
    assert github([A, B]) == (0, both)
    assert github([A, B]) == (0, both)


def test_the_issue_closes_when_the_part_is_replaced_and_the_same_one_opens_again(github):
    github([A, B])
    assert github([B]) == (0, [f"CLOSED Replace: {A}", f"OPEN Replace: {B}"])
    assert github([A, B]) == (0, [f"OPEN Replace: {B}", f"OPEN Replace: {A}"])


def test_a_name_that_is_only_a_part_of_another_name_is_another_part(github):
    assert github(["npm:ab"]) == (0, ["OPEN Replace: npm:ab"])
    assert github(["npm:a"]) == (0, ["CLOSED Replace: npm:ab", "OPEN Replace: npm:a"])
    assert github(["npm:ab"]) == (0, ["CLOSED Replace: npm:a", "OPEN Replace: npm:ab"])


def test_what_could_not_be_read_today_changes_nothing(github):
    github([A])
    assert github([], unread=[A]) == (0, [f"OPEN Replace: {A}"])
    assert github([B], unread=[A, "npm:new"]) == (0, [f"OPEN Replace: {B}", f"OPEN Replace: {A}"])


@pytest.mark.parametrize("broken", ["", "given up\tnpm:b\told\n"])
def test_half_a_list_opens_and_closes_nothing(github, broken):
    github([A])
    assert github([], page=broken) == (1, [f"OPEN Replace: {A}"])


def test_other_findings_share_an_issue_and_given_up_parts_do_not_stand_in_it(github):
    alone = f"ERROR online: {A} is given up (old), and no open issue\n"
    assert github([A], others=alone) == (0, [f"OPEN Replace: {A}"])
    found = github([A], others=alone + "ERROR online: PyPI: b 1.0 is yanked: x\n")[1]
    assert len(found) == 2
    assert "Replace packages flagged by the daily check" in found[0]
