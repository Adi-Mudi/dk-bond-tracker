import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "config" / "scripts"))
import check_tracking as tracking

SPEC = "docs/specs/FEAT-901.json"
TESTS = "apps/backend/tests/test_feat901_lookup.py"
FILES = {
    SPEC: "| FEAT-901.FR-001 | The app looks up. | Must | WL-C1 | AC-1 |\n"
    "| FEAT-901.XC-1 | clear (FR-001) | Given a, when b, then c. |\n"
    "| FEAT-901.XC-2 | privacy | none — no personal data |\n"
    "| FEAT-901.TC-1 | AC-1 | positive | automated |\n"
    "| FEAT-901.TC-2 | XC-1 | positive | manual only |\n",
    TESTS: "def test_FEAT901_AC1_TC1_found():\n    pass\n",
    tracking.MATRIX: f"ID,Test file\nFEAT-901,{TESTS}\nWL-C1,—\n",
    tracking.INVENTORY: "Feature ID,Feature Name,Status\nFEAT-901,Lookup,Draft\n",
    tracking.PRD: json.dumps({
        "requirements": [{"id": "WL-C1", "text": "one"}],
        "test_cases": [{"id": "TC-WL-C1"}],
        "test_bindings": [{"requirement_id": "WL-C1", "test_case_id": "TC-WL-C1"}],
    }),
    tracking.RTM: json.dumps({"rows": [{"requirement_id": "WL-C1", "requirement_text": "one", "test_case_id": "TC-WL-C1"}]}),
}


