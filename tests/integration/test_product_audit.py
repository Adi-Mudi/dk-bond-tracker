"""A version for the phone needs a record that compares it with the running app: a small false project with planted gaps."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "config/scripts"))
import check_product_audit as audit

SCREEN, SETTING, GUIDE = "apps/frontend/lib/page.dart", "config/settings/app/app-settings.json", "docs/guide.json"
REASONS = {3: "tests only", 5: "tests only", 8: "no visible change"}


class Project:
    def __init__(self, place):
        self.place, self.files = place, {}
        self.git("init", "-q", "-b", "feat")
        self.commit({"README.md": "x"}, "chore: begin")
        self.start = self.git("rev-parse", "HEAD")
        self.commit(
            {audit.RULES: '{"first_pull_request": 1}', GUIDE: "The page shows the coupon", SETTING: "0"}, "docs: rules"
        )

    def git(self, *args):
        who = [
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.org",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.hooksPath=/dev/null",
        ]
        return subprocess.run(
            ["git", *who, *args], cwd=self.place, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(self, files, subject):
        for name, text in files.items():
            (self.place / name).parent.mkdir(parents=True, exist_ok=True)
            (self.place / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", subject)
        return self.git("rev-parse", "HEAD")

    def merge(self, number, file):
        self.git("checkout", "-qb", f"b{number}")
        self.commit({file: f"change {number}"}, f"feat: change {number}")
        self.git("checkout", "-q", "feat")
        self.git("merge", "-q", "--no-ff", "-m", f"Merge pull request #{number} from o/b{number}", f"b{number}")
        self.files[number] = [file]

    @property
    def path(self):
        return sorted((self.place / audit.PLACE).glob("*.json"))[-1]

    def change(self, how):
        record = json.loads(self.path.read_text(encoding="utf-8"))
        how(record)
        self.path.write_text(json.dumps(record), encoding="utf-8")


def fill(record):
    """What the tester writes."""
    record |= {"app": "3.3.0 on the phone", "compared_by": "tester", "reasons_read_by": "owner"}
    for row in record["compare"]:
        for kind in audit.LOOK.keys() & row.keys():
            row[kind] = {"document": f"{GUIDE} | shows the coupon", "seen": "the coupon stands there", "same": True}
        if "nothing_to_see" in row:
            row["nothing_to_see"] = "only a test changed"
    for row in record["reasons"]:
        row |= {"true": True, "why": "only tests were changed"}


@pytest.fixture
def project(tmp_path, monkeypatch):
    """Twelve merged changes: 1 a setting, 2, 4 and 7 a screen, the others tests; the record is begun, filled in and committed."""
    one = Project(tmp_path)
    for number in range(1, 13):
        one.merge(number, {1: SETTING, 2: SCREEN, 4: SCREEN, 7: SCREEN}.get(number, f"tests/{number}.txt"))

    def pull(number):
        reason = REASONS.get(int(number))
        body = f"Records: none, {reason}, read at 1a2b3c4" if reason else ""
        return {"number": int(number), "title": f"feat: {number}", "labels": [], "body": body}

    monkeypatch.setattr(audit, "ROOT", tmp_path)
    monkeypatch.setattr(audit.records, "ROOT", tmp_path)
    monkeypatch.setattr(audit.records, "pull_of", pull)
    monkeypatch.setattr(audit.records, "met", lambda *_: {})
    monkeypatch.setattr(audit.records, "change_gaps", lambda *_: [])
    assert audit.main(["--begin"]) == 0
    one.change(fill)
    one.commit({}, "docs(release): the app is compared")
    return one


def test_a_whole_record_opens_the_gate(project):
    assert audit.gate() == []
    record = json.loads(project.path.read_text(encoding="utf-8"))
    assert record["from"] == project.start
    assert record["counts"] == {
        "changes": 12,
        "without_a_document": {"no visible change": 1, "tests only": 2},
        "mismatches": 0,
        "documents_missing": 0,
    }
    assert {1, 2, 4, 7} < {row["pull"] for row in record["compare"]}
    assert len(record["compare"]) == 5


def test_no_record_and_no_filled_record_keep_it_shut(project):
    project.path.unlink()
    assert "nobody compared" in audit.gate()[0]
    audit.main(["--begin"])
    assert len(audit.gate()) > 10


def look(record, number, kind):
    return next(row for row in record["compare"] if row["pull"] == number)[kind]


@pytest.mark.parametrize(
    ("plant", "says"),
    [
        (lambda r: r["compare"].pop(0), "must be compared"),
        (lambda r: next(x for x in r["compare"] if x["pull"] == 2).pop("screen"), "nothing is compared"),
        (
            lambda r: next(x for x in r["compare"] if x["pull"] == 2).update(
                answer=look(r, 2, "screen"), screen=look(r, 4, "screen") | {"same": False}
            ),
            "not the same",
        ),
        (
            lambda r: next(x.update(answer=x.pop("screen")) for x in r["compare"] if x["pull"] == 2),
            "#2 touches the screen, and it is not compared",
        ),
        (lambda r: look(r, 1, "setting").update(document=f"{GUIDE} | shows the rating"), "does not hold these words"),
        (
            lambda r: look(r, 1, "setting").update(document="docs/none.json | shows the rating"),
            "does not hold these words",
        ),
        (lambda r: look(r, 1, "setting").update(document="the guide"), "has the form"),
        (lambda r: look(r, 1, "setting").update(seen="ok"), "write what the running app shows"),
        (lambda r: look(r, 1, "setting").update(same="yes"), "not the same"),
        (lambda r: r["reasons"].pop(), "the reason of #8 is not read"),
        (lambda r: r["reasons"][0].update(true=None), "is the reason true?"),
        (lambda r: r["reasons"][0].update(true=False), "opened_again names its issue"),
        (lambda r: r["reasons"][0].update(reason="record typo only"), "the reason of #3 is not read"),
        (lambda r: r["counts"].update(mismatches=3), "the counts are"),
        (lambda r: r.update(app=" "), "app is empty"),
        (lambda r: r.pop("mismatches"), "mismatches is missing"),
        (lambda r: r.update({"from": r["read_at"]}), "the first record begins at"),
        (
            lambda r: r["mismatches"].append(
                {"pull": 2, "what": "the coupon was missing", "repaired": "x", "rule": "y"}
            ),
            "repaired is no commit",
        ),
    ],
)
def test_a_planted_gap_keeps_the_gate_shut(project, plant, says):
    project.change(plant)
    assert any(says in gap for gap in audit.gate())


def test_a_mismatch_needs_its_repair_and_a_corrected_rule(project):
    repaired = project.git("rev-parse", "b2")
    row = {"pull": 2, "what": "the coupon was missing", "repaired": repaired, "rule": repaired}
    project.change(lambda r: (r["mismatches"].append(row), r["counts"].update(mismatches=1)))
    assert audit.gate() == [f"001.json: {repaired[:9]} does not change {audit.RULES}"]
    rule = project.git("log", "--diff-filter=A", "--format=%H", "--", audit.RULES)
    project.change(lambda r: r["mismatches"][0].update(rule=rule))
    assert audit.gate() == []
    project.change(lambda r: r["mismatches"][0].update(rule="0" * 40))
    assert "is not between the two versions" in audit.gate()[0]


def test_the_product_may_not_change_after_the_reading(project):
    project.commit({"docs/other.json": "x"}, "docs: more")
    assert audit.gate() == []
    project.commit({SCREEN: "new"}, "fix: later")
    assert "changed after the reading" in audit.gate()[0]


def test_the_next_record_begins_where_the_last_one_ended(project):
    project.merge(13, SCREEN)
    assert "changed after the reading" in audit.gate()[0]
    audit.main(["--begin"])
    project.change(fill)
    record = json.loads(project.path.read_text(encoding="utf-8"))
    assert [row["pull"] for row in record["compare"]] == [13]
    assert audit.gate() == []
    project.change(lambda r: r.update({"from": project.start}))
    assert "the record before it ended at" in audit.gate()[0]


def test_ten_per_cent_when_that_is_more_than_five_and_the_order_is_not_a_choice():
    rows = [{"pull": n, "files": ["tests/a.py"], "reason": "", "gaps": 0} for n in range(71)]
    assert len(audit.chosen(rows, "a")) == 8
    assert audit.chosen(rows, "a") == audit.chosen(rows[::-1], "a") != audit.chosen(rows, "b")
    assert audit.chosen([], "a") == []


def test_no_app_is_built_without_the_record():
    steps = yaml.safe_load((ROOT / ".github/workflows/app-release.yml").read_text(encoding="utf-8"))["jobs"]["build"][
        "steps"
    ]
    place = next(n for n, step in enumerate(steps) if "check_product_audit.py --gate" in step.get("run", ""))
    assert steps[place]["if"] == "github.event_name == 'workflow_dispatch'"
    assert "continue-on-error" not in steps[place]
    assert place < next(n for n, step in enumerate(steps) if "build_android.sh release" in step.get("run", ""))
    assert "check_product_audit.py --records" in (ROOT / "Makefile").read_text(encoding="utf-8")
