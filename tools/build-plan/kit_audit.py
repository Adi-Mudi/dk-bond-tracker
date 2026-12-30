"""The full audit of the tools kit: one answer file for each subtab in docs/reviews/kit-audit/.

kit_audit.py write                      creates the missing answer files, every point open; never overwrites one
kit_audit.py questions TAB N FOLDER     round 1: cuts the open points of a main tab into N parts of whole groups, one question and one answer file each
kit_audit.py round2 TAB N FOLDER [SUBTAB:ID...]  round 2, the last one: the repaired points, every n/a, every correction of the builder,
                                        every fifth pass and the points named here
kit_audit.py part FILE                  checks a filled part against the files of this folder (no Git needed)
kit_audit.py take COMMIT FILE...        checks filled parts at the commit their writers had, and brings them into the answer files
kit_audit.py reopen FILE ID...          a repaired point is open again; the old answer stays under "before"
kit_audit.py root NAME EXISTED SUBTAB:ID...  gives fails their common root and says what existed and what is missing (roots.json)
kit_audit.py words TAB FILE               takes the words of the report for the Developer, in simple English: what the tab is about,
                                        the corrected answers, risks, what a yes includes, and for each root
                                        now, missing, change, advice and example
kit_audit.py repaired NAME CHANGED COMMIT  writes down one repair of a root: what changed, the commit and its files
kit_audit.py lost                       opens every point whose copied words are gone from the project
kit_audit.py facts                      writes what only GitHub knows into github.json (reads GitHub, changes nothing there)
kit_audit.py history                    writes what only Git knows into git.json: tags, folders, large files, commits
kit_audit.py page                       writes progress.html and, for each main tab that has begun, report-TAB.html for the Developer
kit_audit.py check                      checks everything; runs in make check
"""

