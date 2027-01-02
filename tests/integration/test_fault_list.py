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
    for flow in {look.BUILDS, look.JOURNEYS, *(one[2] for one in look.CHECKS)}:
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


def test_a_name_in_a_comment_does_not_count():
    dart = """
void main() {
// testWidgets('gone', (tester) async {});
  testWidgets(
    'in two '
    "pieces \\$5",
    (tester) async {},
  );
  test('on', () {}, skip: false);
}
"""
    assert {name: off for name, (_, off) in look.dart_tests(dart).items()} == {"in two pieces \\$5": None, "on": None}
    python = """
# def test_gone(): ...
NAME = "def test_in_a_text():"
def test_on():
    def test_inside(): ...
class Helper:
    def test_in_a_class(self): ...
"""
    assert {name: off for name, (_, off) in look.python_tests(python).items()} == {"test_on": None}


def test_a_part_of_a_phone_script_that_nothing_calls_is_switched_off():
    script = "start() {\n  :\n}\nlock() {\n  start   # not lock\n}\nboth() { start; }\nboth\n"
    assert {name: off for name, (_, off) in look.shell_parts(script).items()} == {
        "start": None,
        "lock": "nothing calls it",
        "both": None,
    }


PYTHON = """import pytest

def helper():
    return 1

@pytest.mark.parametrize("a", [1])
def test_it(a):
    assert a == helper()
"""
DART = """import 'package:test/test.dart';

void main() {
  group('all', () {
    for (final one in [
      'a',
      'b',
    ]) {
      test('it', () {
        expect(one, isNotEmpty);
      });
    }
  });
  part();
}

void part() {
  test('other', () {
    expect(1, 1);
  });
}
"""
SHELL = """look() {
  grep -q good page || exit 1
}
if [ -n "$1" ]; then look; exit 0; fi
"""
CHANGED, OFF = "has another text", "is switched off"


@pytest.mark.parametrize(
    ("whole", "name", "old", "new", "said"),
    [
        (PYTHON, "test_it", "assert a == helper()", "pass", CHANGED),
        (PYTHON, "test_it", "    assert a", "    return\n    assert a", CHANGED),
        (PYTHON, "test_it", "    assert a", "    pytest.skip()\n    assert a", OFF),
        (PYTHON, "test_it", "[1]", "[]", CHANGED),
        (PYTHON, "test_it", "@pytest", "@pytest.mark.remote\n@pytest", CHANGED),
        (PYTHON, "test_it", "@pytest", "@pytest.mark.skip\n@pytest", OFF),
        (PYTHON, "test_it", "def helper", "pytestmark = pytest.mark.remote\ndef helper", OFF),
        (PYTHON, "test_it", "def helper", "pytest.skip('x', allow_module_level=True)\ndef helper", OFF),
        (PYTHON, "test_it", "def helper", "pytest.importorskip('x')\ndef helper", OFF),
        (PYTHON, "test_it", "def helper", "@pytest.fixture(autouse=True)\ndef f():\n    pytest.skip()\ndef helper", OFF),
        (PYTHON, "test_it", "== helper()\n", "== helper()\ndef test_it():\n    pass\n", OFF),
        (PYTHON, "test_it", "== helper()\n", "== helper()\ntest_it = None\n", OFF),
        (PYTHON, "test_it", "== helper()\n", "== helper()\ndel test_it\n", OFF),
        (PYTHON, "test_it", "== helper()\n", "== helper()\ntest_it.__test__ = False\n", OFF),
        (DART, "it", "        expect(one, isNotEmpty);\n", "", CHANGED),
        (DART, "it", "        expect(one", "        return;\n        expect(one", CHANGED),
        (DART, "it", "        expect(one", "        markTestSkipped('x');\n        expect(one", OFF),
        (DART, "it", "      'a',\n      'b',\n", "", CHANGED),
        (DART, "it", "    for (", "    return;\n    for (", OFF),
        (DART, "it", "  group(", "  if (Platform.isLinux) {\n    return;\n  }\n  group(", OFF),
        (DART, "it", "      test(", "      if (one == 'a') continue;\n      test(", OFF),
        (DART, "it", "  });\n  part", "  }, skip: 'x');\n  part", OFF),
        (DART, "it", "  group(", "  setUp(() => markTestSkipped('x'));\n  group(", OFF),
        (DART, "it", "  group(", "  /*\n  group(", OFF),
        (DART, "it", "  group(", "  const text = \'\'\'\n  group(", OFF),
        (DART, "it", "  part();", "  test('it', () {});\n  part();", OFF),
        (DART, "it", "  part();", "  test('alone', () {}, solo: true);\n  part();", OFF),
        (DART, "it", "import", "@Tags(['not-built'])\nimport", OFF),
        (DART, "it", "import", "@Skip('x')\nimport", OFF),
        (DART, "it", "import", "@TestOn('mac-os')\nimport", OFF),
        (DART, "other", "  part();\n", "", OFF),
        (DART, "other", "  part();\n", "  if (1 > 2) part();\n", CHANGED),
        (SHELL, "look", "  grep -q good page || exit 1\n", "  :\n", CHANGED),
        (SHELL, "look", "  grep", "  return 0\n  grep", CHANGED),
        (SHELL, "look", "then look;", "then look || true;", CHANGED),
        (SHELL, "look", "if [", "look() { :; }\nif [", OFF),
        (SHELL, "look", "then look;", "then", OFF),
    ],
)
def test_an_emptied_or_switched_off_test_is_red(tmp_path, whole, name, old, new, said):
    """READER-26: the name still stood there, so each of these was green."""
    reader, file = {
        PYTHON: (".py", "tests/a.py"),
        DART: (".dart", "apps/frontend/test/a.dart"),
        SHELL: (".sh", "config/scripts/journeys.sh"),
    }[whole]
    good = look.READERS[reader](whole)[name]
    assert good[1] is None
    check = next(one[1] for one in look.CHECKS if file.startswith(one[0]))
    book = {
        "faults": [
            {
                "id": "1",
                "state": "guarded",
                "tests": [{"file": file, "name": name, "check": check, "sha256": look.sum_of(good[0])}],
            }
        ]
    }
    for flow in {look.BUILDS, look.JOURNEYS, *(one[2] for one in look.CHECKS)}:
        (tmp_path / flow).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / flow, tmp_path / flow)
    (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / file).write_text(whole, encoding="utf-8")
    assert look.problems(book, tmp_path) == []
    assert whole.count(old) == 1
    (tmp_path / file).write_text(whole.replace(old, new), encoding="utf-8")
    bad = look.problems(book, tmp_path)
    assert len(bad) == 1 and said in bad[0], bad


