import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "records"))
import record_text as rt  # noqa: E402 - the folder stands in the path only now

CHECK = os.path.join(ROOT, "tools", "build-plan", "check_feature_checklists.py")
RECORD = "docs/build/features/FEAT-009/contract-build.json"


def drop_row(d):
    d["items"].pop()


def cut_reason(d):
    next(r for r in d["items"] if r["status"] == "partial")["note"] = ""


def bad_status(d):
    d["items"][0]["status"] = "done"


def lost_evidence(d):
    d["items"][0]["evidence"] = ["docs/build/no-such-file.json"]


def wrong_counts(d):
    d["counts"]["pass"] += 1


def no_subtabs(d):
    d["subtabs"] = []


def empty_pass_note(d):
    next(r for r in d["items"] if r["status"] == "pass")["note"] = " "


def pending_without_closer(d):
    next(r for r in d["items"] if r["status"] == "pending")["note"] = "a later step will close this"


def bad_section(d):
    d["items"][0]["evidence"] = ["contracts/shared-conventions.json#no-such-section"]


def wrong_checklist(d):
    d["checklist"] = "tools/workshop-kit/checklists/06_implementation/08_db-build.json"


def better_answer(d):
    r = next(r for r in d["items"] if r["status"] == "partial")
    r["status"] = "pass"
    d["counts"]["partial"] -= 1
    d["counts"]["pass"] += 1


def empty_adapted(d):
    next(r for r in d["items"] if r["status"] == "partial")["note"] = "adapted: "


def no_kit(d):
    del d["kit"]


class FeatureChecklistCheck(unittest.TestCase):
    def run_on(self, change, feature="FEAT-009", lists=None):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            for part in ("tools/workshop-kit/checklists/06_implementation", "docs/build/features"):
                shutil.copytree(os.path.join(ROOT, part), os.path.join(tmp, part))
            records = [os.path.join(dp, n) for dp, _, ns in os.walk(os.path.join(ROOT, "docs/build/features")) for n in ns]
            for f in {e.split("#")[0] for rec in records for r in json.load(open(rec, encoding="utf-8"))["items"] for e in r["evidence"]}:
                src, dst = os.path.join(ROOT, f), os.path.join(tmp, f)
                if os.path.exists(dst):
                    continue
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, dst)
            for name in ("docs/build/feature-order.json", "docs/planning/feature-inventory.json"):
                os.makedirs(os.path.dirname(os.path.join(tmp, name)), exist_ok=True)
                shutil.copy(os.path.join(ROOT, name), os.path.join(tmp, name))
            if lists:
                lists(tmp)
            if change:
                p = os.path.join(tmp, RECORD)
                d = json.load(open(p, encoding="utf-8"))
                change(d)
                if feature != "FEAT-009":
                    d.update(feature=feature, id=f"{feature}-contract-build")
                    p = p.replace("FEAT-009", feature)
                    os.makedirs(os.path.dirname(p))
                json.dump(d, open(p, "w", encoding="utf-8"))
            return subprocess.run([sys.executable, CHECK, "--root", tmp], capture_output=True, text=True)

    def test_real_records_pass(self):
        out = subprocess.run([sys.executable, CHECK], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout)

    def test_clean_copy_passes(self):
        out = self.run_on(None)
        self.assertEqual(out.returncode, 0, out.stdout)

    def test_planted_mistakes_fail(self):
        plants = {drop_row: "the rows of a finished feature changed", no_kit: "a finished record names its kit",
                  better_answer: "the rows of a finished feature changed", empty_adapted: "does not name the step", cut_reason: "without a reason", bad_status: "unknown status",
                  lost_evidence: "does not exist", wrong_counts: "counts are", wrong_checklist: "do not match",
                  no_subtabs: "no subtabs named", empty_pass_note: "pass without a reason",
                  pending_without_closer: "does not name the step", bad_section: "has no 'no-such-section'"}
        for change, message in plants.items():
            with self.subTest(change.__name__):
                out = self.run_on(change)
                self.assertEqual(out.returncode, 1)
                self.assertIn(message, out.stdout)

    def test_build_readme_names_our_checklists(self):
        with open(os.path.join(ROOT, "docs", "build", "README.md"), encoding="utf-8") as f:
            _, own = f.read().split("## This project's own checklists")
        self.assertIn("## For auditors", own)
        paths = re.findall(r"`(?:python3 -B )?((?:docs|design|tools)/[^`]+)`", own)
        self.assertGreaterEqual(len(paths), 10)
        for path in paths:
            self.assertTrue(os.path.exists(os.path.join(ROOT, path)), path)

    def test_a_done_feature_has_all_records(self):
        def done(size):
            def change(tmp):
                p = os.path.join(tmp, "docs/build/feature-order.json")
                d = json.load(open(p, encoding="utf-8"))
                next(x for x in d["features"] if x["feature"] == "FEAT-010")["status"] = "done"
                json.dump(d, open(p, "w", encoding="utf-8"))
                p = os.path.join(tmp, "docs/planning/feature-inventory.json")
                book = rt.load(p)
                number, wanted = book["columns"].index("Feature ID"), book["columns"].index("Size")
                next(r for r in book["rows"] if r[number] == "FEAT-010")[wanted] = size
                with open(p, "w", encoding="utf-8") as f:
                    f.write(rt.dump(book))
            return change
        out = self.run_on(None, lists=done("M"))
        self.assertEqual(out.returncode, 1)
        self.assertEqual(out.stdout.count("missing, but the feature is done"), 7, out.stdout + out.stderr)
        self.assertEqual(self.run_on(None, lists=done("S")).returncode, 0)

    def test_a_new_feature_uses_the_new_kit(self):
        out = self.run_on(lambda d: None, "FEAT-010")
        self.assertEqual(out.returncode, 1)
        self.assertIn("may stay on an old kit", out.stdout)
        out = self.run_on(no_kit, "FEAT-010")
        self.assertEqual(out.returncode, 1)
        self.assertIn("rows are not the points", out.stdout)


if __name__ == "__main__":
    unittest.main()
