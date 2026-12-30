import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from shutil import copy, copytree

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "tools/build-plan/kit_audit.py"
HOME = "docs/reviews/kit-audit"
FIRST = "01-02-01-app-architecture.json"
WORDS = "The app has three parts: front end, engine, database."
DECISION = "Decision: there is no web app, only Android."


class KitAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        cls.tmp = Path(cls.folder.name).resolve()
        copytree(ROOT / "tools/workshop-kit", cls.tmp / "tools/workshop-kit")
        (cls.tmp / "docs/build").mkdir(parents=True)
        copy(ROOT / "docs/build/feature-order.json", cls.tmp / "docs/build/feature-order.json")
        (cls.tmp / "docs/adr").mkdir()
        (cls.tmp / "docs/adr/0001-parts.json").write_text(f"{DECISION}\n", encoding="utf-8")
        (cls.tmp / "design.md").write_text(f"first line\n{WORDS}\n", encoding="utf-8")
        (cls.tmp / "docs/build/step1-gate.json").write_text(f"{WORDS}\n", encoding="utf-8")
        cls.git("init", "--quiet")
        cls.commit("start")
        features = json.loads((cls.tmp / "docs/build/feature-order.json").read_text("utf-8"))["features"]
        states = {f["feature"]: f["status"] for f in features}
        cls.done = next(k for k, v in states.items() if v == "done")
        cls.waiting = next(k for k, v in states.items() if v == "not started")
        cls.must("write")
        cls.must("questions", "01", "4", "ask")
        for file in sorted((cls.tmp / "ask").glob("*.json")):
            cls.fill(file)
            cls.must("part", str(file))
            cls.must("take", str(file))
        cls.commit("answers")
        cls.saved = {p.name: p.read_bytes() for p in (cls.tmp / HOME).iterdir()}

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def setUp(self):
        self.restore()

    def restore(self):
        home = self.tmp / HOME
        for path in home.iterdir():
            if path.name not in self.saved:
                path.unlink()
        for name, data in self.saved.items():
            (home / name).write_bytes(data)
        (self.tmp / "design.md").write_text(f"first line\n{WORDS}\n", encoding="utf-8")

    @classmethod
    def git(cls, *args):
        who = ("-c", "user.name=test", "-c", "user.email=test@example.org")
        subprocess.run(["git", "-C", str(cls.tmp), *who, *args], check=True, capture_output=True)

    @classmethod
    def commit(cls, message):
        cls.git("add", "--all")
        cls.git("commit", "--quiet", "--no-gpg-sign", "-m", message)

    @classmethod
    def run_it(cls, *args):
        command = [sys.executable, "-B", str(PROGRAM), "--root", str(cls.tmp), *args]
        return subprocess.run(command, capture_output=True, text=True, cwd=cls.tmp, check=False)

    @classmethod
    def must(cls, *args):
        out = cls.run_it(*args)
        if out.returncode:
            raise AssertionError(f"{args}: {out.stdout}{out.stderr}")
        return out.stdout

    @classmethod
    def fill(cls, file):
        part = json.loads(file.read_text("utf-8"))
        for rows in part["answers"].values():
            for number, row in enumerate(rows):
                row.update({"status": "pass", "proof": [f"design.md:2 | {WORDS}"], "why": "the design names the parts"})
                if number == 1:
                    proof = [f"docs/adr/0001-parts.json:1 | {DECISION}"]
                    row.update({"status": "n/a", "reason": "no-web-app", "proof": proof})
                if number == 2:
                    row.update({"status": "n/a", "reason": f"later: {cls.waiting}"})
        file.write_text(json.dumps(part), encoding="utf-8")

    def record(self, name=FIRST):
        return json.loads((self.tmp / HOME / name).read_text("utf-8"))

    def change(self, edit, name=FIRST):
        record = self.record(name)
        edit(record["answers"])
        (self.tmp / HOME / name).write_text(json.dumps(record), encoding="utf-8")

    def fails(self, words, *args):
        out = self.run_it(*(args or ("check",)))
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn(words, out.stdout)

    def one_part(self, row):
        file = self.tmp / "part.json"
        part = {"by": "new one", "second": False, "answers": {"01-02-01": [{"id": "1.1", **row}]}}
        file.write_text(json.dumps(part), encoding="utf-8")
        return str(file)

    def test_good_answers_pass(self):
        self.assertIn("358 subtabs, 19179 points, 0 problems", self.must("check"))

    def test_the_parts_hold_every_point_once(self):
        parts = [json.loads(p.read_text("utf-8")) for p in sorted((self.tmp / "ask").glob("*.json"))]
        self.assertEqual(len(parts), 4)
        points = [(key, r["id"]) for p in parts for key, rows in p["answers"].items() for r in rows]
        self.assertEqual((len(points), len(set(points))), (193, 193))

    def test_planted_mistakes_in_a_row_fail(self):
        first = self.record()["answers"][0]["by"]
        plants = {
            "without a proof": {"proof": []},
            "why is empty": {"why": " "},
            "by is empty": {"by": ""},
            "unknown status": {"status": "partial"},
            "unknown field note": {"note": "x"},
            "does not hold the words": {"proof": [f"design.md:1 | {WORDS}"]},
            "does not exist": {"proof": [f"nowhere.md:2 | {WORDS}"]},
            "old record or the kit": {"proof": [f"docs/build/step1-gate.json:1 | {WORDS}"]},
            "a proof has the form": {"proof": ["design.md, line 2"]},
            "copy at least 8": {"proof": ["design.md:2 | The app"]},
            "a list of at most 3": {"proof": [f"design.md:2 | {WORDS}"] * 4},
            "longer than 300": {"why": "a" * 300},
            "not a real day": {"date": "2026-13-01"},
            "not a day of this audit": {"date": "2025-01-01"},
            "no full commit number": {"commit": "abc"},
            "is not in Git": {"commit": "0" * 40},
            "only n/a has a reason": {"reason": "one-person"},
            "the reason of n/a is one of": {"status": "n/a", "reason": "does not fit"},
            "own-decision needs a proof": {"status": "n/a", "reason": "own-decision"},
            "is no feature of": {"status": "n/a", "reason": "later: FEAT-999"},
            f"{self.done} is done": {"status": "n/a", "reason": f"later: {self.done}"},
            "the second reader is the one": {"second": {"by": first, "date": "2026-12-30", "agrees": True}},
            "gives no reason": {"second": {"by": "another", "date": "2026-12-30", "agrees": False}},
            "another auditor than before": {"before": [{"status": "fail", "by": first}]},
        }
        for words, new in plants.items():
            with self.subTest(words):
                self.restore()
                self.change(lambda rows, new=new: rows[0].update(new))
                self.fails(words)

    def test_planted_mistakes_in_a_file_fail(self):
        home = self.tmp / HOME
        old_kit = json.dumps({**self.record(), "kit": "2.5.806"})
        plants = {
            "the ids are not those of the kit": lambda: self.change(lambda rows: rows.pop()),
            "each once and in order": lambda: self.change(lambda rows: rows.append(dict(rows[0]))),
            "missing": lambda: (home / FIRST).unlink(),
            "no subtab of the kit has this file": lambda: (home / "01-09-09-ours.json").write_text("{}", encoding="utf-8"),
            "is no JSON": lambda: (home / FIRST).write_text("{", encoding="utf-8"),
            "progress.html is old": lambda: (home / "progress.html").write_text("0 open", encoding="utf-8"),
            "kit is '2.5.806'": lambda: (home / FIRST).write_text(old_kit, encoding="utf-8"),
        }
        for words, plant in plants.items():
            with self.subTest(words):
                self.restore()
                plant()
                self.fails(words)

    def test_a_part_with_a_mistake_is_not_taken(self):
        self.must("reopen", FIRST, "1.1")
        before = (self.tmp / HOME / FIRST).read_bytes()
        file = self.one_part({"status": "pass", "proof": [], "why": "sure"})
        self.fails("without a proof", "part", file)
        self.fails("NOT taken", "take", file)
        self.assertEqual((self.tmp / HOME / FIRST).read_bytes(), before)

    def test_an_answer_is_never_overwritten(self):
        file = self.one_part({"status": "fail", "why": "it is not there"})
        self.fails("has an answer already", "take", file)

    def test_lost_words_open_the_point_again(self):
        (self.tmp / "design.md").write_text("first line\nsomething else\n", encoding="utf-8")
        self.fails("no longer holds the words")
        self.must("lost")
        row = self.record()["answers"][0]
        self.assertEqual((row["status"], row["before"][0]["status"]), ("open", "pass"))
        self.must("check")

    def test_the_second_reading(self):
        folder = self.tmp / "second"
        self.must("second", "01", "2", str(folder))
        files = sorted(folder.glob("*.json"))
        parts = [json.loads(f.read_text("utf-8")) for f in files]
        asked = {r["id"] for p in parts for r in p["answers"].get("01-02-01", [])}
        self.assertLessEqual({"1.1", "1.2", "1.3"}, asked)
        self.assertLess(len(asked), 52)
        for file, part in zip(files, parts, strict=True):
            for key, rows in part["answers"].items():
                for row in rows:
                    row["agrees"] = (key, row["id"]) != ("01-02-01", "1.1")
                    row["why"] = "" if row["agrees"] else "the line says something else"
            file.write_text(json.dumps(part), encoding="utf-8")
        self.must("take", *map(str, files))
        self.must("check")
        page = (self.tmp / HOME / "progress.html").read_text("utf-8")
        self.assertIn("<td>1 Overview</td><td>2 of 3</td>", page)
        again = self.tmp / "again"
        self.must("second", "01", "1", str(again))
        rest = json.loads(next(again.glob("*.json")).read_text("utf-8"))["answers"]["01-02-01"]
        self.assertEqual(len(rest) + len(asked), 52)

    def test_a_fail_needs_an_issue_after_the_second_reading(self):
        def all_read(rows):
            rows[0].update({"status": "fail", "proof": []})
            for row in rows:
                row["second"] = {"by": "another", "date": "2026-12-30", "agrees": True}

        self.change(all_read)
        self.fails("a fail names its issue")


if __name__ == "__main__":
    unittest.main()
