"""The full audit of the tools kit: one answer file for each subtab in docs/reviews/kit-audit/.

Each round of a main tab is read by one fresh Claude Code session, never the builder. It answers the parts one after the other
and saves each. Round 2 begins only after all repairs are complete and every check is green.

kit_audit.py write                      creates the missing answer files, every point open; never overwrites one
kit_audit.py questions TAB N FOLDER     round 1: cuts the open points of a main tab into N parts of whole groups, one question and one answer file each
kit_audit.py round2 TAB N FOLDER [SUBTAB:ID...]  round 2, the last one: the repaired points, every n/a, every correction of the builder,
                                        every fifth pass and the points named here
kit_audit.py part FILE                  checks a filled part against the files of this folder (no Git needed)
kit_audit.py take COMMIT FILE...        checks filled parts at the commit their writers had, and brings them into the answer files
kit_audit.py reopen FILE ID...          a repaired point is open again; the old answer stays under "before"
kit_audit.py root NAME EXISTED SUBTAB:ID...  gives fails their common root and says what existed and what is missing (roots.json)
kit_audit.py words TAB FILE               takes the words of the report for the Developer, in simple English: one line for
                                        each repair (topic, today, after, advice), why the other points stay,
                                        and for each root now, missing, change, advice and example
kit_audit.py repaired NAME CHANGED COMMIT  writes down one repair of a root: what changed, the commit and its files
kit_audit.py lost                       opens every point whose copied words are gone from the project
kit_audit.py facts                      writes what only GitHub knows into github.json (reads GitHub, changes nothing there)
kit_audit.py history                    writes what only Git knows into git.json: tags, folders, large files, commits
kit_audit.py page                       writes progress.html and, for each main tab that has begun, report-TAB.html for the Developer:
                                        what needs a yes, what is approved, what stays, and nothing else
kit_audit.py check                      checks everything; runs in make check. It names the open points that are due: their day has come,
                                        their feature is done or their main tab has begun (also named by questions); this is never an error
"""

import datetime
import html
import itertools
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "records"))
import record_text as rt
import record_version as rv  # noqa: E402 - record_text put its folder into the path

ARGS = sys.argv[1:]
ROOT = Path(__file__).resolve().parents[2]
if "--root" in ARGS:
    at = ARGS.index("--root")
    ROOT = Path(ARGS[at + 1]).resolve()
    del ARGS[at : at + 2]
KIT = ROOT / "tools/workshop-kit"
HOME = ROOT / "docs/reviews/kit-audit"
PAGE = HOME / "progress.html"
FACTS = HOME / "github.json"
HISTORY = HOME / "git.json"
ROOTS = HOME / "roots.json"
FEATURES = ROOT / "docs/build/feature-order.json"

STATUSES = ("open", "pass", "fail", "n/a")
NOT_GOOD = ("fail", "open")
REASONS = {
    "no-web-app": "There is no web app",
    "no-server-or-account": "There is no server and no account",
    "no-app-shop": "The app is in no shop",
    "own-decision": "Our own written decision replaces it",
    "case-not-present": "The case that the point begins with is not there",
}
CASE = re.compile(r"(?:^|[.;:] )(?:when|if|where) ", re.IGNORECASE)
LATER = re.compile(r"^later: (FEAT-\d{3})$")
PROOF = re.compile(r"^([^\s:|][^:|]*):([1-9]\d*) \| (\S.*\S)$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
OLD_RECORDS = re.compile(
    r"^(legacy/|tools/workshop-kit/|docs/build/step\d|docs/build/features/|docs/verification/"
    r"|docs/reviews/kit-audit/(?!git(hub)?\.json$)|docs/reviews/.*batch[^/]*\.json$)"
)
DECISION = re.compile(r"(^|/)adr/")
FEWEST_WORDS, LONGEST, MOST_PROOFS = 8, 300, 3
ROW_KEYS = {"id", "status", "proof", "why", "reason", "issue", "root", "by", "date", "commit", "second", "before"}
BUILDER = "builder"
WORDS = ("title", "now", "missing", "change", "advice", "example")
REPAIR_ROW = {"topic": "Topic", "today": "Today", "after": "After the repair", "advice": "My advice"}
IN_WORK, DONE = "Approved, in work", "Done"
TAB_WORDS = {"note", "extra", "stays", "corrected"}
FINAL_WORDS = {"title", "differs", "lines", "repairs", "apart", "reasons", "decide", "people", "answers", "stays", "parts_at", "parts_note", "not_shown"}  # the last page of a main tab; its numbers are counted from the answers
SOUNDS_GOOD = re.compile(r"\b(?:finished|good|done|pass|passed|ready|complete|completed|closed|fixed|repaired|solved)\b", re.IGNORECASE)
GROUP_WORDS = {"name", "points"}  # why points are not good yet: one group for each kind of reason, in the order of the page
REASON_WORDS = {"topic", "point", "why", "closes", "source"}  # source: the decision, the task or the feature behind it; the page does not show it
CLOSES_WORDS = {"when", "words"}  # what closes the point: 'when' is read by due(), 'words' stand on the page
WHEN = re.compile(r"^(?:FEAT-\d{3}|main tab \d\d|\d{4}-\d\d-\d\d|event|never|not decided)$")
LINE_WORDS = {"topic", "before", "wants", "changed", "points"}
APPROVALS = ROOT / "docs/stack/part-approvals.json"
PLACES = {"app": "In the app", "build": "Only to build the app", "dev": "Only for tests", "ci": "Only on GitHub", "design": "Only for the design"}
LAST_WORDS = {"title", "groups", "needs", "advice"}  # the question after round 2; while it stands in the words, the page shows only this
HARD = re.compile(
    r"\b(?:roots?|n/a|ADR|SBOM|commit\w*|workflows?|pull requests?|repositor\w+|branch\w*|merg\w+|script\w*|JSON|API|CI|lint\w*|schemas?|"
    r"checksums?|metadata|config\w*|backend|frontend|librar\w+|FEAT-\d+)\b|\b\d+\.\d+|\b[\w-]+\.(?:json|md|py|yml|yaml|sh|dart|html|csv)\b|\w/\w",
    re.IGNORECASE,
)
ROUND_1, ROUND_2 = re.compile(r"^tab\d\d-\d+$"), re.compile(r"^tab\d\d-r2-\d+$")
PROVED_BY_PROGRAM = re.compile(r"(^|/)(tests?|guard-tests|integration_test)/|^\.github/workflows/|^Makefile$|(^|/)(check|verify)_[^/]*$|^\.agents/guards/")
TAB_NAMES = {
    "01": "Overview", "02": "Folder plan", "03": "Agents", "04": "Requirements", "05": "Design",
    "06": "Implementation", "07": "Testing", "08": "Review", "09": "Release", "10": "Maintenance",
}
SUFFIX = "answers-of-the-kit-audit"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def kit_groups(levels):
    for level in levels:
        for group in level["groups"]:
            yield {"name": group["title"] or level["title"] or level["label"], "points": group["checkpoints"]}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def subtabs():
    """Every subtab with points, in the order of the kit: {id: {...}}."""
    out = {}

    def add(tab, sheet, part, checklist, name, title, groups):
        groups = [g for g in groups if g["points"]]
        if groups:
            out[f"{tab}-{sheet:02d}-{part:02d}"] = {
                "tab": tab, "checklist": checklist, "subtab": name, "title": title, "groups": groups,
            }

    for path in sorted((KIT / "checklists").glob("*/[0-9]*.json")):
        sheet = load(path)
        for sub in sheet["subtabs"]:
            add(
                path.parent.name[:2], sheet["tab"]["order"], sub["order"], path.relative_to(KIT).as_posix(),
                sub["subtab"], f"{sheet['tab']['label']} › {sub['label']}", kit_groups(sub["levels"]),
            )
    for sub in load(KIT / "structure/structure.json")["tabs"]:
        add("02", 1, sub["order"], "structure/structure.json", sub["subtab"], sub["title"], kit_groups(sub["levels"]))
    flow = load(KIT / "sequence/implementation-flow-checklist.json")
    parts = [(s["stage"], s["part"], [{"name": f"Step {q['step']}: {q['implement']}", "points": q["checkpoints"]} for q in s["steps"]])
             for s in flow["stages"]]
    every = flow["everyPullRequest"]
    parts.append(("every-pull-request", every["part"], [{"name": "Every pull request", "points": every["checkpoints"]}]))
    for number, (stage, title, groups) in enumerate(parts, 1):
        add("06", 14, number, "sequence/implementation-flow-checklist.json", stage, f"Build order › {title}", groups)
    return dict(sorted(out.items()))


def kit_version():
    return load(KIT / "structure/structure.json")["manifestVersion"]


def file_of(key, sub):
    return HOME / f"{key}-{slug(sub['subtab'].split('/')[-1].lstrip('0123456789_'))}.json"


def texts_of(sub):
    return {p["id"]: p["condition"] for g in sub["groups"] for p in g["points"]}


def ids_of(sub):
    return [p["id"] for g in sub["groups"] for p in g["points"]]


def git(*args):
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    return done.stdout if done.returncode == 0 else None


def next_version(path):
    """One raise of the number for each branch, then only the counter (AGENTS.md, Versioning)."""
    number = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-dev\.(\d+))?\+")
    now = number.match(rv.joined(load(path)) or "") if path.exists() else None
    if now is None:
        return f"0.1.0-dev.1+{SUFFIX}"
    major, minor, patch, counter = now.groups()
    if counter:
        return f"{major}.{minor}.{patch}-dev.{int(counter) + 1}+{SUFFIX}"
    return f"{major}.{int(minor) + 1}.0-dev.1+{SUFFIX}"


