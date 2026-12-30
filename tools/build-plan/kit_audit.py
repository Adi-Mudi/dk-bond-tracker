"""The full audit of the tools kit: one answer file for each subtab in docs/reviews/kit-audit/.

kit_audit.py write                      creates the missing answer files, every point open; never overwrites one
kit_audit.py questions TAB N FOLDER     cuts the open points of a main tab into N parts of whole groups, one question and one answer file each
kit_audit.py second TAB N FOLDER        the same for the points a second reader has to read
kit_audit.py part FILE                  checks a filled part against the files of this folder (no Git needed)
kit_audit.py take FILE...               checks filled parts and brings them into the answer files
kit_audit.py reopen FILE ID...          a repaired point is open again; the old answer stays under "before"
kit_audit.py lost                       opens every point whose copied words are gone from the project
kit_audit.py facts                      writes what only GitHub knows into github.json (reads GitHub, changes nothing there)
kit_audit.py page                       writes progress.html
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
FEATURES = ROOT / "docs/build/feature-order.json"

STATUSES = ("open", "pass", "fail", "n/a")
REASONS = {
    "no-web-app": "There is no web app",
    "no-server-or-account": "There is no server and no account",
    "one-person": "One person does the work",
    "no-app-shop": "The app is in no shop",
    "own-decision": "Our own written decision replaces it",
}
LATER = re.compile(r"^later: (FEAT-\d{3})$")
PROOF = re.compile(r"^([^\s:|][^:|]*):([1-9]\d*) \| (\S.*\S)$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
OLD_RECORDS = re.compile(
    r"^(legacy/|tools/workshop-kit/|docs/build/step\d|docs/build/features/|docs/verification/"
    r"|docs/reviews/kit-audit/(?!github\.json$)|docs/reviews/.*batch[^/]*\.json$)"
)
DECISION = re.compile(r"(^|/)adr/")
FEWEST_WORDS, LONGEST, MOST_PROOFS = 8, 300, 3
ROW_KEYS = {"id", "status", "proof", "why", "reason", "issue", "by", "date", "commit", "second", "before"}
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


def row_problems(row, tree, features, exact):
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
    return out


def to_read(answers):
    """The ids a second reader has to read: every fail, every n/a, every fifth pass; all after one wrong pass."""
    wrong = any(
        old.get("status") == "pass" and old.get("second", {}).get("agrees") is False
        for row in answers
        for old in [row, *row.get("before", [])]
    )
    passes = [r["id"] for r in answers if r["status"] == "pass"]
    chosen = set(passes if wrong else passes[::5])
    return [r["id"] for r in answers if r["status"] in ("fail", "n/a") or r["id"] in chosen]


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


def state_of(answers):
    if any(r["status"] == "open" for r in answers):
        return "open" if all(r["status"] == "open" for r in answers) else "in work"
    read = {r["id"] for r in answers if r.get("second")}
    if set(to_read(answers)) - read:
        return "second reading"
    if any(r["status"] == "fail" or r.get("second", {}).get("agrees") is False for r in answers):
        return "repairs"
    return "closed"


def check_record(name, record, key, sub, present, commits, features):
    problems = []
    want = {k: v for k, v in new_record(key, sub).items() if k not in ("version", "answers")}
    problems += [f"{name}: {k} is {record.get(k)!r}, not {v!r}" for k, v in want.items() if record.get(k) != v]
    answers = record.get("answers", [])
    if [r.get("id") for r in answers] != ids_of(sub):
        problems.append(f"{name}: the ids are not those of the kit, each once and in order")
        return problems
    for row in answers:
        found = row_problems(row, present, features, exact=False) + second_problems(row)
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
            last = (row.get("before") or [{}])[-1]
            if last.get("by") and last["by"] == row.get("by"):
                found.append("a repaired point is answered by another auditor than before")
        problems += [f"{name} {row['id']}: {p}" for p in dict.fromkeys(found)]
    if state_of(answers) in ("repairs", "second reading"):
        problems += [
            f"{name} {r['id']}: a fail names its issue" for r in answers
            if r["status"] == "fail" and r.get("second", {}).get("agrees") and not isinstance(r.get("issue"), int)
        ]
    return problems


def records():
    return {key: (file_of(key, sub), sub) for key, sub in subtabs().items()}


def check():
    problems, wanted, commits, present, features = [], records(), {}, Tree(), built_features()
    names = {path.name for path, _ in wanted.values()} | {PAGE.name, FACTS.name}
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
        problems += check_record(path.name, found[key], key, sub, present, commits, features)
    if not problems and (not PAGE.exists() or PAGE.read_text(encoding="utf-8") != page_text(found, wanted)):
        problems.append("progress.html is old: run kit_audit.py page")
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


def questions(tab, parts, folder, second=False):
    wanted, groups = records(), []
    for key, (path, sub) in wanted.items():
        if sub["tab"] != tab:
            continue
        answers = {r["id"]: r for r in load(path)["answers"]}
        chosen = to_read(list(answers.values())) if second else [i for i, r in answers.items() if r["status"] == "open"]
        chosen = {i for i in chosen if not (second and answers[i].get("second"))}
        for group in sub["groups"]:
            points = [p for p in group["points"] if p["id"] in chosen]
            if points:
                groups.append((key, group["name"], points, answers))
    if not groups:
        print("nothing to ask")
        return 1
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for number, part in enumerate(cut(groups, int(parts)), 1):
        name = f"tab{tab}-{'second-' if second else ''}{number}"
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
                if second:
                    old = answers[p["id"]]
                    text.append(f"  - Answer: `{old['status']}` {old.get('reason', '')} {old['why']}")
                    text += [f"  - Proof: `{one}`" for one in old.get("proof", [])]
                    rows.setdefault(key, []).append({"id": p["id"], "agrees": None, "why": ""})
                else:
                    rows.setdefault(key, []).append({"id": p["id"], "status": "open"})
            text.append("")
        (folder / f"{name}.md").write_text("\n".join(text), encoding="utf-8")
        filled = {"by": name, "second": second, "answers": rows}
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
        ids = [r.get("id") for r in rows]
        if len(set(ids)) != len(ids) or not set(ids) <= set(ids_of(known[key])):
            problems.append(f"{key}: a point stands twice or is not in the kit")
        for row in rows:
            where = f"{key} {row.get('id')}"
            if part.get("second"):
                still_open += row.get("agrees") is None
                if row.get("agrees") is False and not str(row.get("why") or "").strip():
                    problems.append(f"{where}: agrees is false and why is empty")
                continue
            still_open += row.get("status") == "open"
            if row.get("status") != "open":
                full = {**row, "by": part.get("by"), "date": today()}
                problems += [f"{where}: {p}" for p in row_problems(full, tree, features, exact=True)]
    return problems, still_open


def today():
    return datetime.datetime.now(datetime.UTC).date().isoformat()


def part(path):
    problems, still_open = part_problems(load(path), Tree(), built_features())
    for p in problems:
        print(p)
    print(f"{Path(path).name}: {still_open} open, {len(problems)} problems")
    return 1 if problems or still_open else 0


def take(paths):
    commit = (git("rev-parse", "HEAD") or "").strip()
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
                if filled.get("second"):
                    if old["status"] == "open" or old.get("by") == filled["by"]:
                        problems.append(f"{key} {row['id']}: nothing to read, or read by the one who wrote it")
                elif row["status"] != "open" and old["status"] != "open":
                    problems.append(f"{key} {row['id']}: has an answer already")
        if problems:
            bad += 1
            for p in problems:
                print(f"{Path(path).name}: {p}")
            print(f"{Path(path).name}: NOT taken")
            continue
        for key, rows in filled["answers"].items():
            record = load(wanted[key][0])
            at = {r["id"]: r for r in record["answers"]}
            for row in rows:
                if filled.get("second"):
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
    known = re.match(r"^0\.(\d+)\.0", load(FACTS)["version"]) if FACTS.exists() else None
    head = {
        "id": "kit-audit-github", "version": f"0.{int(known.group(1)) + 1 if known else 1}.0+facts-read-from-github",
        "generated_by": "tools/build-plan/kit_audit.py facts", "read_on": today(),
        "note": "The last 200 merged pull requests and 300 issues, the rules and the settings of the repository; one fact in each line",
    }
    body = [f' "{name}": [\n  ' + ",\n  ".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n ]" for name, rows in sections.items()]
    FACTS.write_text(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ",\n" + ",\n".join(body) + "\n}\n", encoding="utf-8")
    print(f"kit audit: {sum(map(len, sections.values()))} facts from GitHub")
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
    tabs, work, repairs, reasons = {}, [], [], {}
    for key, (_, sub) in wanted.items():
        answers = found[key]["answers"]
        state, numbers = state_of(answers), counted(answers)
        tab = tabs.setdefault(sub["tab"], {"subtabs": 0, "closed": 0, **dict.fromkeys(numbers, 0)})
        tab["subtabs"] += 1
        tab["closed"] += state == "closed"
        for k, v in numbers.items():
            tab[k] += v
        if state in ("in work", "second reading", "repairs"):
            work.append([html.escape(f"{key} {sub['title']}"), state, *numbers.values()])
        for row in answers:
            if row["status"] == "fail" or row.get("second", {}).get("agrees") is False:
                issue = f"#{row['issue']}" if row.get("issue") else "no issue yet"
                repairs.append([html.escape(f"{key} {row['id']}: {row['why']}"), issue])
            if row["status"] == "n/a":
                reasons.setdefault(REASONS.get(row["reason"], row["reason"]), []).append(f"{key} {row['id']}")
    total = {k: sum(t[k] for t in tabs.values()) for k in next(iter(tabs.values()))}

    def line(name, t):
        points = sum(t[k] for k in ("pass", "n/a", "later", "fail", "open"))
        parts = "".join(f'<i class="{c}" style="width:{100 * t[k] / points:.2f}%"></i>' for k, c in (("pass", "pass"), ("n/a", "na"), ("later", "later"), ("fail", "fail")) if t[k])
        return [name, f"{t['closed']} of {t['subtabs']}", points, t["pass"], t["n/a"], t["later"], t["fail"], t["open"], f'<div class="bar">{parts}</div>']

    rows = [line(f"{int(tab)} {TAB_NAMES[tab]}", t) for tab, t in sorted(tabs.items())] + [line("<strong>All</strong>", total)]
    head = ("Main tab", "Subtabs closed", "Points", "Pass", "N/a", "Later", "Fail", "Open", "")
    out = [
        "<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Audit of the tools kit</title>", f"<style>{STYLE}</style>", "</head>", "<body>", "<h1>Audit of the tools kit</h1>",
        f"<p>Kit {kit_version()}. Written by tools/build-plan/kit_audit.py. “Later” points wait for a feature that is not built yet and are not closed.</p>",
        table(head, rows),
        "<h2>Subtabs in work</h2>",
        table(("Subtab", "State", "Pass", "N/a", "Later", "Fail", "Open"), work) if work else "<p>None.</p>",
        "<h2>Open repairs</h2>", table(("Point", "Issue"), repairs) if repairs else "<p>None.</p>",
        "<h2>Points that do not apply</h2>",
        table(("Reason", "Number", "Points"), [[html.escape(r), len(p), f'<span style="white-space:normal">{html.escape(", ".join(p))}</span>'] for r, p in sorted(reasons.items())]) if reasons else "<p>None.</p>",
        "</body>", "</html>", "",
    ]
    return "\n".join(out)


def page():
    wanted = records()
    PAGE.write_text(page_text({k: load(p) for k, (p, _) in wanted.items()}, wanted), encoding="utf-8")
    return 0


def main():
    commands = {"write": write, "check": check, "page": page, "lost": lost, "facts": facts}
    name, rest = (ARGS[0], ARGS[1:]) if ARGS else ("", [])
    if name in commands and not rest:
        return commands[name]()
    if name in ("questions", "second") and len(rest) == 3:
        return questions(*rest, second=name == "second")
    if name == "part" and len(rest) == 1:
        return part(rest[0])
    if name == "take" and rest:
        return take(rest)
    if name == "reopen" and len(rest) > 1:
        return reopen(rest[0], rest[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
