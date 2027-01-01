import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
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
        cls.commit("test: the state called start")
        features = json.loads((cls.tmp / "docs/build/feature-order.json").read_text("utf-8"))["features"]
        states = {f["feature"]: f["status"] for f in features}
        cls.done = next(k for k, v in states.items() if v == "done")
        cls.waiting = next(k for k, v in states.items() if v == "not started")
        cls.must("write")
        cls.must("questions", "01", "4", "ask")
        for file in sorted((cls.tmp / "ask").glob("*.json")):
            cls.fill(file)
            cls.must("part", str(file))
            cls.must("take", "HEAD", str(file))
        cls.commit("test: the state called answers")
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

    def one_part(self, row, by="tab01-9", point="1.1"):
        file = self.tmp / "part.json"
        part = {"by": by, "answers": {"01-02-01": [{"id": point, **row}]}}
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
            "is not in this branch": {"commit": "0" * 40},
            "only n/a has a reason": {"reason": "no-web-app"},
            "the reason of n/a is one of": {"status": "n/a", "reason": "one-person"},
            "own-decision needs a proof": {"status": "n/a", "reason": "own-decision"},
            "is no feature of": {"status": "n/a", "reason": "later: FEAT-999"},
            f"{self.done} is done": {"status": "n/a", "reason": f"later: {self.done}"},
            "the second reader is the one": {"second": {"by": first, "date": "2026-12-30", "agrees": True}},
            "gives no reason": {"second": {"by": "tab01-r2-1", "date": "2026-12-30", "agrees": False}},
            "by is the name of a part": {"by": "Kimi"},
            "the first one comes from an auditor": {"by": "builder"},
            "another auditor than before": {"before": [{"status": "fail", "by": first}]},
        }
        for words, new in plants.items():
            with self.subTest(words):
                self.restore()
                self.change(lambda rows, new=new: rows[0].update(new))
                self.fails(words)

    def test_a_commit_from_before_a_rebase_fails_although_it_still_lies_in_the_store(self):
        who = ("-c", "user.name=test", "-c", "user.email=test@example.org")
        made = ["git", "-C", str(self.tmp), *who, "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "test: the state before a rebase"]
        old = subprocess.run(made, check=True, capture_output=True, text=True).stdout.strip()
        self.git("cat-file", "-e", old)
        self.change(lambda rows: rows[0].update({"commit": old}))
        self.fails(f"the commit {old[:9]} is not in this branch")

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
        self.fails("NOT taken", "take", "HEAD", file)
        self.assertEqual((self.tmp / HOME / FIRST).read_bytes(), before)

    def test_an_answer_is_never_overwritten(self):
        file = self.one_part({"status": "fail", "why": "it is not there"})
        self.fails("has an answer already", "take", "HEAD", file)
        self.fails("is no commit", "take", "nothing", file)

    def test_lost_words_open_the_point_again(self):
        (self.tmp / "design.md").write_text("first line\nsomething else\n", encoding="utf-8")
        self.fails("no longer holds the words")
        self.must("lost")
        row = self.record()["answers"][0]
        self.assertEqual((row["status"], row["before"][0]["status"]), ("open", "pass"))
        self.must("check")

    def test_a_proof_follows_a_record_into_json(self):
        old, new = self.tmp / "design.md", self.tmp / "design.json"
        words = old.read_text(encoding="utf-8")
        record = {"$schema": "tools/records/document.schema.json", "blocks": [{"text": words.rstrip("\n").split("\n")}]}
        self.addCleanup(new.unlink)
        old.unlink()
        new.write_text(json.dumps(record), encoding="utf-8")
        self.must("check")
        new.write_text(json.dumps(record).replace("three parts", "four parts"), encoding="utf-8")
        self.fails("no longer holds the words")

    def test_the_facts_of_git_are_a_proof(self):
        self.must("history")
        facts = self.tmp / HOME / "git.json"
        self.assertIn('{"folder": "docs/adr", "files": 1}', facts.read_text("utf-8"))
        self.must("reopen", FIRST, "1.1")
        number = next(n for n, one in enumerate(facts.read_text("utf-8").split("\n"), 1) if '"docs/adr"' in one)
        file = self.one_part({"status": "pass", "proof": [f'docs/reviews/kit-audit/git.json:{number} | "folder": "docs/adr"'], "why": "it is there"})
        self.must("part", file)
        self.must("check")

    def test_a_case_that_is_not_there(self):
        name, key, point = "01-01-06-adding-a-feature-later.json", "01-01-06", "4.6"
        self.must("reopen", name, point)
        file = self.tmp / "part.json"

        def answer(where, one, proof):
            row = {"id": one, "status": "n/a", "reason": "case-not-present", "proof": proof, "why": "the case is not there"}
            file.write_text(json.dumps({"by": "tab01-9", "answers": {where: [row]}}), encoding="utf-8")
            return str(file)

        self.must("part", answer(key, point, [f"design.md:2 | {WORDS}"]))
        self.fails("without a proof", "part", answer(key, point, []))
        self.fails("begins a case with when, if or where", "part", answer("01-02-01", "1.1", [f"design.md:2 | {WORDS}"]))

    row = {"topic": "Plan of a change", "today": "Free text", "after": "A fixed form", "advice": "Yes, first"}

    def words_file(self, corrected=(), tab_words=None, **change):
        said = dict.fromkeys(("title", "now", "missing", "advice", "example"), "Plain words.") | {"change": "We add a form.", "row": dict(self.row), "explain": "This is a form."} | change
        roots = json.loads((self.tmp / HOME / "roots.json").read_text("utf-8"))["roots"] if (self.tmp / HOME / "roots.json").exists() else {}
        tab = {"note": "The app looks the same.", "extra": [], "stays": "They need a second person.", "corrected": dict.fromkeys(corrected, "The first check was wrong.")} | (tab_words or {})
        file = self.tmp / "words.json"
        file.write_text(json.dumps({"tab": tab, "roots": dict.fromkeys(roots, said)}), encoding="utf-8")
        return str(file)

    def test_the_words_for_the_developer_are_simple(self):
        self.change(lambda rows: rows[0].update({"status": "fail", "proof": []}))
        self.must("root", "no-form", "There is no form", "01-02-01:1.1")
        self.fails("the words for the Developer are missing")
        for bad, wrong in {
            "words in one sentence": "word " * 16,
            "no word for this page: workflow": "The workflow changes.",
            "no word for this page: 4.6": "See 4.6 for this.",
            "no word for this page: design.md": "It is in design.md today.",
            "example is empty": "",
        }.items():
            with self.subTest(bad):
                self.fails(bad, "words", "01", self.words_file(example=wrong))
        self.fails("the row for the table needs topic, today, after, advice", "words", "01", self.words_file(row={"topic": "A plan"}))
        self.fails("explain is empty", "words", "01", self.words_file(explain=""))
        self.fails("the words of the tab are", "words", "01", self.words_file(tab_words={"stays": ""}))
        self.fails("no word for this page: workflow", "words", "01", self.words_file(row=self.row | {"today": "The workflow"}))
        self.must("words", "01", self.words_file())
        self.must("check")
        self.fails("words in one sentence", "repaired", "no-form", "word " * 16, "HEAD~1")

    def test_fails_share_a_root(self):
        self.fails("is no fail", "root", "no-form", "There is no form", "01-02-01:1.1")
        self.change(lambda rows: [row.update({"status": "fail", "proof": []}) for row in rows if row["id"] in ("1.1", "1.4")])
        self.must("root", "no-form", "There is no form", "01-02-01:1.1", "01-02-01:1.4")
        self.assertEqual([r["id"] for r in self.record()["answers"] if r.get("root") == "no-form"], ["1.1", "1.4"])
        self.must("words", "01", self.words_file())
        self.must("check")
        self.assertIn("<strong>no-form</strong> There is no form</td><td>2</td>", (self.tmp / HOME / "progress.html").read_text("utf-8"))
        self.change(lambda rows: rows[0].update({"root": "another"}))
        self.fails("one of roots.json")

    def report(self):
        return (self.tmp / HOME / "report-01.html").read_text("utf-8")

    def test_the_report_shows_only_what_the_developer_needs(self):
        self.change(lambda rows: rows[0].update({"status": "fail", "proof": [], "why": "nothing measures it"}))
        self.must("root", "no-form", "There was a plain text", "01-02-01:1.1")
        self.must("words", "01", self.words_file())
        for text in (
            "<h1>Overview: what I need from you</h1>", "<h2>1 thing to approve", "<th>Today</th>", "<th>1. Plan of a change</th>",
            '<td class="old">Free text</td><td class="new">A fixed form</td><td>Yes, first</td>', "The app looks the same.",
        ):
            self.assertIn(text, self.report())
        for text in ("<details", "nothing measures it", "1.1", "We add a form.", "This is a form.", "Approved by you", "Stays as it is"):
            self.assertNotIn(text, self.report().split("</style>")[1])
        self.assertEqual(self.report().count("<table"), 1)

        self.must("words", "01", self.words_file(row=self.row | {"advice": "Approved, in work"}))
        self.assertIn("<strong>Approved by you: 1.</strong> Being built now: Plan of a change.", self.report())
        self.assertIn("<h2>Nothing to approve", self.report())
        self.assertNotIn("<table", self.report())

        self.must("words", "01", self.words_file(leave=True))
        self.must("check")
        self.assertIn("<strong>Stays as it is: 1 points.</strong> They need a second person.", self.report())

    def test_after_the_repairs_today_becomes_before(self):
        self.change(lambda rows: rows[0].update({"status": "fail", "proof": [], "why": "nothing measures it"}))
        self.must("root", "no-form", "There was a plain text", "01-02-01:1.1")
        self.must("words", "01", self.words_file())
        self.fails("a repair needs a known root", "repaired", "no-such-root", "A form was added", "HEAD~1")
        self.fails("a repair needs a known root", "repaired", "no-form", "A form was added", "no-commit")
        self.must("repaired", "no-form", "A form was added", "HEAD~1")
        self.must("reopen", FIRST, "1.1")
        for text in ("<th>Before</th>", "<td>Done</td>", "All are made: Plan of a change."):
            self.assertIn(text, self.report())
        self.assertNotIn("<th>Today</th>", self.report())
        self.round_2()
        self.must("check")
        self.assertIn("<h2>Nothing to approve. This is changed:</h2>", self.report())
        (self.tmp / HOME / "report-01.html").write_text("old", encoding="utf-8")
        self.fails("report-01.html is old")

    def test_the_question_after_round_2_stands_alone_on_the_page(self):
        line = ["Checks", 2, "They have holes", "No holes", "Close them"]
        last = {"title": "The last repairs", "groups": [["The app", [line]]], "needs": ["Needs more", [["A store", 0, "None", "One", "A server"]]], "advice": ["Repair it.", "The rest waits."]}
        self.must("words", "01", self.words_file(tab_words={"last": last}))
        self.must("check")
        for text in ("<h1>The last repairs</h1>", '<td class="n">1</td><th>Checks</th><td class="old">They have holes</td>', '<td class="n">2</td><th>A store</th>', '<td class="p">extra</td>', "<b>0 open</b>", "<p><b>Repair it.</b> The rest waits.</p>"):
            self.assertIn(text, self.report())
        self.assertNotIn("Approved by you", self.report())
        self.change(lambda rows: rows[0].update({"status": "fail", "proof": [], "why": "nothing measures it"}))
        self.must("page")
        self.assertIn("<b>1 open</b>", self.report())
        self.fails("a line has a topic", "words", "01", self.words_file(tab_words={"last": last | {"groups": [["The app", [line[:4]]]]}}))

    def test_the_last_page_counts_every_line_from_the_answers(self):
        line = {"topic": "Checks", "before": "They have holes", "wants": "No holes", "changed": "Closed", "points": ["01-02-01 1.1"]}
        final = {"title": "The result", "lines": [line, line | {"topic": "Extra", "points": []}], "decide": [["A part", "Old", "New", "Take it"]], "people": [["A store", "None", "One", "A server"]], "stays": [["The past", "It is over"]], "parts_at": 1, "parts_note": "One goes."}
        final |= {"differs": [["A box", "Once", "Twice", "We did not ask"]], "repairs": 1, "apart": "Not a repair", "reasons": [], "not_shown": "a word for the record", "answers": {}}
        parts = {"x": {"job": "draws", "where": "app", "approval": "waits for the Developer"}, "y": {"job": "reads", "where": "app", "approval": {"by": "the Developer"}}}
        (self.tmp / "docs/stack").mkdir(parents=True, exist_ok=True)
        (self.tmp / "docs/stack/part-approvals.json").write_text(json.dumps({"parts": parts}), encoding="utf-8")
        self.must("words", "01", self.words_file(tab_words={"final": final}))
        self.assertIn("1 of 1 repairs are finished", self.report())
        self.assertNotIn("not good, each with its reason", self.report())
        self.assertIn('<td class="n">1</td><th>A box</th><td class="new">Once</td><td class="old">Twice</td><td>We did not ask</td>', self.report())
        self.assertLess(self.report().index("<h2>Different from what you approved"), self.report().index("<h2>What we changed"))
        self.change(lambda rows: rows[0].update({"status": "fail", "proof": [], "why": "nothing measures it"}))
        final |= {"reasons": [self.reason("In work now", "01-02-01 1.1")]}
        self.must("words", "01", self.words_file(tab_words={"final": final}))
        self.must("check")
        page = self.report()
        for text in ("<b>1</b> not good", "0 of 1 repairs are finished", "<h2>Not a repair</h2>", "<h3>In work now: 1 point</h3>", "<b>In work now: 1 point</b>", "<b>Finished</b>", '<td class="n">2</td><th>A store</th>', "The list of the 1 parts (number 1)", "<th>x</th><td>draws</td><td>In the app</td>"):
            self.assertIn(text, page)
        self.assertNotIn("<th>y</th>", page)
        self.assertNotIn("What you decided", page)
        self.must("words", "01", self.words_file(tab_words={"final": final | {"answers": {"1": "Yes, take it"}}}))
        self.assertIn('<h2>What you decided</h2>\n<table class="h-topic-your-answer"><thead><tr><th class="n"></th><th class="t">Topic</th><th class="c">Your answer</th></tr></thead><tbody>\n<tr><td class="n">1</td><th>A part</th><td>Yes, take it</td></tr>', self.report())
        self.assertIn('<td class="n">2</td><th>A store</th>', self.report())
        self.assertNotIn("<h2>What you decide</h2>", self.report())
        self.assertNotIn("a word for the record", page)
        for wrong, says in (
            ([line | {"points": []}], "01-02-01 1.1 is open and stands in no line"),
            ([line, line], "01-02-01 1.1 stands in more than one line"),
            ([line, line | {"points": ["01-02-01 99.9"]}], "01-02-01 99.9 is no point"),
            ([line | {"changed": " "}], "line 1: changed is empty"),
            ([line | {"changed": "See the ADR"}], "no word for this page: ADR"),
        ):
            roots = self.tmp / HOME / "roots.json"
            data = json.loads(roots.read_text("utf-8"))
            data["tabs"]["01"]["final"] = final | {"lines": wrong}
            roots.write_text(json.dumps(data), encoding="utf-8")
            self.fails(says)
        for change, says in (({"repairs": 9}, "repairs is the number of the last line"), ({"differs": [["A box", "Once", "Twice"]]}, "a row of differs has 4 cells"), ({"differs": [["A box", "Once", "See the ADR", "x"]]}, "row 1 of differs: no word for this page: ADR"), ({"answers": {"7": "Yes"}}, "the answer 7 belongs to no question")):
            data["tabs"]["01"]["final"] = final | change
            roots.write_text(json.dumps(data), encoding="utf-8")
            self.fails(says)
        self.fails("the last page has", "words", "01", self.words_file(tab_words={"final": {"title": "x"}}))

    @staticmethod
    def reason(name, *points, why="You decided it. We look again on 31 December 2029", when="2999-12-31", words="We decide again on this day"):
        closes = {"when": when, "words": words}
        return {"name": name, "points": [{"topic": "A shop of our own", "point": one, "why": why, "closes": closes, "source": "ADR-0063"} for one in points]}

    def with_reasons(self, *reasons):
        """Two points of the first subtab are not good; the last page sorts them by these reasons."""
        two = ["01-02-01 1.1", "01-02-01 1.4"]
        lines = [{"topic": name, "before": "None", "wants": "One", "changed": "Nothing", "points": [point]} for name, point in zip(("Own store", "Checks"), two, strict=True)]
        final = {"title": "The result", "lines": lines, "decide": [], "people": [], "stays": [["The past", "It is over"]], "parts_at": 1, "parts_note": "One goes."}
        final |= {"differs": [], "repairs": 1, "apart": "Not a repair", "reasons": list(reasons), "not_shown": "", "answers": {}}
        for row in (0, 3):
            self.change(lambda rows, at=row: rows[at].update({"status": "fail", "proof": [], "why": "nothing is there"}))
        self.must("words", "01", self.words_file(tab_words={"final": final}))

    def test_a_point_on_hold_stands_in_its_group_and_never_counts_as_good(self):
        hold, work = "On hold, decided by you", "In work now"
        self.with_reasons(self.reason(work, "01-02-01 1.4", why="A builder works on it"), self.reason(hold, "01-02-01 1.1"))
        self.must("check")
        page, answers = self.report(), [row for name in self.saved if name.startswith("01-") for row in self.record(name)["answers"]]
        good = sum(row["status"] == "pass" for row in answers)
        self.assertIn(f"<p><b>{good}</b> good</p>", page)
        self.assertIn("<p><b>2</b> not good</p>", page)
        self.assertIn("No number of good points changes by this list", page)
        self.assertLess(page.index(f"<h3>{work}: 1 point</h3>"), page.index(f"<h3>{hold}: 1 point</h3>"))
        self.assertIn("<th>A shop of our own</th><td>01-02-01 1.1</td><td>You decided it. We look again on 31 December 2029</td>", page[page.index(f"<h3>{hold}") :])
        self.assertIn(f"<b>{hold}: 1 point</b>", page)
        self.assertNotIn("Open: ", page)
        self.assertNotIn("ADR-0063", page)
        self.assertIn(f"<td>{hold}</td>", (self.tmp / HOME / "progress.html").read_text("utf-8"))

    def test_every_point_that_is_not_good_has_exactly_one_reason(self):
        both = self.reason("In work now", "01-02-01 1.1", "01-02-01 1.4")
        for reasons, says in (
            ([self.reason("In work now", "01-02-01 1.1")], "01-02-01 1.4 is not good and has no reason"),
            ([both, self.reason("On hold", "01-02-01 1.1")], "01-02-01 1.1 has more than one reason"),
            ([both, self.reason("On hold", "01-02-01 1.5")], "01-02-01 1.5 is not open and has a reason"),
            ([both, self.reason("On hold", "01-02-01 99.9")], "01-02-01 99.9 has a reason and is no point of this main tab"),
            ([both, self.reason("On hold")], "the group On hold has no point"),
            ([self.reason("Finished", "01-02-01 1.1", "01-02-01 1.4")], "the group Finished sounds good"),
            ([self.reason("All good", "01-02-01 1.1", "01-02-01 1.4")], "the group All good sounds good"),
            ([self.reason("In work now", "01-02-01 1.1"), self.reason("In work now", "01-02-01 1.4")], "the group In work now stands twice"),
            ([self.reason("In work now", "01-02-01 1.1", "01-02-01 1.4", why="See the ADR")], "the reason of 01-02-01 1.1: no word for this page: ADR"),
            ([self.reason("In work now", "01-02-01 1.1", "01-02-01 1.4", why=" ")], "the reason of 01-02-01 1.1 is empty"),
        ):
            with self.subTest(says):
                self.restore()
                self.with_reasons(*reasons)
                self.fails(says)

    def test_every_open_point_says_what_closes_it(self):
        both = ("01-02-01 1.1", "01-02-01 1.4")
        for when, words, says in (
            ("", "One day", "01-02-01 1.1 does not say what closes it"),
            ("some day", "One day", "01-02-01 1.1 does not say what closes it"),
            ("FEAT-999", "With the alerts", "01-02-01 1.1 waits for FEAT-999, which is no feature of feature-order.json"),
            ("main tab 99", "With a later part", "01-02-01 1.1 waits for main tab 99, which does not exist"),
            ("2029-02-31", "In February", "01-02-01 1.1 waits for 2029-02-31, which is no day"),
            ("event", " ", "01-02-01 1.1 has no words for what closes it"),
            ("event", "See the ADR", "what closes 01-02-01 1.1: no word for this page: ADR"),
        ):
            with self.subTest(says):
                self.restore()
                self.with_reasons(self.reason("On hold", *both, when=when, words=words))
                self.fails(says)

    def test_a_point_without_the_field_is_refused(self):
        group = self.reason("On hold", "01-02-01 1.1", "01-02-01 1.4")
        del group["points"][0]["closes"]
        with self.assertRaises(AssertionError):
            self.with_reasons(group)

    def test_a_point_is_named_as_due_and_the_check_stays_green(self):
        for when, says in (
            ("2026-12-31", "due: 01-02-01 1.1 A shop of our own: 2026-12-31 has come"),
            (self.done, f"due: 01-02-01 1.1 A shop of our own: {self.done} is done"),
            ("main tab 01", "due: 01-02-01 1.1 A shop of our own: main tab 01 has begun"),
            ("not decided", "due: 01-02-01 1.1 A shop of our own: nobody has decided what closes it"),
            ("2999-12-31", None), (self.waiting, None), ("main tab 03", None), ("event", None), ("never", None),
        ):
            with self.subTest(when):
                self.restore()
                self.with_reasons(self.reason("On hold", "01-02-01 1.1", "01-02-01 1.4", when=when, words="On that day"))
                self.assertIn("<td>On that day</td>", self.report())
                said = self.must("check")
                self.assertIn(says, said) if says else self.assertNotIn("due:", said)

    def test_github_shows_a_due_point_on_the_page_of_the_run(self):
        self.with_reasons(self.reason("On hold", "01-02-01 1.1", "01-02-01 1.4", when="2026-12-31"))
        with unittest.mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
            self.assertIn("::warning title=An open point of the audit is due::due: 01-02-01 1.1", self.must("check"))

    def test_the_questions_of_a_main_tab_name_the_points_that_wait_for_it(self):
        self.with_reasons(self.reason("Later", "01-02-01 1.1", "01-02-01 1.4", when="main tab 03"))
        self.assertIn("due: 01-02-01 1.1 A shop of our own: main tab 03 has begun", self.must("questions", "03", "1", "ask3"))

    def test_an_answer_stands_only_once_in_its_history(self):
        def twice(rows):
            rows[0]["before"] = [{k: v for k, v in rows[0].items() if k != "id"}]
        self.change(twice)
        self.must("reopen", FIRST, "1.1")
        self.assertEqual(len(self.record()["answers"][0]["before"]), 1)

    def test_the_last_page_can_be_read_on_a_phone(self):
        self.with_reasons(self.reason("In work now", "01-02-01 1.1", "01-02-01 1.4"))
        page = self.report()
        name = "h-topic-point-why-what-closes-it-and-when"
        self.assertIn(f'<table class="{name}">', page)
        self.assertIn(f'.{name} td:nth-child(3)::before{{content:"Why"}}', page)
        self.assertIn(f'.{name} td:nth-child(4)::before{{content:"What closes it, and when"}}', page)

    def round_2(self, *named, wrong=()):
        folder = Path(tempfile.mkdtemp(dir=self.tmp))
        self.must("round2", "01", "2", str(folder), *named)
        files, seen = sorted(folder.glob("*.json")), {}
        for file in files:
            part = json.loads(file.read_text("utf-8"))
            for key, rows in part["answers"].items():
                for row in rows:
                    seen[f"{key}:{row['id']}"] = "read" if "agrees" in row else "answer"
                    if "agrees" in row:
                        no = f"{key}:{row['id']}" in wrong
                        row.update({"agrees": not no, "why": "the line says something else" if no else ""})
                    else:
                        row.update({"status": "pass", "proof": [f"design.md:2 | {WORDS}"], "why": "repaired"})
            file.write_text(json.dumps(part), encoding="utf-8")
        self.must("take", "HEAD", *map(str, files))
        return seen

    def test_round_2_holds_everything_in_one_go(self):
        self.must("reopen", FIRST, "1.4")
        proof = [f"docs/adr/0001-parts.json:1 | {DECISION}"]
        correction = self.one_part({"status": "n/a", "reason": "no-web-app", "proof": proof, "why": "corrected"}, "builder", "1.5")
        self.must("take", "HEAD", correction)
        self.fails("the corrected answer has no words for the Developer")
        self.must("words", "01", self.words_file(corrected=["01-02-01 1.5"]))
        self.must("check")
        left = next(r["id"] for r in reversed(self.record()["answers"]) if r["status"] == "pass")
        seen = self.round_2(f"01-02-01:{left}")
        self.assertEqual(seen["01-02-01:1.4"], "answer")
        for point in ("1.1", "1.2", "1.3", "1.5", left):
            self.assertEqual(seen[f"01-02-01:{point}"], "read")
        self.assertLess(sum(one.startswith("01-02-01") for one in seen), 52)
        self.must("check")
        self.assertIn("<td>1 Overview</td><td>3 of 3</td>", (self.tmp / HOME / "progress.html").read_text("utf-8"))
        self.fails("there is no third round", "round2", "01", "1", str(self.tmp / "none"))

    def test_round_2_waits_for_round_1(self):
        self.fails("round 1 is not complete", "round2", "02", "1", str(self.tmp / "none"))
        self.fails("round 1 is complete", "questions", "01", "1", str(self.tmp / "none"))
        self.fails("no point of main tab 01", "round2", "01", "1", str(self.tmp / "none"), "01-02-01:99.9")

    def test_an_na_that_nobody_read_fails(self):
        self.round_2()
        self.change(lambda rows: rows[1].pop("second"))
        self.fails("1.2: not read in round 2")

    def test_a_pass_nobody_read_may_only_become_a_fail_after_round_2(self):
        self.round_2()
        left = next(r["id"] for r in reversed(self.record()["answers"]) if r["status"] == "pass" and "second" not in r and not r.get("before"))
        self.must("take", "HEAD", self.one_part({"status": "fail", "why": "only half of it is there"}, "builder", left))
        self.must("words", "01", self.words_file(corrected=[f"01-02-01 {left}"]))
        self.must("check")
        proof = [f"docs/adr/0001-parts.json:1 | {DECISION}"]
        self.must("take", "HEAD", self.one_part({"status": "n/a", "reason": "no-web-app", "proof": proof, "why": "no"}, "builder", left))
        self.fails(f"{left}: not read in round 2")

    def test_the_last_repair_needs_a_test_as_proof(self):
        self.round_2(wrong=("01-02-01:1.1",))
        self.assertIn("<td>last repairs</td>", (self.tmp / HOME / "progress.html").read_text("utf-8"))
        self.must("take", "HEAD", self.one_part({"status": "pass", "proof": [f"design.md:2 | {WORDS}"], "why": "sure"}, "builder"))
        self.fails("needs a test or a check as proof")
        self.must("take", "HEAD", self.one_part({"status": "fail", "why": "it stays open, nothing measures it"}, "builder"))
        self.must("words", "01", self.words_file(corrected=["01-02-01 1.1"]))
        self.must("check")
        self.assertIn("<td>finished, points left</td>", (self.tmp / HOME / "progress.html").read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