class Tracking(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q", "-b", "feat")
        for name, text in FILES.items():
            self.write(name, text)
        self.write(tracking.BASELINE, json.dumps({"since": "HEAD", "accepted": [], "begun": ["FEAT-901"]}))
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

    def accept(self, keys, begun=("FEAT-901", "FEAT-902")):
        self.write(tracking.BASELINE, json.dumps({"since": self.first, "accepted": keys, "begun": list(begun)}))

    def lock_base(self, areas=tracking.AREAS, state="Frozen", requirements="Frozen", foundation="Frozen"):
        named = [{"area": one, "lock_state": state if one == "Contract" else "Frozen"} for one in areas]
        self.write(tracking.GATE, json.dumps({"areas": named, "requirements_lock_state": requirements}))
        self.write(tracking.FOUNDATION, json.dumps({"lock_state": foundation}))

    def new_feature(self, status="Approved"):
        """FEAT-903 is planned on its branch; its first code is still to come."""
        self.accept([])
        if status:
            self.write("docs/specs/FEAT-903.json", f"| Status | {status} |\n")
        self.commit("docs: FEAT-903 its plan")
        return self.git("rev-parse", "HEAD")

    def code_of(self, fid, kind="feat", name="b"):
        self.write(f"apps/backend/src/{name}.py", f"{kind}\n")
        self.commit(f"{kind}(watchlist): {fid} code")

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

    def test_a_number_used_twice_is_refused(self):
        for name, old, new, wanted in (
            (tracking.INVENTORY, "FEAT-901,Lookup,Draft\n", "FEAT-901,Lookup,Draft\nFEAT-901,Other,Draft\n", "FEAT-901: stands 2 times in the feature inventory"),
            (tracking.MATRIX, "WL-C1,—\n", "WL-C1,—\nWL-C1,x\n", "WL-C1: stands 2 times in the traceability matrix"),
            (tracking.PRD, '{"id": "WL-C1", "text": "one"}', '{"id": "WL-C1", "text": "one"}, {"id": "WL-C1", "text": "far"}', "WL-C1: stands 2 times in the PRD"),
            (tracking.RTM, '"rows": [', '"rows": [{"requirement_id": "WL-C1", "requirement_text": "one", "test_case_id": "T"}, ', "WL-C1: stands 2 times in the RTM"),
            (SPEC, "| FEAT-901.TC-2 |", "| FEAT-901.TC-1 |", "FEAT-901.TC-1: stands 2 times in FEAT-901.json"),
        ):
            with self.subTest(wanted):
                before = (self.root / name).read_text(encoding="utf-8")
                self.change(name, old, new)
                self.assertIn(wanted, self.found())
                self.write(name, before)

    def test_a_criterion_of_the_numbered_list_used_twice_is_refused(self):
        self.write(SPEC, FILES[SPEC] + "1. **FEAT-901.AC-1** Given a.\n2. **FEAT-901.AC-1** Given b.\n")
        self.assertIn("FEAT-901.AC-1: stands 2 times", self.found("feat"))

    def test_a_comment_is_no_test(self):
        self.change(SPEC, "positive | manual only", "positive | automated")
        self.write(TESTS, FILES[TESTS] + "# FEAT-901 TC-2 comes later\n")
        self.assertIn("FEAT-901.TC-2", self.found("feat"))
        self.write(TESTS, FILES[TESTS] + "x = 1  # FEAT-901 TC-2 comes later\n")
        self.assertIn("FEAT-901.TC-2", self.found("feat"))

    def test_new_code_under_another_name_brings_its_test(self):
        self.git("checkout", "-q", "-b", "work")
        self.write("apps/backend/src/new.py", "x = 1\n")
        self.commit("refactor(sync): FEAT-901 new file")
        self.assertIn("changes the app and no test", self.found("feat"))

    def test_the_same_words_under_two_numbers_are_refused(self):
        self.change(tracking.INVENTORY, "FEAT-901,Lookup,Draft\n", "FEAT-901,Lookup,Draft\nFEAT-902,LOOKUP,Draft\n")
        self.assertIn("FEAT-901=FEAT-902: two features have the same name", self.found())
        text = "The form SHALL show the rating of the bond"
        self.change(tracking.PRD, '"text": "one"}', f'"text": "{text}."}}, {{"id": "WL-C2", "text": "{text}"}}')
        self.assertIn("WL-C1=WL-C2: two requirements say almost the same", self.found())
        self.change(tracking.PRD, '"id": "WL-C2",', '"id": "WL-C2", "same_as": ["WL-C1"],')
        self.assertNotIn("WL-C1=WL-C2", self.found())

    def test_an_old_double_is_due_when_its_feature_is_built(self):
        names = "FEAT-901,Lookup,Draft\n"
        self.change(tracking.INVENTORY, names, names + "FEAT-902,Lookup,Draft\nFEAT-903,Bar,Draft\nFEAT-904,Bar,Draft\n")
        self.accept(["FEAT-901=FEAT-902", "FEAT-903=FEAT-904"])
        found = self.found()
        self.assertIn("FEAT-901=FEAT-902: FEAT-901 is being built", found)
        self.assertNotIn("FEAT-903", found)

    def test_an_old_double_requirement_is_due_when_a_spec_names_it(self):
        text = "The form SHALL show the rating of the bond"
        self.change(tracking.PRD, '"text": "one"}', f'"text": "{text}."}}, {{"id": "WL-C2", "text": "{text}"}}')
        self.accept(["WL-C1=WL-C2"])
        self.assertIn("WL-C1=WL-C2: FEAT-901 is being built", self.found())

    def test_a_number_never_goes_away(self):
        start = self.git("rev-parse", "HEAD")
        self.change(tracking.PRD, '"id": "WL-C1"', '"id": "WL-C3"')
        self.assertIn("WL-C1: was taken out of the PRD", self.found(start))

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
        self.assertIn("does not change docs/specs/FEAT-901.json", found)
        self.assertIn("changes the app and no test", found)

    def small_feature(self, *files):
        self.write(tracking.INVENTORY, "Feature ID,Feature Name,Status,Size\nFEAT-902,Ledger first,Draft,S\n")
        start = self.commit("docs: a small feature")
        self.write("apps/frontend/test/feat902_test.dart", "test('FEAT-902 TC-1: opens', () {});\n")
        for name in ("apps/frontend/lib/a.dart", *files):
            self.write(name, "x\n")
        return start

    def test_a_small_feature_has_its_row_and_no_spec(self):
        start = self.small_feature()
        self.change(tracking.MATRIX, "WL-C1,", "FEAT-902,apps/frontend/test/feat902_test.dart\nWL-C1,")
        self.commit("feat(watchlist): FEAT-902 the ledger opens first")
        self.assertEqual(self.found(start), "")

    def test_a_small_feature_without_its_row_is_refused(self):
        start = self.small_feature()
        self.commit("feat(watchlist): FEAT-902 the ledger opens first")
        self.assertIn("FEAT-902 has size S: its criterion belongs in its row", self.found(start))

    def test_a_contract_or_database_change_is_never_small(self):
        for name in ("contracts/openapi.yaml", "contracts/schemas/a.json", "db/on-device/2.sql"):
            for new in (True, False):
                found = tracking.record_gap("FEAT-902", [name, tracking.MATRIX], {"FEAT-902"}, new)
                self.assertIn("give it size M or L", found)
        self.assertEqual(tracking.record_gap("FEAT-901", ["contracts/openapi.yaml"], {"FEAT-902"}, False), "")
        start = self.small_feature("db/on-device/2.sql")
        self.commit("feat(watchlist): FEAT-902 the ledger opens first")
        self.assertIn("give it size M or L and a spec", self.found(start))

    def test_a_commit_of_only_a_contract_file_is_looked_at(self):
        start = self.small_feature()
        self.change(tracking.MATRIX, "WL-C1,", "FEAT-902,apps/frontend/test/feat902_test.dart\nWL-C1,")
        self.commit("feat(watchlist): FEAT-902 the ledger opens first")
        for kind in ("feat", "fix"):
            for name in ("contracts/schemas/a.json", "contracts/shared-conventions.json"):
                before = self.git("rev-parse", "HEAD")
                self.write(name, f"{kind}\n")
                self.commit(f"{kind}(watchlist): FEAT-902 one more field")
                self.assertIn("give it size M or L and a spec", self.found(before))
        self.assertIn("changes the app and no test", self.found(start))
        before = self.git("rev-parse", "HEAD")
        self.write("contracts/locks/a.json", "x\n")
        self.commit("fix(tools): a lock record")
        self.assertEqual(self.found(before), "")

    def test_a_repair_of_a_tool_or_the_android_part_brings_its_test(self):
        for name in ("config/scripts/a.py", "apps/frontend/android/app/build.gradle.kts"):
            before = self.git("rev-parse", "HEAD")
            self.write(name, "x\n")
            self.commit("fix(tools): a hole")
            self.assertIn("changes no test", self.found(before))
            before = self.git("rev-parse", "HEAD")
            self.write(name, "y\n")
            self.write("tests/integration/test_a.py", f"# {name}\n")
            self.commit("fix(tools): another hole")
            self.assertEqual(self.found(before), "")

    def test_only_a_repair_that_the_developer_named_needs_no_test(self):
        before = self.git("rev-parse", "HEAD")
        self.write("config/scripts/a.py", "x\n")
        self.commit("fix(tools): a hole")
        named = self.git("rev-parse", "HEAD").strip()
        for checks, wanted in ((["app"], True), (["tracking"], False)):
            self.write(tracking.EXCUSED, json.dumps({"commits": [{"commit": named, "checks": checks}]}))
            self.commit("docs: name it")
            self.assertEqual("changes no test" in self.found(before), wanted)
        self.write("config/scripts/a.py", "y\n")
        self.commit("fix(tools): the next hole")
        self.assertIn("changes no test", self.found(before))

    def test_a_commit_that_changes_the_app_names_its_feature(self):
        start = self.git("rev-parse", "HEAD")
        for kind in ("feat", "fix", "refactor"):
            self.write(f"apps/backend/src/{kind}.py", "A = 1\n")
            self.write(f"apps/backend/tests/test_{kind}.py", "A = 1\n")
            self.commit(f"{kind}(watchlist): one more thing")
        self.assertEqual(self.found(start).count("names no feature number"), 3)

    def test_code_with_its_spec_and_test_passes(self):
        start = self.git("rev-parse", "HEAD")
        self.write("apps/backend/src/a.py", "A = 1\n")
        self.change(SPEC, "looks up", "finds")
        self.change(TESTS, "pass", "assert True")
        self.commit("feat(watchlist): FEAT-901 one more thing")
        self.assertEqual(self.found(start), "")

    def test_the_first_code_waits_for_a_locked_base(self):
        for planted, wanted in (
            ({"state": "Draft"}, "the design area Contract is not locked"),
            ({"areas": tracking.AREAS[1:]}, f"the design area {tracking.AREAS[0]} is not locked"),
            ({"requirements": "Draft"}, "the requirements are not locked"),
            ({"foundation": "Draft"}, "the foundation is not locked"),
            ({"foundation": None}, "the foundation is not locked"),
        ):
            with self.subTest(wanted):
                self.lock_base(**planted)
                start = self.new_feature()
                self.code_of("FEAT-903")
                found = self.found(start)
                self.assertIn("FEAT-903 starts too early", found)
                self.assertIn(wanted, found)
                self.git("reset", "-q", "--hard", start)

    def test_the_first_code_waits_for_an_approved_spec(self):
        self.lock_base()
        for status in ("", "Draft", "In review", "Approved later"):
            with self.subTest(status):
                start = self.new_feature(status)
                self.write("docs/specs/FEAT-903.json", "| Status | Approved |\n")
                self.code_of("FEAT-903")
                found = self.found(start)
                self.assertIn("docs/specs/FEAT-903.json is not approved", found)
                self.assertNotIn("not locked", found)
                self.git("reset", "-q", "--hard", self.first)
                self.lock_base()

    def test_a_locked_base_and_an_approved_spec_open_the_way(self):
        self.lock_base()
        start = self.new_feature()
        self.code_of("FEAT-903")
        self.assertNotIn("too early", self.found(start))

    def test_a_feature_that_has_begun_goes_on(self):
        self.lock_base(state="Draft")
        start = self.new_feature("")
        self.code_of("FEAT-901", "fix")
        self.assertNotIn("too early", self.found(start))
        self.code_of("FEAT-903")
        self.assertIn("FEAT-903 starts too early", self.found(start))
        landed = self.git("rev-parse", "HEAD")
        self.code_of("FEAT-903", "fix", "c")
        self.assertNotIn("too early", self.found(landed))

    def test_the_code_may_not_hide_behind_another_kind_of_commit(self):
        self.lock_base(state="Draft")
        start = self.new_feature()
        self.code_of("FEAT-903", "refactor")
        self.assertIn("FEAT-903 starts too early", self.found(start))

    def test_the_list_of_begun_features_only_gets_shorter(self):
        start = self.git("rev-parse", "HEAD")
        self.accept([], ("FEAT-901",))
        self.assertEqual(self.found(start), "")
        self.accept([], ("FEAT-901", "FEAT-902", "FEAT-903"))
        self.assertIn("FEAT-903: the list of begun features may only get shorter", self.found(start))

    def test_a_feature_that_is_not_started_is_no_begun_one(self):
        self.write(tracking.ORDER, json.dumps({"features": [{"feature": "FEAT-902", "status": "not started"}]}))
        self.assertIn("FEAT-902: stands in the list of begun features, but docs/build/feature-order.json says it is not started", self.found())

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