def test_a_conftest_that_skips_switches_off_every_test_below_it(tmp_path):
    (tmp_path / "tests/integration").mkdir(parents=True)
    (tmp_path / "tests/conftest.py").write_text("X = 1\n", encoding="utf-8")
    assert look.switched_off_beside("tests/integration/a.py", tmp_path) is None
    (tmp_path / "tests/conftest.py").write_text("def pytest_collection_modifyitems(items):\n    items.clear()\n", encoding="utf-8")
    assert "tests/conftest.py says" in look.switched_off_beside("tests/integration/a.py", tmp_path)


def test_a_sum_is_renewed_only_by_the_name_of_its_test(tmp_path):
    (tmp_path / "a.py").write_text(PYTHON, encoding="utf-8")
    lines = [{"file": "a.py", "name": one, "check": "test", "sha256": "0" * 64} for one in ("test_it", "test_else")]
    book = tmp_path / "list.json"
    book.write_text(json.dumps({"faults": [{"tests": lines}]}), encoding="utf-8")
    assert look.renew("test_it", book, tmp_path) == 0
    now = [one["sha256"] for one in json.loads(book.read_text(encoding="utf-8"))["faults"][0]["tests"]]
    assert now == [look.sum_of(look.python_tests(PYTHON)["test_it"][0]), "0" * 64]
    assert look.renew("test_else", book, tmp_path) == 1, "it is not in the file"
    assert look.renew("test_nobody", book, tmp_path) == 1, "it is not in the list"
    (tmp_path / "a.py").write_text("pytestmark = 1\n" + PYTHON, encoding="utf-8")
    assert look.renew("test_it", book, tmp_path) == 1, "a test that is off gets no sum"


def planted(state="guarded", **change):
    test = {
        "file": "tests/integration/test_finished_apps.py",
        "name": "test_FEAT236_XC9_TC54_never_on_the_phone_of_a_person",
        "check": "test",
        **change,
    }
    found = look.tests_of(ROOT / test["file"]).get(test["name"])
    test["sha256"] = look.sum_of(found[0]) if found else None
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


JOURNEYS = "apps/frontend/integration_test/journeys_test.dart"
PACKED = "the app shows the packed list"  # part 10


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        ("config/scripts/journeys.sh", "for part in 8 9 10;", "for part in 8 9;"),
        ("config/scripts/journeys.sh", "  for part in 8 9 10;", "  # for part in 8 9 10;"),
        ("config/scripts/journeys.sh", 'finish "$part" passed; done', "done"),
        (JOURNEYS, "case '10':", "case '12':"),
        (JOURNEYS, "    case '10':\n      longList();\n", ""),
    ],
)
def test_a_phone_test_in_a_part_that_is_not_run_is_red(tmp_path, file, old, new):
    fault = planted(file=JOURNEYS, name=PACKED, check="journey-tests")
    for one in (JOURNEYS, look.JOURNEYS, look.PHONES, look.BUILDS):
        (tmp_path / one).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / one, tmp_path / one)
    assert look.problems({"faults": [fault]}, tmp_path) == []
    text = (tmp_path / file).read_text(encoding="utf-8")
    assert text.count(old) == 1
    (tmp_path / file).write_text(text.replace(old, new), encoding="utf-8")
    assert look.problems({"faults": [fault]}, tmp_path) != []
    assert "journeys.sh does not run" in look.check_gap(fault["tests"][0], tmp_path)
