"""Every fault that came back names a test that really stands in the code (docs/build/fault-list.json, issue 705, point 8;
FEAT-236)."""

import copy
import importlib.util
import json
import shutil
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "check_fault_list", ROOT / "config/scripts/check_fault_list.py"
)
look = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(look)
BOOK = json.loads((ROOT / look.RECORD).read_text(encoding="utf-8"))
# the faults that the Developer saw; a line may change its state, but it never leaves the list
FAULTS = {
    *(
        "612",
        "614",
        "654",
        "698",
        "525",
        "536",
        "597",
        "688",
        "691",
        "697-ribbon",
        "697-three-builds",
    ),
    *("699-slow-website", "699-jumping-fact", "699-changed-isin", "706"),
    *("lock-asks-the-phone", "lock-asks-the-build"),
    *("lock-answered-by-our-code", "real-app-with-the-test-id"),
    *("slow-start", "late-scrolling", "later-first-card", "unlock-only-cancel"),
}


def test_every_fault_names_a_test_that_exists():
    assert look.problems(BOOK) == []


def test_no_fault_leaves_the_list():
    assert {one["id"] for one in BOOK["faults"]} >= FAULTS


def test_the_list_keeps_its_form():
    form = json.loads((ROOT / BOOK["$schema"]).read_text(encoding="utf-8"))
    checker = jsonschema.Draft202012Validator(form)
    assert list(checker.iter_errors(BOOK)) == []
    for state, more in (
        ("guarded", {"tests": []}),
        ("open", {"tests": []}),
        ("waiting", {"tests": []}),
    ):
        wrong = {
            **BOOK,
            "faults": [
                {
                    "id": "1",
                    "issue": 1,
                    "fault": "a fault of a test",
                    "state": state,
                    **more,
                }
            ],
        }
        assert list(checker.iter_errors(wrong)), f"{state} without its words"


GUARDED = [
    (one["id"], test)
    for one in BOOK["faults"]
    if one["state"] == "guarded"
    for test in one["tests"]
]


@pytest.mark.parametrize(
    ("who", "test"), GUARDED, ids=[f"{who}-{n}" for n, (who, _) in enumerate(GUARDED)]
)
def test_a_named_test_that_gets_another_name_is_red(tmp_path, who, test):
    """The real file, with only the name of this one test changed."""
    text = (ROOT / test["file"]).read_text(encoding="utf-8")
    fault = {"id": who, "state": "guarded", "tests": [test]}
    for flow in {look.BUILDS, *(one[2] for one in look.CHECKS)}:
        (tmp_path / flow).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / flow, tmp_path / flow)
    file = tmp_path / test["file"]
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")
    assert look.problems({"faults": [fault]}, tmp_path) == []
    words = test["name"]
    while words not in text:  # a name can stand in several pieces
        words = words[:-1]
    renamed = text.replace(words, words[:-1] + "_")
    assert renamed != text
    file.write_text(renamed, encoding="utf-8")
    assert look.problems({"faults": [fault]}, tmp_path) == [
        f"{who}: {test['file']} has no test {test['name']!r}"
    ]
    file.unlink()
    assert look.problems({"faults": [fault]}, tmp_path) == [
        f"{who}: {test['file']} has no test {test['name']!r}"
    ]


def test_a_name_in_a_comment_or_a_switched_off_test_does_not_count():
    dart = """
// testWidgets('gone', (tester) async {});
  testWidgets(
    'in two '
    "pieces \\$5",
    (tester) async {},
  );
  test('off', () {}, skip: 'later');
  test('on', () {}, skip: false);
"""
    assert look.dart_tests(dart) == {
        "in two pieces \\$5": False,
        "off": True,
        "on": False,
    }
    assert look.dart_tests("@Skip('later')\nlibrary;\n  test('a', () {});\n") == {
        "a": True
    }
    python = """
# def test_gone(): ...
NAME = "def test_in_a_text():"
def test_on():
    def test_inside(): ...
@pytest.mark.skip(reason="later")
def test_off(): ...
class TestMore:
    def test_in_a_class(self): ...
"""
    assert look.python_tests(python) == {
        "test_on": False,
        "test_off": True,
        "test_in_a_class": False,
    }


def test_a_part_of_a_phone_script_that_nothing_calls_is_switched_off():
    script = "start() {\n  :\n}\nlock() {\n  start   # not lock\n}\nboth() { start; }\nboth\n"
    assert look.shell_parts(script) == {"start": False, "lock": True, "both": False}


def planted(state="guarded", **change):
    test = {
        "file": "tests/integration/test_fault_list.py",
        "name": "test_no_fault_leaves_the_list",
        "check": "test",
        **change,
    }
    return {"id": "1", "state": state, "why": "a reason", "tests": [test]}


@pytest.mark.parametrize(
    ("fault", "said"),
    [
        (planted(check="code"), "is run by test, not by code"),
        (planted(file="config/scripts/setup.sh", name="nothing"), "has no test"),
        (
            planted(
                file="config/scripts/journeys.sh",
                name="finished_apps",
                check="journey-tests",
            ),
            None,
        ),
        (planted("waiting"), "say guarded"),
        ({**planted(), "tests": []}, "no test is named"),
        ({"id": "1", "state": "open", "tests": []}, "nothing says why"),
    ],
)
def test_a_line_that_is_not_true_is_named(fault, said):
    bad = look.problems({"faults": [copy.deepcopy(fault)]})
    assert (said is None and bad == []) or (len(bad) == 1 and said in bad[0]), bad


def test_a_script_that_the_phones_do_not_run_proves_nothing():
    fault = planted(
        file="config/scripts/speed_test.sh",
        name="x",
        check="journey-tests",
    )
    gap = look.check_gap(fault["tests"][0], ROOT)
    assert (
        gap
        == ".github/workflows/journey-tests.yml does not run config/scripts/speed_test.sh"
    )
