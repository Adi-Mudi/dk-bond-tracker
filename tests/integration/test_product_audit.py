"""A version for the phone needs a record that compares it with the running app: a small false project with planted gaps."""

import json
import shutil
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
RULE = {"id": "page", "when": ["apps/frontend/lib/*", "config/settings/app/*"], "records": [{"one_of": [GUIDE]}]}
BOOK = {
    "first_pull_request": 1,
    "production": ["apps/*", "config/scripts/build_android.sh", "config/settings/*"],
    "not_in_the_app": ["apps/frontend/test/*"],
    "rules": [RULE],
}
WHO = ["user.name=t", "user.email=t@example.org", "commit.gpgsign=false", "core.hooksPath=/dev/null"]
MERGED = "2026-12-01T00:00:00Z"


class Project:
    def __init__(self, place):
        self.place, self.issues = place, {}

    def begin(self):
        """Twelve merged changes: 1 a setting, 2, 4 and 7 a screen, the others tests."""
        self.git("init", "-q", "-b", "feat")
        self.commit(
            {"MAINTAINERS.md": "- @owner — owner and release manager", "README.md": "xxxxxxxxxxxx"}, "chore: begin"
        )
        self.commit({audit.RULES: json.dumps(BOOK), GUIDE: "The page shows the coupon", SETTING: "0"}, "docs: rules")
        for number in range(1, 13):
            file = {1: SETTING, 2: SCREEN, 4: SCREEN, 7: SCREEN}.get(number, f"tests/{number}.txt")
            self.merge(number, {file: f"{number}"})

    @property
    def start(self):
        return self.git("rev-list", "--max-parents=0", "feat")

    @property
    def rules(self):
        return self.git("log", "--diff-filter=A", "--format=%H", "feat", "--", audit.RULES)

    def git(self, *args):
        who = [part for one in WHO for part in ("-c", one)]
        done = subprocess.run(["git", *who, *args], cwd=self.place, check=True, capture_output=True, text=True)
        return done.stdout.strip()

    def commit(self, files, subject):
        for name, text in files.items():
            (self.place / name).parent.mkdir(parents=True, exist_ok=True)
            (self.place / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", subject)
        return self.git("rev-parse", "HEAD")

    def merge(self, number, files):
        """A pull request with one commit, merged into feat; gives that commit."""
        self.git("checkout", "-q", "-b", f"b{number}", "feat")
        made = self.commit(files, f"feat: change {number}")
        self.land(number, f"b{number}")
        return made

    def land(self, number, branch):
        self.git("checkout", "-q", "feat")
        self.git("merge", "-q", "--no-ff", "-m", f"Merge pull request #{number} from o/{branch}", branch)
        self.git("update-ref", "refs/remotes/origin/feat", "feat")

    @property
    def path(self):
        return sorted((self.place / audit.PLACE).glob("*.json"))[-1]

    @property
    def record(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def change(self, how):
        record = self.record
        how(record)
        self.path.write_text(json.dumps(record), encoding="utf-8")


def fill(record):
    """What the tester and the release manager write."""
    record |= {"app": "3.3.0 on the phone", "compared_by": "tester", "reasons_read_by": "owner"}
    for row in record["compare"]:
        for kind in audit.LOOK.keys() & row.keys():
            row[kind] = {"document": f"{GUIDE} | shows the coupon", "seen": "the coupon stands there", "same": True}
        if "nothing_to_see" in row:
            row["nothing_to_see"] = "only a test changed"
    for row in record["reasons"]:
        row |= {"true": True, "why": "only tests were changed"}


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    place = tmp_path_factory.mktemp("template")
    Project(place).begin()
    return place


@pytest.fixture
def project(template, tmp_path, monkeypatch):
    """A copy of the false project; its first record is begun and filled in."""
    place = shutil.copytree(template, tmp_path / "project")
    one = Project(place)

    def pull(number):
        reason = REASONS.get(int(number))
        body = f"Records: none, {reason}, read at 1a2b3c4" if reason else "Closes #40"
        return {"number": int(number), "title": f"feat: {number}", "labels": [], "body": body, "merged_at": MERGED}

    def ask(path):
        number, _, events = path.removeprefix("issues/").partition("/")
        if int(number) not in one.issues:
            raise SystemExit("Not Found")
        issue = one.issues[int(number)]
        return issue["events"] if events else issue

    monkeypatch.setattr(audit, "ROOT", place)
    monkeypatch.setattr(audit, "ask", ask)
    monkeypatch.setattr(audit.records, "ROOT", place)
    monkeypatch.setattr(audit.same_app, "problems", lambda *_: [])  # test_same_app.py tests the tried app
    monkeypatch.setattr(audit.records, "pull_of", pull)
    monkeypatch.setattr(audit.records, "change_gaps", lambda *_: [])
    assert audit.main(["--begin"]) == 0
    one.change(fill)
    return one


def test_a_whole_record_opens_the_gate(project):
    assert audit.gate() == []
    record = project.record
    assert record["from"] == project.start
    assert record["counts"] == {
        "changes": 12,
        "without_a_document": {"no visible change": 1, "tests only": 2},
        "mismatches": 0,
        "documents_missing": 0,
    }
    assert {1, 2, 4, 7} < {row["pull"] for row in record["compare"]}
    assert len(record["compare"]) == 5


def test_no_record_and_an_empty_one_keep_it_shut(project):
    project.path.unlink()
    assert "nobody compared" in audit.gate()[0]
    audit.main(["--begin"])
    assert len(audit.gate()) > 10
    assert "is not finished" in audit.begin()[-1]


def row_of(record, number):
    return next(row for row in record["compare"] if row["pull"] == number)


@pytest.mark.parametrize(
    ("plant", "says"),
    [
        (lambda r: r["compare"].pop(0), "must be compared"),
        (lambda r: row_of(r, 2).pop("screen"), "nothing is compared"),
        (
            lambda r: row_of(r, 2).update(answer=row_of(r, 2).pop("screen")),
            "#2 touches the screen, and it is not compared",
        ),
        (lambda r: row_of(r, 1)["setting"].update(document=f"{GUIDE} | shows the rating"), "does not hold these words"),
        (
            lambda r: row_of(r, 1)["setting"].update(document="docs/none.json | shows the page"),
            "does not hold these words",
        ),
        (lambda r: row_of(r, 1)["setting"].update(document="the guide"), "has the form"),
        (lambda r: row_of(r, 1)["setting"].update(document="README.md | xxxxxxxx"), "is no document of this change"),
        (lambda r: row_of(r, 1)["setting"].update(document="none: only import lines changed"), "#1: it has a document"),
        (lambda r: row_of(r, 1)["setting"].update(document="none: x"), "has the form"),
        (lambda r: row_of(r, 1)["setting"].update(seen="ok"), "write what the running app shows"),
        (lambda r: row_of(r, 1)["setting"].update(same="yes"), "same is true or false"),
        (lambda r: row_of(r, 1)["setting"].update(same=False), "the setting of #1 did not fit"),
        (lambda r: r["reasons"].pop(), "the reason of #8 is not read"),
        (lambda r: r["reasons"][0].update(true=None), "is the reason true?"),
        (lambda r: r["reasons"][0].update(true=False), "opened_again names its issue"),
        (lambda r: r["reasons"][0].update(reason="record typo only"), "the reason of #3 is not read"),
        (lambda r: r.update(reasons_read_by="x"), "are read by the release manager"),
        (lambda r: r["counts"].update(mismatches=3), "the counts are"),
        (lambda r: r.update(app=" "), "app is empty"),
        (lambda r: r.pop("mismatches"), "mismatches is missing"),
        (lambda r: r.update({"from": r["read_at"]}), "the first record begins at"),
        (lambda r: r["mismatches"].append({"pull": 2, "what": "the coupon was missing"}), "it has the fields"),
    ],
)
def test_a_planted_gap_keeps_the_gate_shut(project, plant, says):
    project.change(plant)
    assert any(says in gap for gap in audit.gate())


def test_only_the_line_of_feat_counts(project):
    """On a work branch that took in feat the changes are hidden behind its own merge."""
    project.path.unlink()
    project.git("checkout", "-q", "-b", "work", project.rules)
    project.commit({"docs/note.json": "x"}, "docs: note")
    project.git("merge", "-q", "--no-ff", "-m", "Merge feat", "feat")
    audit.main(["--begin"])
    assert project.record["counts"]["changes"] == 12
    project.change(fill)
    assert audit.gate() == []
    work = project.git("rev-parse", "work")
    project.change(lambda r: r.update(read_at=work))
    assert "is no state of origin/feat" in audit.gate()[0]


def issue(title="a page is not described, see #3", made="2026-12-02T00:00:00Z", events=(), **more):
    return {"title": title, "body": None, "created_at": made, "events": list(events), **more}


@pytest.mark.parametrize(
    ("given", "says"),
    [
        (issue(), None),
        (
            issue(made="2026-11-01T00:00:00Z", events=[{"event": "reopened", "created_at": "2026-12-03T00:00:00Z"}]),
            None,
        ),
        (
            issue(made="2026-11-01T00:00:00Z", events=[{"event": "closed", "created_at": "2026-12-03T00:00:00Z"}]),
            "not opened after",
        ),
        (issue(title="another thing, see #30"), "does not name the change #3"),
        (issue(pull_request={}), "is a pull request"),
        (None, "issue #77 does not exist"),
    ],
)
def test_a_false_reason_opens_the_change_again(project, given, says):
    project.issues = {77: given} if given else {}
    project.change(lambda r: r["reasons"][0].update(true=False, opened_again=77))
    found = audit.gate()
    assert (found == []) if says is None else (says in found[0])


@pytest.mark.parametrize(
    "file",
    [
        SCREEN,
        "config/scripts/build_android.sh",
        "apps/frontend/pubspec.yaml",
        "apps/frontend/.flutter-version",
        "apps/backend/python-android.sha256",
        "apps/backend/pyproject.toml",
    ],
)
def test_the_product_may_not_change_after_the_reading(project, file):
    project.commit({"docs/other.json": "x", "apps/frontend/test/a.dart": "x"}, "docs: more")
    assert audit.gate() == []
    project.commit({file: "new"}, "fix: later")
    assert "changed after the reading" in audit.gate()[0]


@pytest.fixture
def repaired(project):
    """The screen of change 2 did not fit; it is repaired in 13, the rule is corrected in 14, and the next record is begun."""
    project.change(lambda r: row_of(r, 2)["screen"].update(same=False))
    project.commit({}, "docs(release): the screen of 2 does not fit")
    assert audit.offline(audit.written()) == []
    assert "the screen of #2 did not fit" in audit.gate()[0]
    project.fix = project.merge(13, {SCREEN: "repaired"})
    book = {**BOOK, "rules": [RULE, {**RULE, "id": "page-words"}]}
    project.rule = project.merge(14, {audit.RULES: json.dumps(book)})
    project.blank = project.merge(15, {audit.RULES: json.dumps(book) + "\n"})
    project.away = project.merge(16, {audit.RULES: json.dumps(BOOK)})
    assert audit.main(["--begin"]) == 0
    project.change(fill)
    project.change(
        lambda r: r["mismatches"][0].update(what="the coupon was missing", repaired=project.fix, rule=project.rule)
    )
    return project


def test_a_mismatch_goes_along_until_it_is_repaired(repaired):
    record = repaired.record
    assert repaired.path.name == "002.json"
    assert [(row["pull"], row["kind"], row["found_in"]) for row in record["mismatches"]] == [(2, "screen", "001.json")]
    assert "screen" in row_of(record, 2)
    assert record["counts"]["mismatches"] == 1
    assert audit.gate() == []


@pytest.mark.parametrize(
    ("plant", "says"),
    [
        (lambda p, r: r["mismatches"][0].update(rule=p.blank), "corrects no rule"),
        (lambda p, r: r["mismatches"][0].update(rule=p.away), "corrects no rule"),
        (lambda p, r: r["mismatches"][0].update(rule=p.fix), "corrects no rule"),
        (lambda p, r: r["mismatches"][0].update(rule=p.rules), "is not between the two records"),
        (lambda p, r: r["mismatches"][0].update(repaired="0" * 40), "is not between the two records"),
        (lambda p, r: r["mismatches"][0].update(repaired="soon"), "repaired is no commit"),
        (lambda p, r: r["mismatches"][0].update(pull=999), "did not fit"),
        (
            lambda p, r: r["mismatches"].append({**r["mismatches"][0], "pull": 999}),
            "mismatch of #999: no record found it",
        ),
        (lambda p, r: r.update(mismatches=[], counts={**r["counts"], "mismatches": 0}), "the screen of #2 did not fit"),
        (lambda p, r: r["compare"].remove(row_of(r, 2)), "#2 must be compared"),
        (lambda p, r: r["mismatches"].append({**r["mismatches"][0], "pull": 4}), "mismatch of #4: no record found it"),
        (lambda p, r: row_of(r, 2).update(setting=row_of(r, 2).pop("screen")), "#2 touches the screen, and it is not"),
        (lambda p, r: row_of(r, 2)["screen"].update(same=False), "002.json: the screen of #2 did not fit"),
        (lambda p, r: r.update({"from": p.start}), "the record before it ended at"),
    ],
)
def test_a_mismatch_cannot_vanish(repaired, plant, says):
    repaired.change(lambda r: plant(repaired, r))
    assert any(says in gap for gap in audit.gate()), audit.gate()


def test_a_removed_record_is_remembered(project):
    project.change(lambda r: row_of(r, 2)["screen"].update(same=False))
    project.commit({}, "docs(release): the screen of 2 does not fit")
    project.path.unlink()
    audit.main(["--begin"])
    project.change(fill)
    assert any("mismatch of #2: repaired is no commit" in gap for gap in audit.gate())
    project.change(lambda r: r.update(mismatches=[]))
    assert any("the screen of #2 did not fit" in gap for gap in audit.gate())
    project.path.rename(project.path.with_name("002.json"))
    assert "001.json: this record was removed" in audit.gate()[0]


def test_a_repair_that_is_older_than_the_change_is_none(repaired):
    """Change 4 did not fit either; a commit of change 2 cannot be its repair."""
    old = repaired.git("rev-parse", "b2")
    known = audit.written()
    name, one = known[-1]
    one = {**one, "from": repaired.start, "mismatches": [{**one["mismatches"][0], "pull": 4, "repaired": old}]}
    first = json.loads(json.dumps(known[0][1]))
    row_of(first, 4)["screen"]["same"] = False
    found = audit.mismatch_gaps(name, one, [(known[0][0], first), (name, one)])
    assert found == [f"{name}: mismatch of #4: repaired {old[:9]} is older than the change"]


def test_the_next_record_begins_where_the_last_one_ended(project):
    assert "nothing came to" in audit.begin()[0]
    project.merge(13, {SCREEN: "13"})
    assert "changed after the reading" in audit.gate()[0]
    audit.main(["--begin"])
    project.change(fill)
    assert [row["pull"] for row in project.record["compare"]] == [13]
    assert audit.gate() == []


def test_a_change_without_any_document_says_why(project):
    """Only import lines: no rule asks for a document, so an honest record must be able to open the gate."""
    project.merge(13, {"apps/frontend/lib/b.dart": "import 'a.dart';\n"})
    audit.main(["--begin"])
    project.change(fill)
    assert "is no document of this change" in audit.gate()[0]
    itself = f"{audit.PLACE}/001.json | compared_by"
    project.change(lambda r: row_of(r, 13)["screen"].update(document=itself))
    assert "is no document of this change" in audit.gate()[0]
    project.change(lambda r: row_of(r, 13)["screen"].update(document="none: only import lines changed"))
    assert audit.gate() == []


def test_ten_per_cent_when_that_is_more_than_five_and_the_order_is_not_a_choice():
    rows = [{"pull": n, "files": ["tests/a.py"], "reason": "", "gaps": 0} for n in range(71)]
    assert len(audit.chosen(rows, "a")) == 8
    assert audit.chosen(rows, "a") == audit.chosen(rows[::-1], "a") != audit.chosen(rows, "b")
    assert audit.chosen([], "a") == []


def test_the_release_manager_stands_in_the_real_file():
    assert audit.release_manager() == "Adi-Mudi"


def test_no_app_is_built_without_the_record():
    job = yaml.safe_load((ROOT / ".github/workflows/app-release.yml").read_text(encoding="utf-8"))["jobs"]["build"]
    steps = job["steps"]
    place = next(n for n, step in enumerate(steps) if "check_product_audit.py --gate" in step.get("run", ""))
    assert steps[place]["if"] == "github.event_name == 'workflow_dispatch'"
    assert "continue-on-error" not in steps[place]
    assert place < next(n for n, step in enumerate(steps) if "build_android.sh release" in step.get("run", ""))
    assert job["permissions"] == {"contents": "read", "pull-requests": "read", "issues": "read"}
    assert "check_product_audit.py --records" in (ROOT / "Makefile").read_text(encoding="utf-8")