import datetime
import html
import json
import re
import subprocess
import sys
from pathlib import Path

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
REASONS = {
    "no-web-app": "There is no web app",
    "no-server-or-account": "There is no server and no account",
    "one-person": "One person does the work",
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
IN_WORK = "Approved, in work"
STAY_ROW = {"topic", "why", "explain", "roots"}
TAB_WORDS = {"about", "note", "questions", "extra", "stays", "tables", "corrected", "risks", "yes"}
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
    now = number.match(load(path)["version"]) if path.exists() else None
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
    record["version"] = next_version(path)
    path.write_text(dump(record), encoding="utf-8")


def new_record(key, sub):
    return {
        "id": f"kit-audit-{key}", "title": sub["title"], "version": "", "kit": kit_version(),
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
                path = ROOT / name
                inside = path.resolve().is_relative_to(ROOT) and path.is_file()
                text = path.read_text(encoding="utf-8", errors="replace") if inside else None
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
        last_repair = row.get("by") == BUILDER and round_of(row.get("before", [])) == 2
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
    kept = {"id": "kit-audit-roots", "version": next_version(ROOTS), "tabs": known_tabs() if tabs is None else tabs, "roots": roots}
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
    want = {k: v for k, v in new_record(key, sub).items() if k not in ("version", "answers")}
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
                    commits[commit] = Tree(commit) if git("cat-file", "-e", f"{commit}^{{commit}}") is not None else None
                if commits[commit] is None:
                    found.append(f"the commit {commit[:9]} is not in Git")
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
    corrections = [f"{key} {r['id']}" for key, record in found.items() for r in record["answers"] if is_corrected(r)]
    problems += [f"{one}: the corrected answer has no words for the Developer" for one in corrections if one not in known_tabs().get(one[:2], {}).get("corrected", {})]
    if not problems:
        problems += [f"roots.json main tab {tab}: {one}" for tab, said in known_tabs().items() for one in sum_problems(tab, said, found)]
    if not problems:
        problems += [f"{path.name} is old: run kit_audit.py page" for path, text in pages(found, wanted).items() if not path.exists() or path.read_text(encoding="utf-8") != text]
    for p in problems:
        print(p)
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
            before = [*row.get("before", []), old]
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


def tab_problems(said):
    """The words that belong to a whole main tab."""
    if not isinstance(said, dict) or said.keys() != TAB_WORDS or not said["about"]:
        return [f"the words of the tab are {', '.join(sorted(TAB_WORDS))}"]
    if not all(one.keys() == STAY_ROW and one["explain"] for one in said["stays"]):
        return [f"a line of what stays has {', '.join(sorted(STAY_ROW))}"]
    if not all(len(line) == len(one["head"]) for one in said["tables"] for line in one["lines"]) or not all(len(line) == 3 for line in said["questions"]):
        return ["a line of a table has another number of cells than its head"]
    if out := [problem for one in said["extra"] for problem in row_problems_of_table(one)]:
        return out
    texts = [said["about"], said["note"], *said["corrected"].values(), *said["risks"], *said["yes"]]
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
    known = re.match(r"^0\.(\d+)\.0", load(path)["version"]) if path.exists() else None
    head = {
        "id": f"kit-audit-{path.stem}", "version": f"0.{int(known.group(1)) + 1 if known else 1}.0+{suffix}",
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
                repairs.append([html.escape(f"{key} {row['id']}: {row['why']}"), html.escape(row.get("root", "")), issue])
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
        "<h2>Every fail</h2>", table(("Point", "Root", "Issue"), repairs) if repairs else "<p>None.</p>",
        "<h2>Points that do not apply</h2>",
        table(("Reason", "Number", "Points"), [[html.escape(r), len(p), f'<span style="white-space:normal">{html.escape(", ".join(p))}</span>'] for r, p in sorted(reasons.items())]) if reasons else "<p>None.</p>",
        "</body>", "</html>", "",
    ]
    return "\n".join(out)


def report_file(tab):
    return HOME / f"report-{tab}.html"


def last_root(row):
    return next((one["root"] for one in [row, *reversed(row.get("before", []))] if one.get("root")), "")


def still_open(row):
    """Why a point is not finished, or nothing."""
    if row["status"] == "open":
        return f"Repaired, waits for round 2. Before: {row['before'][-1]['why']}" if row.get("before") else "Not answered yet"
    if row.get("second", {}).get("agrees") is False:
        return f"Round 2 refused the answer {row['status']}: {row['second']['why']}"
    return row["why"] if row["status"] == "fail" else ""


REPORT_STYLE = """
:root{color-scheme:light dark;--ink:#1b2a3a;--soft:#566475;--line:#d5dce4;--back:#f7f9fb;--card:#fff;--mark:#1d5fa8;--do:#256b4a;--wait:#7a5a12}
@media (prefers-color-scheme:dark){:root{--ink:#e7ecf1;--soft:#a3afbc;--line:#33404d;--back:#11171d;--card:#19212a;--mark:#7db4ee;--do:#6cc79c;--wait:#dcb865}}
body{font:18px/1.55 system-ui,sans-serif;color:var(--ink);background:var(--back);max-width:72rem;margin:0 auto;padding:2rem 1.1rem 5rem}
h1{font-size:1.9rem;line-height:1.2;margin:0 0 .3rem}h2{font-size:1.45rem;margin:3rem 0 .3rem}h3{font-size:1.2rem;line-height:1.3;margin:0 0 .9rem}
p{margin:.3rem 0 1rem}.state{color:var(--soft)}.about{border-left:4px solid var(--mark);padding:.1rem 0 .1rem 1.1rem;margin:1.6rem 0}
.about h2{margin:0;font-size:1.15rem}
article{background:var(--card);border:1px solid var(--line);border-radius:.5rem;padding:1.2rem 1.3rem;margin:1.1rem 0}
dl{margin:0;display:grid;grid-template-columns:9.5rem 1fr;gap:.75rem 1.1rem}dt{font-weight:650;color:var(--soft)}dd{margin:0}
dt.advice{color:var(--do)}.leave dt.advice{color:var(--wait)}dt.advice+dd{font-weight:600}
details{margin-top:1.1rem;color:var(--soft);font-size:.85rem}summary{cursor:pointer}details li{margin:.25rem 0;overflow-wrap:anywhere}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{padding:.5rem .6rem;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left}th{color:var(--soft);font-weight:600}.wide{overflow-x:auto}
ul{padding-left:1.2rem}li{margin:.55rem 0}.points{border-top:1px solid var(--line);padding:.7rem 0 .2rem;margin:0;font-size:.95rem}.points table{font-size:.85rem}
.points th,.points td{text-align:left;vertical-align:top}.points td:nth-child(2){white-space:nowrap}
.numbers{max-width:32rem}.compare{table-layout:fixed;font-size:1rem;line-height:1.4}.compare th,.compare td{text-align:left;vertical-align:top;border:1px solid var(--line);overflow-wrap:break-word}
.compare th:first-child{width:2.6rem;text-align:center}.compare th+td{font-weight:650}.compare th.short{width:7rem}
.compare td.today{background:#fbe3df;color:#1b2a3a}.compare td.after{background:#dcf1e4;color:#1b2a3a}
.compare .explain td{font-size:.85em;font-weight:400;color:var(--soft)}
.everything{font-size:1rem;color:var(--ink);margin-top:3rem;border-top:2px solid var(--line);padding-top:1rem}.everything>summary{font-size:1.2rem;font-weight:650}
.everything article,.everything dl{max-width:46rem}
@media (max-width:44rem){.compare{font-size:.8rem}.compare th,.compare td{padding:.35rem}.compare th:first-child{width:1.6rem}.compare th.short{width:4rem}}
@media (max-width:34rem){dl{grid-template-columns:1fr;gap:.1rem}dd{margin-bottom:.9rem}}
""".strip()


def folded(title, lines):
    return f"<details><summary>{title}</summary><ul>{''.join(f'<li>{html.escape(one)}</li>' for one in lines)}</ul></details>" if lines else ""


def block(number, name, one_root, points):
    said, done = one_root.get("words") or {}, one_root["repairs"]
    text = {k: html.escape(str(said.get(k) or "Not written yet.")) for k in WORDS}
    change = " ".join(html.escape(r["changed"]) for r in done) or text["change"]
    left = sum(bool(still_open(row)) for _, _, row in points)
    rows = [
        ("What we have now" if not done else "What we had", text["now"]), ("What is missing" if not done else "What was missing", text["missing"]),
        ("What we changed" if done else "What we will change", change), ("Example", text["example"]),
        ("My recommendation", f"{text['advice']} {html.escape(said.get('yes') or '')}".strip()),
    ]
    lines = [f"Root: {name}. {one_root['existed']}"]
    lines += [f"Repair, commit {r['commit'][:9]}: {', '.join(r['files'])}" for r in done]
    lines += [f"{point} {title}: {still_open(row) or 'settled: ' + row['why']}" for point, title, row in points]
    cells = "".join(f"<dt{' class=\"advice\"' if head.startswith('My') else ''}>{head}</dt><dd>{body}</dd>" for head, body in rows)
    after = f"<p>{len(points) - left} of {len(points)} points of this group are good now.</p>" if done else ""
    return f"<article{' class=\"leave\"' if said.get('leave') else ''}><h3>{number}. {text['title']}</h3><dl>{cells}</dl>{after}{folded('Details for the helpers', lines)}</article>"


def comparison(head, lines):
    """A table with a number for each line; what changes is red today and green after; the explanation stands under its line."""
    out = []
    for number, (cells, explain) in enumerate(lines, 1):
        marks = dict.fromkeys(head, "")
        if "Today" in head and (after := next((h for h in head if h.startswith("After")), "")):
            old, new = (cells[head.index(h)] for h in ("Today", after))
            marks |= {"Today": ' class="today"', after: ' class="after"'} if old != new else {}
        body = "".join(f"<td{marks[h]}>{html.escape(c)}</td>" for h, c in zip(head, cells, strict=True))
        more = f'<tr class="explain"><td colspan="{len(head)}">{html.escape(explain)}</td></tr>' if explain else ""
        out.append(f'<tr><th scope="row"{" rowspan=\"2\"" if more else ""}>{number}</th>{body}</tr>{more}')
    top = "<th></th>" + "".join(f"<th{' class=\"short\"' if h == 'My advice' else ''}>{html.escape(h)}</th>" for h in head)
    return f'<table class="compare"><thead><tr>{top}</tr></thead><tbody>\n' + "\n".join(out) + "\n</tbody></table>" if out else "<p>None.</p>"


def more_tables(tables):
    """The other tables of the page. One with a text before it has no number, a drawing (our own SVG) stands under it."""
    number, out = 2, []
    for one in tables:
        number += "text" not in one
        out.append(f"<h2>{html.escape(one['title'] if 'text' in one else f'Table {number}: ' + one['title'])}</h2>")
        out += [f"<p>{html.escape(one['text'])}</p>"] if one.get("text") else []
        out += [comparison(one["head"], [(line, "") for line in one["lines"]])] if one["lines"] else []
        out += [one.get("drawing", ""), f"<p>{html.escape(one['note'])}</p>"]
    return out


def sum_problems(tab, said, found):
    """Every point that is not good stands in one line only, and a number in a line is the number of its points."""
    points, roots = {}, known_roots()
    for key, record in found.items():
        for row in record["answers"] if key.startswith(tab) else ():
            if name := last_root(row):
                points[name] = points.get(name, 0) + 1
    lines = [([name], roots[name]["words"]["row"]["topic"]) for name in points if not roots[name]["words"].get("leave")]
    lines += [(one["roots"], one["topic"]) for one in said["stays"]]
    named = [name for one in said["stays"] for name in one["roots"]]
    leave = [name for name in points if roots[name]["words"].get("leave")]
    out = [] if sorted(named) == sorted(leave) else [f"the lines of what stays name {sorted(named)}, the points that stay belong to {sorted(leave)}"]
    for names, topic in lines:
        written = [int(n) for n in re.findall(r"\((\d+)\)", topic)]
        if (written or len(names) > 1) and written != [points.get(name, 0) for name in names]:
            out.append(f"{topic}: the points are {[points.get(name, 0) for name in names]}")
    return out


def plain(head, lines, before=""):
    if not lines:
        return []
    return [f"<h2>{head}</h2>", f"<p>{before}</p>" if before else "", "<ul>", *(f"<li>{html.escape(one)}</li>" for one in lines), "</ul>"]


def is_corrected(row):
    return row.get("by") == BUILDER and row["status"] != "open"


def report_text(tab, found, wanted):
    """The report of one main tab for the Developer, in simple words; what only helpers need is folded."""
    first, now, corrected, unsorted, lists, of_root, states = [], [], [], [], [], {}, []
    tab_round, roots, said = tab_rounds(found)[tab], known_roots(), known_tabs().get(tab, {})
    names = {"pass": "Good", "n/a": "Does not fit our app", "later": "Comes with a later page", "fail": "Not good yet", "open": "Waits for the next check"}
    for key, (_, sub) in wanted.items():
        if sub["tab"] != tab:
            continue
        answers, titles = found[key]["answers"], {p["id"]: p["title"] for g in sub["groups"] for p in g["points"]}
        start = [[*r.get("before", []), r][0] for r in answers]
        first += start
        now += answers
        states.append(state_of(answers, tab_round))
        parts = ", ".join(f"{names[k]} {b}" for k, b in counted(answers).items() if b)
        lines = [[html.escape(f"{r['id']} {titles[r['id']].capitalize()}"), names["later" if LATER.match(str(r.get("reason"))) else r["status"]], html.escape(r.get("why") or "")] for r in answers]
        lists.append(f'<details class="points"><summary>{html.escape(sub["title"])}: {len(answers)} points. {parts}</summary>{table(("Point", "Answer", "Reason"), lines)}</details>')
        for row in answers:
            point = f"{key} {row['id']}"
            if last_root(row):
                of_root.setdefault(last_root(row), []).append((point, titles[row["id"]], row))
            elif why := still_open(row):
                unsorted.append(f"{point} {titles[row['id']]}: {why}")
            if is_corrected(row):
                corrected.append(said.get("corrected", {}).get(point) or "Not written yet.")
    start, end = counted(first), counted(now)
    ordered = [(name, of_root[name]) for name in roots if name in of_root]
    repairs = [one for one in ordered if not (roots[one[0]].get("words") or {}).get("leave")]
    leave = [one for one in ordered if one not in repairs]
    stays = said.get("stays", [])
    line_of = {name: number for number, one in enumerate(stays, 1) for name in one["roots"]}
    leave.sort(key=lambda one: line_of.get(one[0], 99))
    lines = [(roots[name]["words"], roots[name]["repairs"]) if roots[name].get("words") else ({}, []) for name, _ in repairs]
    lines = [({**one.get("row", {}), **({"advice": "Done"} if made else {})}, one.get("explain", "")) for one, made in lines]
    lines += [(one["row"], one["explain"]) for one in said.get("extra", [])]
    repair_lines = [([row.get(k) or "Not written yet" for k in REPAIR_ROW], explain) for row, explain in lines]
    done = sum(bool(roots[name]["repairs"]) for name, _ in repairs)
    if all(s in ("closed", "finished, points left") for s in states):
        state = "This tab is finished. The next one starts only when you say so."
    elif "round 1" in states or "open" in states:
        state = "The first check is still running."
    elif not done:
        state = f"{sum(len(p) for _, p in repairs)} points will be repaired, {sum(len(p) for _, p in leave)} stay."
        in_work = sum(row.get("advice") == IN_WORK for row, _ in lines)
        state += f" {in_work} lines of Table 1 are approved and in work." if in_work else ""
    else:
        state = f"{done} of {len(repairs)} repairs are made. The second check comes after them."
    table_rows = [[names[k], start[k], end[k]] for k in names if start[k] or end[k]] + [["<strong>All points</strong>", len(first), len(now)]]
    out = [
        "<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>Audit report {TAB_NAMES[tab]}</title>", f"<style>{REPORT_STYLE}</style>", "</head>", "<body>",
        f"<h1>Report {int(tab)}: {TAB_NAMES[tab]}</h1>", f'<p class="state">{'' if done else '<strong>Nothing is changed yet.</strong> '}{state}</p>',
        *(["<h2>Your questions and my recommendation</h2>", comparison(("Your question", "Answer", "My recommendation"), [(one, "") for one in said["questions"]])] if said.get("questions") else []),
        "<h2>The numbers</h2>", f'<div class="numbers">{table(("Result", "First check", "Now"), table_rows)}</div>',
        f"<p>{len(unsorted)} more points are not sorted yet.</p>" if unsorted else "",
        f"<p>{html.escape(said['note'])}</p>" if said.get("note") else "",
        "<h2>Table 1: what we repair</h2>", comparison(tuple(REPAIR_ROW.values()), repair_lines),
        f"<h2>Table 2: what stays ({sum(len(p) for _, p in leave)})</h2>", comparison(("Topic", "Why"), [((one["topic"], one["why"]), one["explain"]) for one in stays]),
        *more_tables(said.get("tables", [])),
        *plain("What your yes includes", [] if done else said.get("yes", [])),
        '<details class="everything"><summary>Everything in detail</summary>',
        f'<section class="about"><h2>What this tab is about</h2><p>{html.escape(said.get("about") or "Not written yet.")}</p></section>',
        f"<p>Of the points that were not good, {sum(len(p) for _, p in repairs)} belong to repairs. I advise to leave {sum(len(p) for _, p in leave)} as they are.</p>" if ordered else "",
        "<h2>Table 1 in detail</h2>", *(block(n, name, roots[name], points) for n, (name, points) in enumerate(repairs, 1)),
        "" if repairs else "<p>None.</p>",
        "<h2>Table 2 in detail</h2>", *(block(line_of.get(name, "?"), name, roots[name], points) for name, points in leave),
        "" if leave else "<p>None.</p>",
        folded("Points that are not sorted yet", unsorted),
        *plain("One risk to remember" if len(said.get("risks", [])) == 1 else "Risks to remember", said.get("risks", [])),
        *plain("Answers I corrected", corrected, "In these points the first check was wrong. I corrected each one with a proof. The second check reads them again."),
        f"<h2>All {len(now)} points</h2>", "<p>Open a list to see every point, its answer and the reason. These texts are for the helpers.</p>", *lists,
        "</details>",
        "</body>", "</html>", "",
    ]
    return "\n".join(out)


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
