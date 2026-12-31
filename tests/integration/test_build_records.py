"""The build record checker must catch planted mistakes (first set: review round 3 of implementation step 1)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "records"))
import record_text as rt  # noqa: E402 - the folder stands in the path only now

CHECK = os.path.join(ROOT, "tools", "build-plan", "check_build_records.py")
PLAN, GATE = "docs/build/build-plan.json", "docs/build/step1-gate.json"
STATUS, ORDER, SPIKE = "docs/build/step1-checklist-status.json", "docs/build/feature-order.json", "docs/stack/engine-spike.json"


def put(*path):
    """put("risks", 0, "score", 19) returns a change that sets data["risks"][0]["score"] = 19."""
    def change(d):
        for k in path[:-2]:
            d = d[k]
        d[path[-2]] = path[-1]
    return change


def swap(d):
    f = d["features"]
    i = next(n for n, x in enumerate(f) if not x["group"].startswith("MVP"))
    f[i - 1], f[i] = f[i], f[i - 1]
    f[i - 1]["seq"], f[i]["seq"] = i, i + 1


def drop_row(d):
    d["items"].pop()


def cut_reason(d):
    next(r for r in d["items"] if r["status"] == "partial")["note"] = ""


def disagree(d):
    r = next(r for r in d["items"] if r["title"] == "IMPLEMENTATION PLAN APPROVED")
    r.update(status="partial" if r["status"] != "partial" else "pass", note="planted")


def early_go(d):
    d["checkpoints"][3]["status"] = "pending"
    d["decision"] = "go"


def plan_signed_early(d):
    d["checkpoints"][4]["status"] = "pass"
    d["auditors"]["AGY"] = "pending"


def decided_early(d):
    for c in d["checkpoints"]:
        c["status"] = "pass"
    d.update(decision="go", auditors={"AGY": "PASS", "OpenCode": "Pending"})


def signed_no_date(d):
    d["signatures"][0].update(status="signed", date=None)


MISTAKES = [
    ("wrong score", PLAN, put("risks", 0, "score", 19), "is not"),
    ("likelihood out of range", PLAN, lambda d: d["risks"][0].update(likelihood=0, impact=99, score=0), "from 1 to 5"),
    ("no owner", PLAN, put("risks", 0, "owner", ""), "no owner"),
    ("date TBD", PLAN, put("conditions", 0, "due", "TBD"), "no due"),
    ("date in words", PLAN, put("conditions", 0, "due", "next week"), "not a date"),
    ("milestone without a date", PLAN, put("milestones", 0, "due", None), "no date"),
    ("signed without a date", PLAN, signed_no_date, "needs a date"),
    ("blank id", PLAN, put("sections", 0, "items", 0, "id", "   "), "empty id"),
    ("same id twice", PLAN, put("risks", 1, "id", "R-BUILD-01"), "used twice"),
    ("tab without RACI", PLAN, lambda d: d["raci"].pop(), "raci"),
    ("same id twice in the engine trial", SPIKE, put("sections", 1, "id", "S01"), "used twice"),
    ("dead section link", STATUS, put("items", 0, "evidence", [PLAN + "#S99"]), "has no"),
    ("empty link end", STATUS, put("items", 0, "evidence", [PLAN + "#"]), "has no"),
    ("link to a plain field", STATUS, put("items", 0, "evidence", [PLAN + "#id"]), "has no"),
    ("dead file link", STATUS, put("items", 0, "evidence", ["docs/build/none.json"]), "does not exist"),
    ("point lost", STATUS, drop_row, "are not the points"),
    ("partial without a reason", STATUS, cut_reason, "without a reason"),
    ("list and gate disagree", STATUS, disagree, "but the gate says"),
    ("dead link in the gate", GATE, put("conditions", [PLAN + "#none"]), "has no"),
    ("gate says partial, list does not", GATE, put("checkpoints", 3, "status", "partial"), "but the gate says"),
    ("go while a checkpoint is open", GATE, early_go, "is open"),
    ("feature lost", ORDER, put("features", 0, "feature", "FEAT-999"), "differs from the inventory"),
    ("MVP after another page", ORDER, swap, "not first"),
    ("dependency changed", ORDER, put("features", 0, "depends_on", "FEAT-001"), "depends_on differs"),
    ("feature name changed", ORDER, put("features", 0, "name", "x"), "name differs"),
    ("group is not the page", ORDER, put("features", 234, "group", "Other"), "is not its page"),
    ("no MVP parts", ORDER, put("mvp_parts", []), "not first"),
    ("wrong counts", STATUS, put("counts", "pass", 1), "counts are"),
    ("blank reason", STATUS, lambda d: next(r for r in d["items"] if r["status"] == "n/a").update(note="  "), "without a reason"),
    ("link outside the repository", STATUS, put("items", 0, "evidence", ["/etc/hosts"]), "does not exist"),
    ("link to a folder", STATUS, put("items", 0, "evidence", ["docs/build"]), "does not exist"),
    ("section of a text file", STATUS, put("items", 0, "evidence", ["AGENTS.md#x"]), "no section ids"),
    ("checkpoint removed", GATE, lambda d: d["checkpoints"].pop(), "checkpoints are not those"),
    ("no gate conditions", GATE, put("conditions", []), "no conditions list"),
    ("signed checkpoint before the signature", GATE, plan_signed_early, "before the reviewers"),
    ("checkpoint renamed", GATE, put("checkpoints", 1, "title", "OTHER"), "checkpoints are not those"),
    ("checkpoint open, list says pass", GATE, lambda d: d["checkpoints"][1].update(status="pending", note="planted"), "but the gate says"),
    ("deferred feature opened", ORDER, lambda d: next(f for f in d["features"] if f["status"] == "deferred").update(status="not started"), "do not agree"),
    ("signed while a reviewer is pending", GATE, lambda d: d["auditors"].update(AGY="pending"), "a signature is there"),
    ("decided while a reviewer is pending", GATE, decided_early, "a reviewer is pending"),
    ("unknown risk status", PLAN, put("risks", 0, "status", "banana"), "unknown status"),
    ("date and forecast", PLAN, put("milestones", 0, "date_kind", "forecast"), "not both"),
    ("unknown feature status", ORDER, put("features", 0, "status", "maybe"), "unknown status"),
]


class BuildRecords(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        for n in os.listdir(ROOT):
            if n not in ("docs", ".git"):
                os.symlink(os.path.join(ROOT, n), os.path.join(self.root, n))
        os.mkdir(os.path.join(self.root, "docs"))
        for n in os.listdir(os.path.join(ROOT, "docs")):
            a, b = os.path.join(ROOT, "docs", n), os.path.join(self.root, "docs", n)
            shutil.copytree(a, b) if n in ("build", "stack") else os.symlink(a, b)

    def check(self):
        r = subprocess.run([sys.executable, "-B", CHECK, "--root", self.root], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def test_records_are_clean(self):
        self.assertEqual(self.check(), (0, "build records: 0 problem(s)\n"))

    def test_planted_mistakes_are_caught(self):
        for name, path, change, message in MISTAKES:
            with self.subTest(name):
                p = os.path.join(self.root, path)
                with open(p, encoding="utf-8") as f:
                    before = f.read()
                d = json.loads(before)
                change(d)
                with open(p, "w", encoding="utf-8") as f:
                    f.write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
                code, out = self.check()
                with open(p, "w", encoding="utf-8") as f:
                    f.write(before)
                self.assertEqual(code, 1, out)
                self.assertIn(message, out)

    def test_broken_json_is_caught(self):
        with open(os.path.join(self.root, SPIKE), "a", encoding="utf-8") as f:
            f.write("{")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", out)

    def test_decision_recorded_while_pending_is_caught(self):
        def edit(path, change):
            p = os.path.join(self.root, path)
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            change(d)
            with open(p, "w", encoding="utf-8") as f:
                f.write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
        edit(GATE, lambda d: d.update(decision="pending"))
        edit(STATUS, lambda d: next(r for r in d["items"] if r["title"] == "DECISION RECORDED").update(status="pass"))
        self.assertIn("decision is pending", self.check()[1])

    def test_missing_last_newline_is_caught(self):
        p = os.path.join(self.root, SPIKE)
        with open(p, encoding="utf-8") as f:
            text = f.read()
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.rstrip())
        self.assertIn("no newline", self.check()[1])

    def test_dependency_circle_is_caught(self):
        planning = os.path.join(self.root, "docs", "planning")
        source = os.path.realpath(planning)
        os.unlink(planning)
        os.mkdir(planning)
        for n in os.listdir(source):
            if n != "feature-inventory.json":
                os.symlink(os.path.join(source, n), os.path.join(planning, n))
        book = rt.load(os.path.join(source, "feature-inventory.json"))
        number, needs = book["columns"].index("Feature ID"), book["columns"].index("Depends On")
        first, second = book["rows"][:2]
        first[needs], second[needs] = second[number], first[number]
        with open(os.path.join(planning, "feature-inventory.json"), "w", encoding="utf-8") as f:
            f.write(rt.dump(book))
        self.assertIn("dependency circle", self.check()[1])

    def test_new_markdown_record_is_caught(self):
        for p in ("docs/build/notes.md", "docs/stack/feature-order.md"):
            open(os.path.join(self.root, p), "w").close()
        code, out = self.check()
        self.assertEqual((code, out.count("records are JSON")), (1, 2))


if __name__ == "__main__":
    unittest.main()