def dump(record):
    """One line for each point, so a change is easy to read."""
    head = {k: v for k, v in record.items() if k != "answers"}
    lines = [json.dumps(row, ensure_ascii=False) for row in record["answers"]]
    return json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "answers": [\n  ' + ",\n  ".join(lines) + "\n ]\n}\n"


def save(path, record):
    record = {**rv.with_version(record, next_version(path)), "updatedOn": today()}
    path.write_text(dump(record), encoding="utf-8")


def new_record(key, sub):
    return {
        "id": f"kit-audit-{key}", "title": sub["title"], "version": "", "status": "finished", "owner": rt.OWNER, "updatedOn": "", "kit": kit_version(),
        "checklist": sub["checklist"], "subtab": sub["subtab"], "answers": [{"id": i, "status": "open"} for i in ids_of(sub)],
    }


class Tree:
    """The files a proof may name: those of one commit, or those of the folder itself."""

    def __init__(self, commit=None):
        self.commit, self.known = commit, {}

    def lines(self, name):
        if name not in self.known:
            if self.commit:
                text = git("show", f"{self.commit}:{name}")
            else:
                path = ROOT / rt.now(name, ROOT)
                inside = path.resolve().is_relative_to(ROOT) and path.is_file()
                raw = path.read_text(encoding="utf-8", errors="replace") if inside else None
                text = rt.text_in(raw, path) if raw and path != ROOT / name else raw   # moved: the words as they were
            self.known[name] = None if text is None else text.split("\n")
        return self.known[name]


def built_features():
    return {f["feature"]: f["status"] for f in load(FEATURES)["features"]}


def proof_problem(proof, tree, exact):
    match = PROOF.match(proof) if isinstance(proof, str) else None
    if not match:
        return "a proof has the form 'file:line | words copied from that line'"
    name, line, words = match.group(1), int(match.group(2)), match.group(3)
    if OLD_RECORDS.match(name):
        return f"{name} is an old record or the kit itself, it is no proof"
    if len(words) < FEWEST_WORDS:
        return f"copy at least {FEWEST_WORDS} characters of the line"
    lines = tree.lines(name)
    if lines is None:
        return f"{name} does not exist"
    if exact and (line > len(lines) or words not in lines[line - 1]):
        return f"line {line} of {name} does not hold the words '{words[:40]}'"
    if not exact and not any(words in one for one in lines):
        return f"{name} no longer holds the words '{words[:40]}'"
    return None


def date_problem(text):
    try:
        day = datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        return "the date is not a real day"
    tomorrow = datetime.datetime.now(datetime.UTC).date() + datetime.timedelta(days=1)
    return None if datetime.date(2026, 12, 30) <= day <= tomorrow else "the date is not a day of this audit"


def row_problems(row, tree, features, exact, text):
    """Everything that is wrong in one answer."""
    status = row.get("status")
    out = [f"unknown field {k}" for k in sorted(row.keys() - ROW_KEYS)]
    if status not in STATUSES:
        return [*out, f"unknown status {status}"]
    if status == "open":
        return out + [f"an open point has no {k}" for k in sorted(row.keys() - {"id", "status", "before"} - (row.keys() - ROW_KEYS))]
    proofs, why = row.get("proof", []), row.get("why")
    if not isinstance(proofs, list) or len(proofs) > MOST_PROOFS:
        return [*out, f"proof is a list of at most {MOST_PROOFS}"]
    if not isinstance(why, str) or not why.strip():
        out.append("why is empty")
    if not proofs and status != "fail":
        out.append(f"{status} without a proof")
    out += [p for p in (proof_problem(one, tree, exact) for one in proofs) if p]
    copied = sum(len(one.partition(" | ")[2]) for one in proofs if isinstance(one, str))
    if copied + len(str(why or "")) > LONGEST:
        out.append(f"why and the copied words are longer than {LONGEST} characters together")
    if not isinstance(row.get("by"), str) or not row["by"].strip():
        out.append("by is empty")
    out += [p for p in [date_problem(row.get("date"))] if p]
    reason = row.get("reason")
    if status != "n/a":
        if reason is not None:
            out.append("only n/a has a reason")
        return out
    later = LATER.match(reason) if isinstance(reason, str) else None
    if later:
        state = features.get(later.group(1))
        if state is None:
            out.append(f"{later.group(1)} is no feature of feature-order.json")
        elif state in ("done", "retired"):
            out.append(f"{later.group(1)} is {state}, so the point cannot wait for it")
    elif reason not in REASONS:
        out.append(f"the reason of n/a is one of {', '.join(REASONS)} or 'later: FEAT-NNN'")
    elif reason == "own-decision" and not any(DECISION.search(str(one).partition(":")[0]) for one in proofs):
        out.append("own-decision needs a proof in a folder adr/")
    elif reason == "case-not-present" and not CASE.search(text):
        out.append("case-not-present is only for a point whose own text begins a case with when, if or where")
    return out


def people(row):
    for one in [row, *row.get("before", [])]:
        yield one.get("by") or ""
        yield one.get("second", {}).get("by") or ""


def round_of(rows):
    """0, 1 or 2: the last round that answered or read one of these points."""
    names = [name for row in rows for name in people(row)]
    return 2 if any(ROUND_2.match(n) for n in names) else int(any(ROUND_1.match(n) for n in names))


def to_read(answers):
    """What round 2 reads: every n/a, every correction of the builder, every fifth pass. The open points are answered anew."""
    passes = [r["id"] for r in answers if r["status"] == "pass" and r["by"] != BUILDER]
    return [r["id"] for r in answers if r["status"] == "n/a" or r.get("by") == BUILDER or r["id"] in passes[::5]]


def not_read(answers):
    """What nobody read, although round 2 is over."""
    out = []
    for row in answers:
        by_builder = row.get("by") == BUILDER  # after round 2 a pass needs a program as proof; a pass turned into a fail is only stricter
        last_repair = by_builder and (round_of(row.get("before", [])) == 2 or row["status"] == "fail")
        if (row["status"] == "n/a" or row.get("by") == BUILDER) and not (row.get("second") or last_repair or ROUND_2.match(row["by"])):
            out.append(row["id"])
    first = [
        one for row in answers for one in [row, *row.get("before", [])]
        if one["status"] == "pass" and ROUND_1.match(one["by"]) and (one is row or "second" in one)
    ]
    if first and 5 * sum("second" in r for r in first) < len(first):
        out.append("every fifth pass")
    return out


def second_problems(row):
    second = row.get("second")
    if second is None:
        return []
    if not isinstance(second, dict) or not second.keys() <= {"by", "date", "agrees", "why"} or not isinstance(second.get("agrees"), bool):
        return ["second holds by, date, agrees (true or false) and, when false, why"]
    out = [p for p in [date_problem(second.get("date"))] if p]
    if not second.get("by") or second.get("by") == row.get("by"):
        out.append("the second reader is the one who wrote the answer")
    if not second["agrees"] and not str(second.get("why") or "").strip():
        out.append("the second reader does not agree and gives no reason")
    return out


def state_of(answers, tab_round):
    waiting = [r for r in answers if r["status"] == "open"]
    if len(waiting) == len(answers) and not any(r.get("before") for r in answers):
        return "open"
    if tab_round < 2:
        if any(not r.get("before") for r in waiting):
            return "round 1"
        return "repairs" if waiting or any(r["status"] == "fail" for r in answers) else "ready for round 2"
    if waiting or any(r.get("second", {}).get("agrees") is False for r in answers):
        return "last repairs"
    return "finished, points left" if any(r["status"] == "fail" for r in answers) else "closed"


def known_roots():
    return load(ROOTS)["roots"] if ROOTS.exists() else {}


def known_tabs():
    found = load(ROOTS).get("tabs", {}) if ROOTS.exists() else {}
    return {tab: said if isinstance(said, dict) else {} for tab, said in found.items()}


def save_roots(roots, tabs=None):
    head = {"id": "kit-audit-roots", "title": "Kit audit: the roots of the open points, and the words of the final pages", **rv.split(next_version(ROOTS))}
    kept = {**head, "status": "finished", "owner": rt.OWNER, "updatedOn": today(), "tabs": known_tabs() if tabs is None else tabs, "roots": roots}
    ROOTS.write_text(json.dumps(kept, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def hard_words(text):
    """What a person without computer studies would not understand."""
    out = [f"{len(one.split())} words in one sentence: {one}" for one in re.split(r"(?<=[.?!:])\s+", text) if len(one.split()) > 15]
    return out + [f"no word for this page: {m.group()}" for m in HARD.finditer(text)]


def row_problems_of_table(one):
    """A line of the table of repairs: its cells, and one explanation under it."""
    row, out = one.get("row"), []
    if not isinstance(row, dict) or row.keys() != REPAIR_ROW.keys() or not all(str(text).strip() for text in row.values()):
        out.append(f"the row for the table needs {', '.join(REPAIR_ROW)}")
    if not str(one.get("explain") or "").strip():
        out.append("explain is empty: one line under the topic says what it is")
    return out


def words_problems(root_words):
    if not isinstance(root_words, dict):
        return ["the words for the Developer are missing"]
    out = [f"{k} is empty" for k in WORDS if not str(root_words.get(k) or "").strip()]
    out += [f"{k} is no part of the words" for k in root_words if k not in {*WORDS, "leave", "yes", "row", "explain"}]
    row = {}
    if not root_words.get("leave"):
        out += row_problems_of_table(root_words)
        row = root_words["row"] if isinstance(root_words.get("row"), dict) else {}
    texts = [text for k, text in root_words.items() if k not in ("leave", "row", "explain")] + list(row.values())
    return out + [one for text in texts for one in hard_words(str(text))]


def check_record(name, record, key, sub, present, commits, features, tab_round):
    problems, roots, texts = [], known_roots(), texts_of(sub)
    want = {k: v for k, v in new_record(key, sub).items() if k not in ("version", "updatedOn", "answers")}
    problems += [f"{name}: {k} is {record.get(k)!r}, not {v!r}" for k, v in want.items() if record.get(k) != v]
    answers = record.get("answers", [])
    if [r.get("id") for r in answers] != ids_of(sub):
        problems.append(f"{name}: the ids are not those of the kit, each once and in order")
        return problems
    for row in answers:
        found = row_problems(row, present, features, False, texts[row["id"]]) + second_problems(row)
        if "root" in row and (row["status"] != "fail" or row["root"] not in roots):
            found.append("a root stands only at a fail and is one of roots.json")
        if row["status"] != "open":
            commit = str(row.get("commit"))
            if not COMMIT.match(commit):
                found.append("the commit is no full commit number")
            else:
                if commit not in commits:
                    commits[commit] = Tree(commit) if git("merge-base", "--is-ancestor", commit, "HEAD") is not None else None
                if commits[commit] is None:
                    found.append(f"the commit {commit[:9]} is not in this branch")
                else:
                    found += [p for p in (proof_problem(one, commits[commit], True) for one in row.get("proof", []) if isinstance(one, str) and PROOF.match(one)) if p]
            found += name_problems(row)
        problems += [f"{name} {row['id']}: {p}" for p in dict.fromkeys(found)]
    if tab_round == 2:
        problems += [f"{name} {one}: not read in round 2" for one in not_read(answers)]
    return problems


def name_problems(row):
    by, before = str(row.get("by")), row.get("before", [])
    if by != BUILDER:
        out = [] if ROUND_1.match(by) or ROUND_2.match(by) else ["by is the name of a part, like tab01-1 or tab01-r2-1, or builder"]
        return out + (["a repaired point is answered by another auditor than before"] if before and before[-1].get("by") == by else [])
    if not before:
        return ["the builder only corrects an answer, the first one comes from an auditor"]
    names = [str(one).partition(":")[0] for one in row.get("proof", [])]
    old = before[-1]
    moved = old["status"] == "pass" and old.get("second", {}).get("agrees") is not False and {str(o).partition(":")[0] for o in old["proof"]} >= set(names)
    if round_of(before) == 2 and not moved and row["status"] == "pass" and not any(PROVED_BY_PROGRAM.search(one) for one in names):
        return ["after round 2 a pass of the builder needs a test or a check as proof"]
    return []


def tab_rounds(found):
    rows = {}
    for key, record in found.items():
        rows.setdefault(key[:2], []).extend(record.get("answers", []))
    return {tab: round_of(one) for tab, one in rows.items()}


def records():
    return {key: (file_of(key, sub), sub) for key, sub in subtabs().items()}


def check():
    problems, wanted, commits, present, features = [], records(), {}, Tree(), built_features()
    names = {path.name for path, _ in wanted.values()} | {PAGE.name, FACTS.name, HISTORY.name, ROOTS.name}
    names |= {report_file(sub["tab"]).name for _, sub in wanted.values()}
    problems += [f"{p.name}: no subtab of the kit has this file" for p in sorted(HOME.glob("*")) if p.name not in names]
    found = {}
    for key, (path, sub) in wanted.items():
        if not path.exists():
            problems.append(f"{path.name}: missing")
            continue
        try:
            found[key] = load(path)
        except ValueError:
            problems.append(f"{path.name}: is no JSON")
            continue
    rounds = tab_rounds(found)
    for key, record in found.items():
        problems += check_record(wanted[key][0].name, record, key, wanted[key][1], present, commits, features, rounds[key[:2]])
    problems += [f"roots.json {name}: {one}" for name, root_ in known_roots().items() for one in words_problems(root_.get("words"))]
    problems += [f"roots.json main tab {tab}: {one}" for tab, said in known_tabs().items() for one in tab_problems(said)]
    last_pages = {tab: said["final"] for tab, said in known_tabs().items() if said.get("final")}
    wrong = [f"roots.json main tab {tab}: {one}" for tab, final in last_pages.items() for one in final_problems(final, points_of(tab, found, wanted))]
    if wrong:  # the page cannot be built from it
        print("\n".join([*problems, *wrong]))
        return 1
    corrections = [f"{key} {r['id']}" for key, record in found.items() for r in record["answers"] if is_corrected(r)]
    problems += [f"{one}: the corrected answer has no words for the Developer" for one in corrections if one not in known_tabs().get(one[:2], {}).get("corrected", {})]
    if not problems:
        problems += [f"{path.name} is old: run kit_audit.py page" for path, text in pages(found, wanted).items() if not path.exists() or path.read_text(encoding="utf-8") != text]
    for p in problems:
        print(p)
    for one in due({tab for tab, number in rounds.items() if number}):
        print(f"::warning title=An open point of the audit is due::{one}" if os.environ.get("GITHUB_ACTIONS") else one)   # GitHub shows it on the page of the run
    points = sum(len(ids_of(sub)) for _, sub in wanted.values())
    print(f"kit audit: {len(wanted)} subtabs, {points} points, {len(problems)} problems")
    return 1 if problems else 0


def write():
    HOME.mkdir(parents=True, exist_ok=True)
    made = 0
    for key, (path, sub) in records().items():
        if not path.exists():
            save(path, new_record(key, sub))
            made += 1
    print(f"kit audit: {made} new answer files")
    return page()


def cut(groups, parts):
    """Whole groups in the order of the kit, so that the largest part is as small as possible."""
    sizes = [len(g[2]) for g in groups]

    def split(limit):
        out, room = [[]], limit
        for group, size in zip(groups, sizes, strict=True):
            if size > room:
                out.append([])
                room = limit
            out[-1].append(group)
            room -= size
        return out

    limit = max(sizes)
    while len(split(limit)) > parts:
        limit += 1
    return split(limit)


def questions(tab, parts, folder, *extra, last=False):
    wanted, groups = records(), []
    asked = {one: tuple(one.split(":", 1)) for one in extra}
    if unknown := [one for one, at in asked.items() if len(at) != 2 or at[0] not in wanted or wanted[at[0]][1]["tab"] != tab or at[1] not in ids_of(wanted[at[0]][1])]:
        print(f"no point of main tab {tab}: {', '.join(unknown)}")
        return 1
    records_of_tab = {key: load(path) for key, (path, sub) in wanted.items() if sub["tab"] == tab}
    rows = [r for record in records_of_tab.values() for r in record["answers"]]
    if round_of(rows) == 2:
        print(f"main tab {tab} had its round 2; there is no third round")
        return 1
    if last != (not any(r["status"] == "open" and not r.get("before") for r in rows)):
        print("round 1 is not complete" if last else "round 1 is complete; the next one is round2")
        return 1
    for key, record in records_of_tab.items():
        sub, answers = wanted[key][1], {r["id"]: r for r in record["answers"]}
        chosen = {i for i, r in answers.items() if r["status"] == "open"}
        if last:
            chosen |= {*to_read(record["answers"]), *(i for k, i in asked.values() if k == key)}
        for group in sub["groups"]:
            points = [p for p in group["points"] if p["id"] in chosen]
            if points:
                groups.append((key, group["name"], points, answers))
    if not groups:
        print("nothing to ask")
        return 1
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    kind = f"tab{tab}-{'r2-' if last else ''}"
    for number, part in enumerate(cut(groups, int(parts)), 1):
        name = f"{kind}{number}"
        file = (folder / f"{name}.json").resolve()
        text = [f"# Your points: {sum(len(g[2]) for g in part)}", "", f"Your answer file: `{file}`. It holds these points already; fill it, add none.", ""]
        rows = {}
        shown = None
        for key, title, points, answers in part:
            if key != shown:
                text += [f"## {key} {wanted[key][1]['title']}", "", f"Kit file: `tools/workshop-kit/{wanted[key][1]['checklist']}`, subtab `{wanted[key][1]['subtab']}`", ""]
                shown = key
            text += [f"### {title}", ""]
            for p in points:
                text.append(f"- **{p['id']} {p['title']}** {p['condition']}")
                old = answers[p["id"]]
                if old["status"] == "open" and old.get("before"):
                    text.append(f"  - REPAIRED, answer it anew. Before: `{old['before'][-1]['status']}` {old['before'][-1]['why']}")
                if old["status"] != "open":
                    text.append(f"  - READ this answer: `{old['status']}` {old.get('reason', '')} {old['why']}")
                    text += [f"  - Proof: `{one}`" for one in old.get("proof", [])]
                    rows.setdefault(key, []).append({"id": p["id"], "agrees": None, "why": ""})
                else:
                    rows.setdefault(key, []).append({"id": p["id"], "status": "open"})
            text.append("")
        (folder / f"{name}.md").write_text("\n".join(text), encoding="utf-8")
        filled = {"by": name, "answers": rows}
        file.write_text(json.dumps(filled, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{name}: {sum(len(g[2]) for g in part)} points in {len(part)} groups")
    for one in due({tab}):
        if f": main tab {tab} " in one:
            print(one)
    return 0


def part_problems(part, tree, features):
    """(problems, how many points are still open) of one filled part."""
    problems, still_open, known = [], 0, subtabs()
    if not str(part.get("by") or "").strip():
        problems.append("by is empty")
    for key, rows in part.get("answers", {}).items():
        if key not in known:
            problems.append(f"{key}: no subtab of the kit")
            continue
        ids, texts = [r.get("id") for r in rows], texts_of(known[key])
        if len(set(ids)) != len(ids) or not set(ids) <= set(ids_of(known[key])):
            problems.append(f"{key}: a point stands twice or is not in the kit")
        for row in rows:
            where = f"{key} {row.get('id')}"
            if "agrees" in row:
                still_open += row.get("agrees") is None
                if row.keys() != {"id", "agrees", "why"} or row["agrees"] not in (True, False, None):
                    problems.append(f"{where}: a read answer has id, agrees and why")
                if row.get("agrees") is False and not str(row.get("why") or "").strip():
                    problems.append(f"{where}: agrees is false and why is empty")
                continue
            still_open += row.get("status") == "open"
            if row.get("status") != "open":
                full = {**row, "by": part.get("by"), "date": today()}
                problems += [f"{where}: {p}" for p in row_problems(full, tree, features, True, texts.get(row.get("id"), ""))]
    return problems, still_open


def today():
    return datetime.datetime.now(datetime.UTC).date().isoformat()


def part(path):
    problems, still_open = part_problems(load(path), Tree(), built_features())
    for p in problems:
        print(p)
    print(f"{Path(path).name}: {still_open} open, {len(problems)} problems")
    return 1 if problems or still_open else 0


def take(given, paths):
    commit = (git("rev-parse", "--verify", "--quiet", f"{given}^{{commit}}") or "").strip()
    if not commit:
        print(f"{given} is no commit")
        return 1
    tree, features, wanted, bad = Tree(commit), built_features(), records(), 0
    for path in paths:
        filled = load(path)
        problems, still_open = part_problems(filled, tree, features)
        for key, rows in filled["answers"].items():
            if key not in wanted or problems:
                continue
            target = load(wanted[key][0])
            at = {r["id"]: n for n, r in enumerate(target["answers"])}
            for row in rows:
                old = target["answers"][at[row["id"]]]
                if "agrees" in row:
                    if old["status"] == "open" or old.get("by") == filled["by"]:
                        problems.append(f"{key} {row['id']}: nothing to read, or read by the one who wrote it")
                elif row["status"] != "open" and old["status"] != "open" and filled["by"] != BUILDER:
                    problems.append(f"{key} {row['id']}: has an answer already")
        if problems:
            bad += 1
            for p in problems:
                print(f"{Path(path).name}: {p}")
            print(f"{Path(path).name}: NOT taken")
            continue
        for key, rows in filled["answers"].items():
            record = load(wanted[key][0])
            if filled["by"] == BUILDER:
                reopen_rows(record, {r["id"] for r in rows if r["status"] != "open"})
            at = {r["id"]: r for r in record["answers"]}
            for row in rows:
                if "agrees" in row:
                    if row["agrees"] is not None:
                        note = {"by": filled["by"], "date": today(), "agrees": row["agrees"]}
                        at[row["id"]]["second"] = note if row["agrees"] else {**note, "why": row["why"]}
                elif row["status"] != "open":
                    at[row["id"]].update({**row, "by": filled["by"], "date": today(), "commit": commit})
            save(wanted[key][0], record)
        print(f"{Path(path).name}: taken, {still_open} points still open")
    page()
    return 1 if bad else 0


def reopen_rows(record, ids):
    for row in record["answers"]:
        if row["id"] in ids and row["status"] != "open":
            old = {k: v for k, v in row.items() if k not in ("id", "before")}
            before = row.get("before", [])
            before = before if before[-1:] == [old] else [*before, old]
            point = row["id"]
            row.clear()
            row.update({"id": point, "status": "open", "before": before})


def reopen(name, ids):
    path = HOME / Path(name).name
    record = load(path)
    if unknown := set(ids) - {r["id"] for r in record["answers"]}:
        print(f"{path.name} has no {', '.join(sorted(unknown))}")
        return 1
    reopen_rows(record, set(ids))
    save(path, record)
    print(f"{path.name}: {len(set(ids))} points open again")
    return page()


def root(name, text, points):
    wanted, chosen = records(), {}
    for one in points:
        key, _, point = one.partition(":")
        rows = {r["id"]: r for r in load(wanted[key][0])["answers"]} if key in wanted else {}
        if rows.get(point, {}).get("status") != "fail":
            print(f"{one} is no fail")
            return 1
        chosen.setdefault(key, set()).add(point)
    if name != slug(name) or not text.strip():
        print("the name of a root is written like-this, and its text says what is missing")
        return 1
    for key, ids in chosen.items():
        record = load(wanted[key][0])
        for row in record["answers"]:
            if row["id"] in ids:
                row["root"] = name
        save(wanted[key][0], record)
    save_roots({**known_roots(), name: {"repairs": [], **known_roots().get(name, {}), "existed": text.strip()}})
    print(f"{name}: {len(points)} points")
    return page()


def is_last(last):
    if last.keys() != LAST_WORDS or len(last["advice"]) != 2:
        return False
    lines = [line for _, some in [*last["groups"], last["needs"]] for line in some]
    return all(len(line) == 5 and isinstance(line[1], int) and all(str(cell).strip() for cell in line) for line in lines)


def tab_problems(said):
    """The words that belong to a whole main tab."""
    if not isinstance(said, dict) or said.keys() - {"last", "final"} != TAB_WORDS or not said["stays"]:
        return [f"the words of the tab are {', '.join(sorted(TAB_WORDS))}"]
    if out := [problem for one in said["extra"] for problem in row_problems_of_table(one)]:
        return out
    if (final := said.get("final")) is not None and not is_final(final):
        return [f"the last page has {', '.join(sorted(FINAL_WORDS))}; a line has {', '.join(sorted(LINE_WORDS))}"]
    if (last := said.get("last")) is not None and not is_last(last):
        return [f"the last repairs are {', '.join(sorted(LAST_WORDS))}; a line has a topic, its points, from, to and the change"]
    texts = [said["note"], said["stays"], *said["corrected"].values()]
    return [one for text in texts for one in hard_words(text)]


def words(tab, path):
    given, roots = load(path), known_roots()
    out = tab_problems(given.get("tab"))
    out += [f"{name} is no known root" for name in given["roots"] if name not in roots]
    out += [f"{name}: {one}" for name, one_root in given["roots"].items() for one in words_problems(one_root)]
    if out:
        print("\n".join(out))
        return 1
    for name, one_root in given["roots"].items():
        roots[name]["words"] = one_root
    save_roots(roots, {**known_tabs(), tab: given["tab"]})
    print(f"main tab {tab}: the words of {len(given['roots'])} roots")
    return page()


def repaired(name, changed, given):
    roots = known_roots()
    commit = (git("rev-parse", "--verify", "--quiet", f"{given}^{{commit}}") or "").strip()
    files = (git("show", "--format=", "--name-only", commit) or "").split("\n") if commit else []
    files = [f for f in files if f and not f.startswith("docs/reviews/kit-audit/")]
    if name not in roots or not changed.strip() or not files:
        print("a repair needs a known root, words that say what changed, and a commit that changed files")
        return 1
    if hard := hard_words(changed):
        print("\n".join(hard))
        return 1
    roots[name]["repairs"].append({"changed": changed.strip(), "commit": commit, "files": files})
    save_roots(roots)
    print(f"{name}: repair written down, {len(files)} files")
    return page()


def lost():
    tree, count = Tree(), 0
    for path, _ in records().values():
        record = load(path)
        gone = {r["id"] for r in record["answers"] if any(proof_problem(p, tree, False) for p in r.get("proof", []))}
        if gone:
            reopen_rows(record, gone)
            save(path, record)
            count += len(gone)
            print(f"{path.name}: {', '.join(sorted(gone))}")
    print(f"kit audit: {count} points open again, because their words are gone")
    return page()


def ask_github(*args):
    done = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(done.stdout)


def facts():
    repo = ask_github("repo", "view", "--json", "nameWithOwner")["nameWithOwner"]
    settings = ask_github("api", f"repos/{repo}")
    keep = ("private", "default_branch", "allow_merge_commit", "allow_squash_merge", "allow_rebase_merge", "delete_branch_on_merge", "security_and_analysis")
    rules = [ask_github("api", f"repos/{repo}/rulesets/{r['id']}") for r in ask_github("api", f"repos/{repo}/rulesets")]
    pulls = ask_github("pr", "list", "--state", "merged", "--limit", "200", "--json", "number,title,createdAt,mergedAt,labels,closingIssuesReferences,reviews")
    issues = ask_github("issue", "list", "--state", "all", "--limit", "300", "--json", "number,title,state,labels,createdAt,closedAt,closedByPullRequestsReferences")
    runs = [
        {"workflow": name, "last": ask_github("run", "list", "--workflow", name, "--limit", "5", "--json", "databaseId,event,conclusion,createdAt")}
        for name in sorted(p.name for p in (ROOT / ".github/workflows").glob("*.yml"))
    ]

    def names(rows, key="name"):
        return [r[key] for r in rows]

    sections = {
        "settings": [{k: settings.get(k)} for k in keep],
        "automated_security_fixes": [ask_github("api", f"repos/{repo}/automated-security-fixes")],
        "rulesets": [
            {"name": r["name"], "enforcement": r["enforcement"], "branches": r["conditions"]["ref_name"]["include"], "bypass_actors": len(r.get("bypass_actors") or []), "rule": rule}
            for r in rules for rule in r["rules"]
        ],
        "workflow_runs": runs,
        "merged_pull_requests": [
            {**p, "labels": names(p["labels"]), "closingIssuesReferences": names(p["closingIssuesReferences"], "number"), "reviews": len(p["reviews"])} for p in pulls
        ],
        "issues": [
            {**i, "labels": names(i["labels"]), "closedByPullRequestsReferences": names(i["closedByPullRequestsReferences"], "number")} for i in issues
        ],
    }
    write_facts(FACTS, "facts", "facts-read-from-github", "The last 200 merged pull requests and 300 issues, the rules and the settings of the repository; one fact in each line", sections)
    return 0


def write_facts(path, command, suffix, note, sections):
    known = re.match(r"^0\.(\d+)\.0", rv.joined(load(path)) or "") if path.exists() else None
    head = {
        "id": f"kit-audit-{path.stem}", "title": f"Kit audit: {path.stem}", **rv.split(f"0.{int(known.group(1)) + 1 if known else 1}.0+{suffix}"),
        "status": "finished", "owner": rt.OWNER, "updatedOn": today(),
        "generated_by": f"tools/build-plan/kit_audit.py {command}", "read_on": today(), "note": note,
    }
    body = [f' "{name}": [\n  ' + ",\n  ".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n ]" for name, rows in sections.items()]
    path.write_text(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ",\n" + ",\n".join(body) + "\n}\n", encoding="utf-8")
    print(f"kit audit: {sum(map(len, sections.values()))} facts in {path.name}")


def history():
    folders, large, files = {}, [], 0
    for line in git("ls-tree", "-r", "-l", "-z", "HEAD").split("\0"):
        if not line:
            continue
        info, name = line.split("\t", 1)
        size = info.split()[3]
        files += 1
        folder = name.rpartition("/")[0] or "."
        folders[folder] = folders.get(folder, 0) + 1
        if size.isdigit() and int(size) >= 1_000_000:
            large.append({"file": name, "bytes": int(size)})
    tags = [dict(zip(("tag", "kind", "date"), one.split("|"), strict=True)) for one in git("for-each-ref", "refs/tags", "--sort=-creatordate", "--format=%(refname:short)|%(objecttype)|%(creatordate:short)").splitlines()]
    commits = []
    for one in git("log", "-300", "--no-merges", "--format=%x1e%h%x1f%as%x1f%s%x1f%(trailers:key=Co-Authored-By,valueonly,separator=%x2C)%x1f%(trailers:key=Approved-change,valueonly)", "--shortstat").split("\x1e")[1:]:
        number, day, subject, rest = one.split("\x1f", 3)
        helper, _, tail = rest.partition("\x1f")
        approved, _, stat = tail.partition("\n")
        commits.append({
            "commit": number, "date": day, "subject": subject, "helper": re.sub(r"\s*<[^>]*>", "", helper).strip(),
            "approved": approved.strip(), "size": " ".join(stat.split()),
        })
    write_facts(HISTORY, "history", "facts-read-from-git", "Read at the commit below; a folder that is missing here has no file in Git; one fact in each line", {
        "read_at": [{"commit": git("rev-parse", "HEAD").strip(), "tracked_files": files, "folders": len(folders), "tags": len(tags)}],
        "large_files": large, "tags": tags, "folders": [{"folder": k, "files": v} for k, v in sorted(folders.items())], "last_300_commits_without_merges": commits,
    })
    return 0


STYLE = """
:root{color-scheme:light dark;--ink:#1c2733;--soft:#5b6875;--line:#d8dee5;--back:#fbfcfd;--pass:#2f7d5b;--later:#8a6d1f;--na:#6d7f92;--fail:#b3402f;--open:#e4e9ee}
@media (prefers-color-scheme:dark){:root{--ink:#e6ebf0;--soft:#9aa7b4;--line:#2f3a45;--back:#12181f;--pass:#58b88c;--later:#d0ad4e;--na:#8da0b3;--fail:#e4796a;--open:#2a343e}}
body{font:16px/1.5 system-ui,sans-serif;color:var(--ink);background:var(--back);max-width:68rem;margin:0 auto;padding:2rem 1rem 4rem}
h1{font-size:1.7rem;margin:0}h2{font-size:1.15rem;margin:2.2rem 0 .6rem}p{color:var(--soft);margin:.3rem 0 1rem}
.wide{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:.45rem .6rem;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left;white-space:normal}th{font-weight:600;color:var(--soft);font-size:.85rem}
.bar{display:flex;height:.6rem;min-width:9rem;background:var(--open);border-radius:.2rem;overflow:hidden}
.bar i{display:block}.pass{background:var(--pass)}.na{background:var(--na)}.later{background:var(--later)}.fail{background:var(--fail)}
""".strip()


def counted(answers):
    out = dict.fromkeys(("pass", "n/a", "later", "fail", "open"), 0)
    for row in answers:
        out["later" if LATER.match(str(row.get("reason"))) and row["status"] == "n/a" else row["status"]] += 1
    return out


def table(head, rows):
    cells = "".join(f"<th>{html.escape(h)}</th>" for h in head)
    body = "\n".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="wide"><table><thead><tr>{cells}</tr></thead><tbody>\n{body}\n</tbody></table></div>'


def page_text(found, wanted):
    tabs, work, repairs, reasons, roots = {}, [], [], {}, {}
    group_of = {point: name for said in known_tabs().values() for point, name in groups_of(said.get("final") or {}).items()}
    rounds = tab_rounds(found)
    for key, (_, sub) in wanted.items():
        answers = found[key]["answers"]
        state, numbers = state_of(answers, rounds[sub["tab"]]), counted(answers)
        tab = tabs.setdefault(sub["tab"], {"subtabs": 0, "closed": 0, "left": 0, **dict.fromkeys(numbers, 0)})
        tab["subtabs"] += 1
        tab["closed"] += state == "closed"
        tab["left"] += state == "finished, points left"
        for k, v in numbers.items():
            tab[k] += v
        if state not in ("open", "closed"):
            work.append([html.escape(f"{key} {sub['title']}"), state, *numbers.values()])
        for row in answers:
            if row["status"] == "fail" or row.get("second", {}).get("agrees") is False:
                issue = f"#{row['issue']}" if row.get("issue") else "no issue yet"
                repairs.append([html.escape(f"{key} {row['id']}: {row['why']}"), html.escape(group_of.get(f"{key} {row['id']}", "")), html.escape(row.get("root", "")), issue])
                roots.setdefault(row.get("root", ""), []).append(f"{key} {row['id']}")
            if row["status"] == "n/a":
                reasons.setdefault(REASONS.get(row["reason"], row["reason"]), []).append(f"{key} {row['id']}")
    total = {k: sum(t[k] for t in tabs.values()) for k in next(iter(tabs.values()))}

    def line(name, t):
        points = sum(t[k] for k in ("pass", "n/a", "later", "fail", "open"))
        parts = "".join(f'<i class="{c}" style="width:{100 * t[k] / points:.2f}%"></i>' for k, c in (("pass", "pass"), ("n/a", "na"), ("later", "later"), ("fail", "fail")) if t[k])
        return [name, f"{t['closed']} of {t['subtabs']}", t["left"], points, t["pass"], t["n/a"], t["later"], t["fail"], t["open"], f'<div class="bar">{parts}</div>']

    rows = [line(f"{int(tab)} {TAB_NAMES[tab]}", t) for tab, t in sorted(tabs.items())] + [line("<strong>All</strong>", total)]
    head = ("Main tab", "Subtabs closed", "Finished, points left", "Points", "Pass", "N/a", "Later", "Fail", "Open", "")
    out = [
        "<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Audit of the tools kit</title>", f"<style>{STYLE}</style>", "</head>", "<body>", "<h1>Audit of the tools kit</h1>",
        f"<p>Kit {kit_version()}. Written by tools/build-plan/kit_audit.py. “Later” points wait for a feature that is not built yet and are not closed.</p>",
        table(head, rows),
        "<h2>Subtabs in work or with points left</h2>",
        table(("Subtab", "State", "Pass", "N/a", "Later", "Fail", "Open"), work) if work else "<p>None.</p>",
        "<h2>Fails by root</h2>",
        table(("Root", "Number"), [[f"<strong>{html.escape(r or 'own cause or not sorted yet')}</strong> {html.escape(known_roots().get(r, {}).get('existed', ''))}", len(p)] for r, p in sorted(roots.items(), key=lambda one: -len(one[1]))]) if roots else "<p>None.</p>",
        "<h2>Every fail</h2>", table(("Point", "Why it is not good yet", "Root", "Issue"), repairs) if repairs else "<p>None.</p>",
        "<h2>Points that do not apply</h2>",
        table(("Reason", "Number", "Points"), [[html.escape(r), len(p), f'<span style="white-space:normal">{html.escape(", ".join(p))}</span>'] for r, p in sorted(reasons.items())]) if reasons else "<p>None.</p>",
        "</body>", "</html>", "",
    ]
    return "\n".join(out)


def report_file(tab):
    return HOME / f"report-{tab}.html"


def last_root(row):
    return next((one["root"] for one in [row, *reversed(row.get("before", []))] if one.get("root")), "")


REPORT_STYLE = """
:root{color-scheme:light dark;--ink:#1b2a3a;--soft:#566475;--line:#d5dce4;--back:#fff;--red:#fbe3df;--green:#dcf1e4}
@media (prefers-color-scheme:dark){:root{--ink:#e7ecf1;--soft:#a3afbc;--line:#33404d;--back:#11171d;--red:#4a2622;--green:#1d4030}}
body{font:21px/1.5 system-ui,sans-serif;color:var(--ink);background:var(--back);max-width:70rem;margin:0 auto;padding:2.5rem 1.5rem}
h1{font-size:2.1rem;line-height:1.2;margin:0 0 2rem}h2{font-size:1.5rem;margin:0 0 1rem}p{margin:1.8rem 0 0}
table{border-collapse:collapse;width:100%}th,td{padding:.9rem 1rem;border:1px solid var(--line);text-align:left;vertical-align:top}
thead th{color:var(--soft);font-weight:600}td.old{background:var(--red)}td.new{background:var(--green)}td:last-child{font-weight:700}
@media (max-width:44rem){body{font-size:17px;padding:1.2rem .7rem}th,td{padding:.5rem}}
""".strip()


LAST_STYLE = """
:root{--ink:#1b2a3a;--soft:#566475;--line:#d5dce4;--red:#fbe3df;--green:#dcf1e4;--blue:#e7edfb}
body{font:17px/1.45 system-ui,sans-serif;color:var(--ink);background:#fff;max-width:84rem;margin:0 auto;padding:2rem 1.5rem}
h1{font-size:1.9rem;margin:0 0 .4rem}h2{font-size:1.35rem;margin:2.4rem 0 .7rem}p{margin:.3rem 0}
table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{padding:.65rem .75rem;border:1px solid var(--line);text-align:left;vertical-align:top;overflow-wrap:break-word}
thead th{color:var(--soft);font-weight:600}.n{width:2.6rem;text-align:center}.t{width:12.5rem}.p{width:4.4rem;text-align:center}
.old{background:var(--red)}.new{background:var(--green)}.do{background:var(--blue)}.s{width:auto;max-width:34rem}
""".strip()


FINAL_STYLE = """
.four{display:flex;gap:1rem;flex-wrap:wrap}.four p{border:1px solid var(--line);padding:.5rem 1rem;margin:.6rem 0}.four b{display:block;font-size:1.9rem}
.r{width:8rem}h3{font-size:1.1rem;margin:1.6rem 0 .5rem}
""".strip()


PHONE_STYLE = """
body{padding:1.2rem .7rem}.four{display:grid;grid-template-columns:1fr 1fr;gap:.6rem}.four p{margin:0}
thead{display:none}table,tbody,tr,th,td{display:block;width:auto}tr{border:1px solid var(--line);margin:0 0 .8rem}
tbody th,td{border:0;padding:.45rem .7rem}td.n{width:auto;text-align:left;color:var(--soft);padding-bottom:0}
td::before{display:block;color:var(--soft);font-size:.85rem;font-weight:600}
""".strip()


def groups_of(final):
    """point -> the name of its group."""
    return {one["point"]: group["name"] for group in final.get("reasons", []) for one in group["points"]}


def last_page(last, answers):
    """The page of a main tab after round 2: from, to and the change of every open line. The numbers come from the answers."""
    cell, number = html.escape, itertools.count(1)
    good, fits_not, left = (sum(row["status"] == one for rows in answers for row in rows) for one in ("pass", "n/a", "fail"))
    out = [
        "<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{cell(last['title'])}</title>", f"<style>{LAST_STYLE}</style>", "</head>", "<body>", f"<h1>{cell(last['title'])}</h1>",
        f"<p>{sum(map(len, answers))} checkpoints: {good} good, {fits_not} do not fit our app, <b>{left} open</b>. "
        "Measured only against the industrial standard in your checklist. Nothing of this list is changed yet.</p>",
        '<p>"Part" means software from other makers that we use.</p>',
    ]
    for name, lines in [*last["groups"], last["needs"]]:
        change = "What it needs" if name == last["needs"][0] else "What we change"
        out += [
            f"<h2>{cell(name)}</h2>",
            '<table><thead><tr><th class="n"></th><th class="t">Topic</th><th>From: today</th><th>To: the checklist wants</th>'
            f'<th>{change}</th><th class="p">Points</th></tr></thead><tbody>',
        ]
        for topic, points, now, wanted, repair in lines:
            out.append(
                f'<tr><td class="n">{next(number)}</td><th>{cell(topic)}</th><td class="old">{cell(now)}</td>'
                f'<td class="new">{cell(wanted)}</td><td class="do">{cell(repair)}</td><td class="p">{points or "extra"}</td></tr>'
            )
        out.append("</tbody></table>")
    first, rest = map(cell, last["advice"])
    return "\n".join([*out, "<h2>My recommendation</h2>", f"<p><b>{first}</b> {rest}</p>", "</body>", "</html>", ""])


def is_final(final):
    if not isinstance(final, dict) or final.keys() != FINAL_WORDS:
        return False
    reasons = [one for group in final["reasons"] if isinstance(group, dict) for one in group.get("points", [])]
    parts = ((final["lines"], LINE_WORDS), (final["reasons"], GROUP_WORDS), (reasons, REASON_WORDS))
    parts += (([one.get("closes") for one in reasons if isinstance(one, dict)], CLOSES_WORDS),)
    return all(isinstance(one, dict) and one.keys() == keys for rows, keys in parts for one in rows)


def reason_problems(groups, rows):
    """Every point that is not good has exactly one reason, and a good one has none."""
    names, given = [group["name"] for group in groups], [one for group in groups for one in group["points"]]
    points = [one["point"] for one in given]
    out = [f"the group {name} stands twice" for name in sorted({n for n in names if names.count(n) > 1})]
    out += [f"the group {name} sounds good, and its points are not" for name in names if SOUNDS_GOOD.search(name)]
    out += [f"the group {group['name']} has no point" for group in groups if not group["points"]]
    out += [f"the name of a group: {text}" for name in names for text in ([] if name.strip() else ["is empty"]) + hard_words(name)]
    out += [f"{point} has more than one reason" for point in sorted({p for p in points if points.count(p) > 1})]
    out += [f"{point} has a reason and is no point of this main tab" for point in points if point not in rows]
    out += [f"{point} is not open and has a reason" for point in points if point in rows and rows[point]["status"] not in NOT_GOOD]
    out += [f"{point} is not good and has no reason" for point, row in rows.items() if row["status"] in NOT_GOOD and point not in points]
    for one in given:
        out += [f"the {part} of {one['point']} is empty" for part, text in (("topic", one["topic"]), ("reason", one["why"]), ("source", one["source"])) if not text.strip()]
        out += [f"the reason of {one['point']}: {text}" for part in ("topic", "why") for text in hard_words(one[part])]
        out += closes_problems(one["point"], **one["closes"])
    return out


def closes_problems(point, when, words):
    """An open point says what closes it: a feature, a main tab, a day, an event, never (the past), or that nobody has decided it."""
    out = [f"what closes {point}: {text}" for text in hard_words(words)] + ([] if words.strip() else [f"{point} has no words for what closes it"])
    if not WHEN.match(when):
        return [*out, f"{point} does not say what closes it: FEAT-NNN, main tab NN, YYYY-MM-DD, event, never or not decided"]
    if when.startswith("FEAT-") and when not in built_features():
        out.append(f"{point} waits for {when}, which is no feature of feature-order.json")
    if when.startswith("main tab ") and when[-2:] not in {sub["tab"] for sub in subtabs().values()}:
        out.append(f"{point} waits for {when}, which does not exist")
    if when[0].isdigit() and day_of(when) is None:
        out.append(f"{point} waits for {when}, which is no day")
    return out


def day_of(text):
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def due(begun):
    """The open points whose time has come. It only names them: a day that passes never makes the check red."""
    out, features = [], built_features()
    for said in known_tabs().values():
        for one in [one for group in (said.get("final") or {}).get("reasons", []) for one in group["points"]]:
            when = one["closes"]["when"]
            come = (
                f"{when} is {features[when]}" if features.get(when) in ("done", "retired")
                else f"{when} has begun" if when.startswith("main tab ") and when[-2:] in begun
                else f"{when} has come" if when[0].isdigit() and when <= today()
                else "nobody has decided what closes it" if when == "not decided"
                else None
            )
            out += [f"due: {one['point']} {one['topic']}: {come}"] if come else []
    return out


def final_problems(final, rows):
    """rows: subtab and number of a point -> its answer. Every point that is not good stands in exactly one line."""
    if not is_final(final):
        return [f"the last page has {', '.join(sorted(FINAL_WORDS))}; a line has {', '.join(sorted(LINE_WORDS))}"]
    out = [f"line {n}: {k} is empty" for n, one in enumerate(final["lines"], 1) for k in ("topic", "before", "wants", "changed") if not one[k].strip()]
    out += [f"line {n}: {text}" for n, one in enumerate(final["lines"], 1) for k in ("topic", "before", "wants", "changed") for text in hard_words(one[k])]
    named = [point for one in final["lines"] for point in one["points"]]
    out += [f"{point} stands in more than one line" for point in sorted({p for p in named if named.count(p) > 1})]
    out += [f"{point} is no point of this main tab" for point in named if point not in rows]
    out += [f"{point} is open and stands in no line of the last page" for point, row in rows.items() if row["status"] in NOT_GOOD and point not in named]
    out += reason_problems(final["reasons"], rows)
    if not 0 < final["repairs"] <= len(final["lines"]):
        out.append(f"repairs is the number of the last line that is a repair, 1 to {len(final['lines'])}")
    out += [f"row {n} of differs: {text}" for n, row in enumerate(final["differs"], 1) for one in row for text in hard_words(one)]
    asked = len(final["decide"]) + len(final["people"])
    out += [f"the answer {n} belongs to no question" for n in final["answers"] if not n.isdigit() or not 0 < int(n) <= asked]
    out += [f"answer {n}: {text}" for n, said in final["answers"].items() for text in hard_words(said)]
    out += [f"a row of {name} has {size} cells" for name, size in (("differs", 4), ("decide", 4), ("people", 4), ("stays", 2)) if not all(len(row) == size and all(row) for row in final[name])]
    return out


def waiting_parts():
    """The parts of other people that still wait for the yes of the Developer: name, what it does, and where it is used."""
    parts = load(APPROVALS)["parts"] if APPROVALS.exists() else {}
    waiting = {name: one for name, one in parts.items() if isinstance(one["approval"], str)}
    return [(name, one["job"], title) for place, title in PLACES.items() for name, one in waiting.items() if one["where"] == place]


def points_of(tab, found, wanted):
    return {f"{key} {row['id']}": row for key, (_, sub) in wanted.items() if sub["tab"] == tab for row in found[key]["answers"]}


def final_page(final, rows):
    """The last page of a main tab: what every line became, what the Developer decides, and what stays open."""
    cell, status = html.escape, [row["status"] for row in rows.values()]
    good, fits_not = status.count("pass"), status.count("n/a")
    left = [[point for point in line["points"] if rows[point]["status"] in NOT_GOOD] for line in final["lines"]]
    numbers = ((len(status), "points in all"), (good, "good"), (fits_not, "do not fit our app"), (len(status) - good - fits_not, "not good"))
    group_of, labels = groups_of(final), {}

    def table(heads, lines):
        """On a phone each cell stands alone under the name of its column; the style takes the names from here."""
        name = "-".join(["h", *(slug(one) for one in heads if one)])
        labels.update({f".{name} td:nth-child({n})::before": one for n, one in enumerate(heads, 1) if one})
        head = "".join(f'<th class="{"n" if not one else "t" if one in ("Topic", "Part") else "r" if one in ("Result", "Point") else "c"}">{one}</th>' for one in heads)
        return [f'<table class="{name}"><thead><tr>{head}</tr></thead><tbody>', *lines, "</tbody></table>"]

    def many(points):
        return f"{len(points)} {'point' if len(points) == 1 else 'points'}"

    def result(still):
        names = dict.fromkeys(group_of.get(point, "No reason yet") for point in still)
        return "<br>".join(f"{cell(name)}: {many([p for p in still if group_of.get(p, 'No reason yet') == name])}" for name in names) or "Finished"

    def questions(title, some, first):
        """The questions without an answer; every question keeps its number, because the Developer answers by number."""
        waiting = [(n, one) for n, one in enumerate(some, first) if str(n) not in final["answers"]]
        if not waiting:
            return []
        return [f"<h2>{title}</h2>"] + table(
            ("", "Topic", "Present", "The checklist wants", "My recommendation"),
            [
                f'<tr><td class="n">{n}</td><th>{cell(a)}</th><td class="old">{cell(b)}</td><td class="new">{cell(c)}</td><td class="do">{cell(d)}</td></tr>'
                for n, (a, b, c, d) in waiting
            ],
        )

    made = []
    for n, (line, still) in enumerate(zip(final["lines"], left, strict=True), 1):
        made.append(
            f'<tr><td class="n">{n}</td><th>{cell(line["topic"])}</th><td class="old">{cell(line["before"])}</td><td>{cell(line["wants"])}</td>'
            f'<td class="do">{cell(line["changed"])}</td><td class="{"old" if still else "new"}"><b>{result(still)}</b></td></tr>'
        )
    differs = [
        f'<tr><td class="n">{n}</td><th>{cell(a)}</th><td class="new">{cell(b)}</td><td class="old">{cell(c)}</td><td>{cell(d)}</td></tr>'
        for n, (a, b, c, d) in enumerate(final["differs"], 1)
    ]
    repairs = final["repairs"]
    heads = ("", "Topic", "Before", "The checklist wants", "What we changed", "Result")
    why = []
    for group in final["reasons"]:
        lines = [f"<tr><th>{cell(one['topic'])}</th><td>{one['point']}</td><td>{cell(one['why'])}</td><td>{cell(one['closes']['words'])}</td></tr>" for one in group["points"]]
        why += [f"<h3>{cell(group['name'])}: {many(group['points'])}</h3>", *table(("Topic", "Point", "Why", "What closes it, and when"), lines)]
    parts = waiting_parts()
    asked = [*final["decide"], *final["people"]]
    answered = [f'<tr><td class="n">{n}</td><th>{cell(one[0])}</th><td>{cell(final["answers"][str(n)])}</td></tr>' for n, one in enumerate(asked, 1) if str(n) in final["answers"]]
    out = [
        f"<h1>{cell(final['title'])}</h1>",
        '<div class="four">' + "".join(f"<p><b>{number}</b> {cell(name)}</p>" for number, name in numbers) + "</div>",
        *([f"<h2>{many(group_of)} not good, each with its reason</h2>", "<p>A point on hold is not a good point. No number of good points changes by this list.</p>", *why] if why else []),
        *(["<h2>Different from what you approved</h2>", *table(("", "Topic", "You approved", "What we did", "Why"), differs)] if differs else []),
        "<h2>What we changed</h2>", f"<p>{left[:repairs].count([])} of {repairs} repairs are finished.</p>",
        *table(heads, made[:repairs]),
        *([f"<h2>{cell(final['apart'])}</h2>", *table(heads, made[repairs:])] if made[repairs:] else []),
        *questions("What you decide", final["decide"], 1),
        *questions("What needs other people or money", final["people"], len(final["decide"]) + 1),
        *(["<h2>What you decided</h2>", *table(("", "Topic", "Your answer"), answered)] if answered else []),
        "<h2>What else you should know, no question for you</h2>", *table(("Topic", "Why"), [f"<tr><th>{cell(a)}</th><td>{cell(b)}</td></tr>" for a, b in final["stays"]]),
    ]
    if parts:
        out.append(f"<h2>The list of the {len(parts)} parts (number {final['parts_at']})</h2>")
        out += table(("", "Part", "What it does for us", "Where"), [f'<tr><td class="n">{n}</td><th>{cell(name)}</th><td>{cell(job)}</td><td>{where}</td></tr>' for n, (name, job, where) in enumerate(parts, 1)])
        out.append(f"<p>{cell(final['parts_note'])}</p>")
    phone = "\n".join(f'{where}{{content:"{name}"}}' for where, name in labels.items())
    head = [
        "<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{cell(final['title'])}</title>", f"<style>{LAST_STYLE}\n{FINAL_STYLE}\n@media (max-width:44rem){{\n{PHONE_STYLE}\n{phone}\n}}</style>", "</head>", "<body>",
    ]
    return "\n".join([*head, *out, "</body>", "</html>", ""])


def is_corrected(row):
    return row.get("by") == BUILDER and row["status"] != "open"


def report_text(tab, found, wanted):
    """The page of one main tab for the Developer: what needs a yes, what is approved, what stays. All else is in the answer files."""
    answers = [found[key]["answers"] for key, (_, sub) in wanted.items() if sub["tab"] == tab]
    if final := known_tabs().get(tab, {}).get("final"):
        return final_page(final, points_of(tab, found, wanted))
    if last := known_tabs().get(tab, {}).get("last"):
        return last_page(last, answers)
    states = [state_of(one, tab_rounds(found)[tab]) for one in answers]
    points = [last_root(row) for one in answers for row in one if last_root(row)]
    roots, said = known_roots(), known_tabs().get(tab, {})
    of_tab = [(roots[name].get("words") or {}, roots[name]["repairs"]) for name in roots if name in points]
    lines = [(one.get("row") or {}, bool(made)) for one, made in of_tab if not one.get("leave")]
    lines += [(one["row"], one["row"]["advice"] == DONE) for one in said.get("extra", [])]
    lines = [(number, {k: row.get(k) or "Not written yet" for k in REPAIR_ROW}, made) for number, (row, made) in enumerate(lines, 1)]
    waiting = [one for one in lines if not one[2] and one[1]["advice"] != IN_WORK]
    approved = [one for one in lines if one not in waiting]
    ready = bool(approved) and all(made for _, _, made in approved)
    staying = sum((roots[name].get("words") or {}).get("leave") is True for name in points)
    shown, title = waiting, f"{len(waiting)} {'thing' if len(waiting) == 1 else 'things'} to approve"
    if not waiting:
        shown, title = (approved, "Nothing to approve. This is changed:") if ready else ([], "Nothing to approve")
    if "round 1" in states or "open" in states:
        title += ". The check is still running."
    out = [
        "<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{TAB_NAMES[tab]}: what I need from you</title>", f"<style>{REPORT_STYLE}</style>", "</head>", "<body>",
        f"<h1>{TAB_NAMES[tab]}: what I need from you</h1>", f"<h2>{title}</h2>",
    ]
    if shown:
        out.append(f"<table><thead><tr><th></th><th>{'Before' if ready else 'Today'}</th><th>After</th><th>My advice</th></tr></thead><tbody>")
        for number, row, made in shown:
            topic, today, after, advice = (html.escape(row[k]) for k in REPAIR_ROW)
            out.append(f'<tr><th>{number}. {topic}</th><td class="old">{today}</td><td class="new">{after}</td><td>{DONE if made else advice}</td></tr>')
        out.append("</tbody></table>")
    out += [f"<p>{html.escape(said['note'])}</p>"] if said.get("note") and waiting else []
    if approved:
        names = ", ".join(html.escape(row["topic"]) for _, row, _ in approved)
        out.append(f"<p><strong>Approved by you: {len(approved)}.</strong> {'All are made' if ready else 'Being built now'}: {names}.</p>")
    if staying:
        out.append(f"<p><strong>Stays as it is: {staying} points.</strong> {html.escape(said.get('stays') or '')}</p>")
    return "\n".join([*out, "</body>", "</html>", ""])


def pages(found, wanted):
    begun = [tab for tab, number in sorted(tab_rounds(found).items()) if number]
    return {PAGE: page_text(found, wanted), **{report_file(tab): report_text(tab, found, wanted) for tab in begun}}


def page():
    wanted = records()
    for path, text in pages({k: load(p) for k, (p, _) in wanted.items()}, wanted).items():
        path.write_text(text, encoding="utf-8")
    return 0


def main():
    commands = {"write": write, "check": check, "page": page, "lost": lost, "facts": facts, "history": history}
    name, rest = (ARGS[0], ARGS[1:]) if ARGS else ("", [])
    if name in commands and not rest:
        return commands[name]()
    if (name == "questions" and len(rest) == 3) or (name == "round2" and len(rest) >= 3):
        return questions(*rest, last=name == "round2")
    if name == "part" and len(rest) == 1:
        return part(rest[0])
    if name == "take" and len(rest) > 1:
        return take(rest[0], rest[1:])
    if name == "root" and len(rest) > 2:
        return root(rest[0], rest[1], rest[2:])
    if name == "words" and len(rest) == 2:
        return words(*rest)
    if name == "repaired" and len(rest) == 3:
        return repaired(*rest)
    if name == "reopen" and len(rest) > 1:
        return reopen(rest[0], rest[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
