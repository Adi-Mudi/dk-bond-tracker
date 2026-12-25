import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "config" / "scripts"))
import check_tracking as tracking

SPEC = "docs/specs/FEAT-901.md"
TESTS = "apps/backend/tests/test_feat901_lookup.py"
FILES = {
    SPEC: "| FEAT-901.FR-001 | The app looks up. | Must | WL-C1 | AC-1 |\n"
    "| FEAT-901.XC-1 | clear (FR-001) | Given a, when b, then c. |\n"
    "| FEAT-901.XC-2 | privacy | none — no personal data |\n"
    "| FEAT-901.TC-1 | AC-1 | positive | automated |\n"
    "| FEAT-901.TC-2 | XC-1 | positive | manual only |\n",
    TESTS: "def test_FEAT901_AC1_TC1_found():\n    pass\n",
    tracking.MATRIX: f"ID,Test file\nFEAT-901,{TESTS}\nWL-C1,—\n",
    tracking.PRD: json.dumps({
        "requirements": [{"id": "WL-C1", "text": "one"}],
        "test_cases": [{"id": "TC-WL-C1"}],
        "test_bindings": [{"requirement_id": "WL-C1", "test_case_id": "TC-WL-C1"}],
    }),
    tracking.RTM: json.dumps({"rows": [{"requirement_id": "WL-C1", "requirement_text": "one"}]}),
}


class Tracking(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q", "-b", "feat")
        for name, text in FILES.items():
            self.write(name, text)
        self.write(tracking.BASELINE, json.dumps({"since": "HEAD", "accepted": []}))
        self.first = self.commit("chore: start")
        self.accept([])
        self.commit("chore: baseline")

    def git(self, *args):
        call = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false"]
        return subprocess.run([*call, *args], cwd=self.root, capture_output=True, text=True, check=True).stdout.strip()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def change(self, name, old, new):
        text = (self.root / name).read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.write(name, text.replace(old, new))

    def accept(self, keys):
        self.write(tracking.BASELINE, json.dumps({"since": self.first, "accepted": keys}))

    def commit(self, subject):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", subject)
        return self.git("rev-parse", "HEAD")

    def found(self, base=None):
        return "\n".join(tracking.problems(self.root, base))

    def test_complete_numbers_pass(self):
        self.assertEqual(self.found("feat"), "")

    def test_planted_gaps_are_refused(self):
        for name, old, new, wanted in (
            (SPEC, "WL-C1", "the Developer said so", "FEAT-901.FR-001: has no requirement number"),
            (SPEC, "clear (FR-001)", "clear", "FEAT-901.XC-1: has no requirement number"),
            (TESTS, "_TC1_", "_", "this test names no test case number"),
            (TESTS, "_TC1_", "_TC7_", "names TC-7, which is not in the spec"),
            (TESTS, "_TC1_", "_TC7_", "FEAT-901.TC-1: no test in the code"),
            (tracking.MATRIX, TESTS, "—", "is missing in the column Test file"),
            (tracking.MATRIX, "WL-C1,—\n", "", "WL-C1>matrix"),
            (tracking.RTM, "WL-C1", "WL-C2", "WL-C1>rtm"),
            (tracking.RTM, "one", "two", "WL-C1>text"),
            (tracking.PRD, '"id": "TC-WL-C1"', '"id": "TC-WL-C9"', "WL-C1>case"),
        ):
            with self.subTest(wanted):
                before = (self.root / name).read_text(encoding="utf-8")
                self.change(name, old, new)
                self.assertIn(wanted, self.found())
                self.write(name, before)

    def test_a_link_line_counts_and_its_numbers_must_exist(self):
        self.change(SPEC, "WL-C1", "the Developer")
        self.change(SPEC, "| FEAT-901.FR-001", "**Product requirements** (PRD): FR-001 WL-C1.\n\n| FEAT-901.FR-001")
        self.assertEqual(self.found(), "")
        self.change(SPEC, "FR-001 WL-C1.", "FR-001 WL-C5.")
        self.assertIn("names WL-C5, which is not in the traceability matrix", self.found())

    def test_a_dart_test_needs_its_number(self):
        self.write("apps/frontend/test/feat901_test.dart", "testWidgets(\n  'FEAT-901 shows', (t) async {});\n")
        self.assertIn("feat901_test.dart::FEAT-901 shows: this test names no test case number", self.found())

    def test_new_code_brings_its_spec_and_test(self):
        start = self.git("rev-parse", "HEAD")
        self.write("apps/backend/src/a.py", "A = 1\n")
        self.commit("feat(watchlist): FEAT-901 one more thing")
        found = self.found(start)
        self.assertIn("does not change docs/specs/FEAT-901.md", found)
        self.assertIn("changes the app and no test", found)

    def test_code_with_its_spec_and_test_passes(self):
        start = self.git("rev-parse", "HEAD")
        self.write("apps/backend/src/a.py", "A = 1\n")
        self.change(SPEC, "looks up", "finds")
        self.change(TESTS, "pass", "assert True")
        self.commit("feat(watchlist): FEAT-901 one more thing")
        self.assertEqual(self.found(start), "")

    def test_the_list_of_known_gaps_only_gets_shorter(self):
        start = self.git("rev-parse", "HEAD")
        self.change(TESTS, "_TC1_", "_")
        gaps = [f"{TESTS}::test_FEAT901_AC1_found", "FEAT-901.TC-1"]
        self.accept(gaps)
        self.assertEqual(self.found(), "")
        self.assertIn("may only get shorter", self.found(start))
        self.change(TESTS, "AC1_found", "AC1_TC1_found")
        self.assertIn("the gap is closed, take it out", self.found())


if __name__ == "__main__":
    unittest.main()
