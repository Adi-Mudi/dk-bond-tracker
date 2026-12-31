"""The same facts for the options we did not choose as for the parts we use (kit: Adding a Library, 2, 3 and 5).

docs/stack/library-options.json is written by hand: for each area of docs/stack/decision-matrix.json what the part must do
(phone, offline, size, speed), what we already have for it, and each option with its packages, its way of calling and how
well we know it. This program adds the public facts and marks, with the limits of gen_library_marks.py. The facts are of
the day in read_on, not of the day of the choice. Where the facts speak for another option, the area says why we keep ours.

Usage: gen_library_options.py           read the public pages and write docs/stack/library-option-facts.json (needs gh, uv, npm)
       gen_library_options.py --check   reads only our files
"""
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_library_marks as marks

HAND, OUT, MATRIX = "docs/stack/library-options.json", "docs/stack/library-option-facts.json", "docs/stack/decision-matrix.json"
NEEDS = ("platforms", "offline", "size", "speed")
FEWEST, MOST = 3, 5
OWN = ("comes with ", "our own code", "our own work", "the same program", "a service of ", "a paid service of ")  # no maker and no package to ask


def of_pub(name, seen):
    """Every package that the newest version of a Dart package brings."""
    found = marks.fetch(f"https://pub.dev/api/packages/{name}")
    for child, wanted in ((found or {}).get("latest", {}).get("pubspec", {}).get("dependencies") or {}).items():
        if child not in seen and not (isinstance(wanted, dict) and "sdk" in wanted):
            seen.add(child)
            of_pub(child, seen)
    return seen


def brings(registry, name):
    """How many other packages come along; None for a program of one file."""
    if registry == "pub.dev":
        return len(of_pub(name, set()) - {name})
    if registry == "PyPI":
        told = subprocess.run(["uv", "pip", "compile", "-q", "--no-header", "--no-annotate", "--python-version", "3.13", "-"], input=name, capture_output=True, text=True, check=True).stdout
        return len(re.findall(r"(?m)^[\w.-]+==", told)) - 1
    if registry == "npm":
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["npm", "install", "--package-lock-only", "--ignore-scripts", "--no-audit", "--no-fund", name], cwd=folder, capture_output=True, check=True)
            lock = json.loads((Path(folder) / "package-lock.json").read_text(encoding="utf-8"))
        return len(lock["packages"]) - 2
    return None


def facts_of(part, option, now):
    """The facts and marks of one package that we do not use."""
    hand = {**part, "fit": option["fit"], "known": option["known"], "exit_days": option["exit_days"]}
    row = marks.one({"name": part["name"], "version": part.get("version"), "scope": "not used", "registry": part["registry"]}, hand, {part["name"]: brings(part["registry"], part["name"])}, now)
    if part["registry"] == "Google Maven":  # Google gives it out there and not on GitHub
        given = marks.of_google_maven(part["name"], now)
        row.update({k: given[k] for k in ("newest_version", "newest_release", "majors", "releases_in_24_months")}, three_numbers=True)
        row["marks"] = marks.marks(row, hand, now.date().isoformat())
    row["version"] = part.get("version") or row["newest_version"]
    row["empty"] = marks.why_empty(row)
    if "package" in row:  # one package may stand in two options, so its warnings are no own records here
        row["package"]["weaknesses"] = [{"advisory": w.pop("id"), **w} for w in row["package"]["weaknesses"]]
    return row


def lowest(rows):
    """The mark of an option of several packages is its lowest one."""
    names = [k for k in marks.LIMITS if any(r["marks"].get(k) is not None for r in rows)]
    return {k: min(r["marks"][k] for r in rows if r["marks"].get(k) is not None) for k in names}


def later(mine):
    """Options that were looked at after the decision; a decision is never rewritten, so they stand only in our list."""
    return {name: one["scores"] for name, one in (mine or {}).get("options", {}).items() if "scores" in one}


def options(matrix, hand, facts, used):
    """area -> option -> its rows of facts, also for the parts in use."""
    out = {}
    for a in matrix["areas"]:
        out[a["adr"]] = {}
        for name in {**a["options"], **later(hand["areas"].get(a["adr"]))}:
            one = hand["areas"].get(a["adr"], {}).get("options", {}).get(name, {})
            ids = [i for i in a["component"].split(", ") if i in used["parts"]] if name == a["chosen"] else one.get("used", [])
            out[a["adr"]][name] = [used["parts"][i] for i in ids if i in used["parts"]] + facts["areas"].get(a["adr"], {}).get(name, [])
    return out


def as_option(rows, one):
    """The marks for this job: a part that we use for something else may fit here less."""
    return {**lowest(rows), "fit": one["fit"], "known": one["known"], "exit": marks.step("exit", one["exit_days"])} if rows else {}


def ahead(rows, chosen, listed):
    """Options whose marks are better than ours, over the marks that both have."""
    mine = as_option(rows.get(chosen), listed[chosen])
    out = []
    for name, found in rows.items():
        other = as_option(found, listed[name]) if name != chosen else {}
        both = mine.keys() & other.keys()
        if both and sum(other[k] for k in both) > sum(mine[k] for k in both):
            out.append(name)
    return out


def of_the_matrix(a, limit, rows, judged):
    """A low safety score and a part of one person stand in the risk line of the decision; no score at all in the risk line of the part."""
    out = []
    for r in rows.get(a["chosen"], []):
        score = r["source"].get("scorecard")
        mine = next((judged["parts"][i] for i in a["component"].split(", ") if judged["parts"].get(i, {}).get("source", "?") in r["source"]["page"]), {})
        if score is None and marks.NO_SCORE not in str(mine.get("risk") or ""):
            out.append(f"ADR-{a['adr']}: {r['name']} has no safety score, and its risk line in {marks.HAND} does not say so")
        if score is not None and score < limit and f"{score} of 10" not in a["risk"]:
            out.append(f"ADR-{a['adr']}: the risk does not name the safety score of {r['name']} ({score} of 10)")
        if r["source"].get("run_by") == "one person" and "one person" not in a["risk"]:
            out.append(f"ADR-{a['adr']}: the risk does not say that one person keeps {r['name']}")
    return out


def by_hand(where, one):
    """The marks that only we can give."""
    out = [] if len(str((one.get("api") or [0, ""])[1])) > 4 and (one.get("api") or [0])[0] in range(1, 6) else [f"{where}: no mark and line for its way of calling"]
    out += [f"{where}: {k} is no mark from 1 to 5" for k in ("fit", "known") if one.get(k) not in range(1, 6)]
    return out + ([] if isinstance(one.get("exit_days"), int) and one["exit_days"] > 0 else [f"{where}: nobody said how many days replace it"])


def own_gaps(where, name, one):
    """Only what has no package may stand without public facts."""
    out = [] if str(one["own"]).startswith(OWN) else [f"{where}: own does not begin with one of: {', '.join(OWN)}"]
    if re.search(r"\d+\.\d", name):
        out.append(f"{where}: its name has a version, so a public page has its facts; own does not do")
    return out


def older(name, row):
    """A single package whose facts are of a version before the one that the option names."""
    named = re.search(r"\d+(?:\.\d+)+", name)
    return bool(named) and marks.numbers(row["version"]) < marks.numbers(named[0])


def of_an_option(where, name, one, rows, chosen):
    out = by_hand(where, one) + (own_gaps(where, name, one) if "own" in one else [])
    if chosen:
        return out
    if not rows and not (one.get("own") and str(one.get("link") or "").startswith("https://")):
        out.append(f"{where}: neither facts nor the line own with a link")
    if len(one.get("parts", [])) == 1:
        out += [f"{where}: the facts of {r['name']} are of {r['version']}, before the version of the option" for r in rows if r["scope"] == "not used" and older(name, r)]
    out += [gap for r in rows if r["scope"] == "not used" for gap in marks.fact_gaps(where, r)]
    wanted = {(p["registry"], p["name"]) for p in one.get("parts", [])}
    given = {(r["registry"], r["name"]) for r in rows if r["scope"] == "not used"}
    out += [f"{where}: no facts of {name} ({registry})" for registry, name in wanted - given]
    for r in rows:
        package = r.get("package")
        if package and not package.get("publisher"):
            out.append(f"{where}: {r['name']} has no publisher")
        note = next((p.get("maker") for p in one.get("parts", []) if p["name"] == r["name"]), None)
        if package and not package.get("names_our_source") and not note:
            out.append(f"{where}: the page of {r['name']} does not name {r['source']['page']}; is it the right package?")
        if package and r["scope"] == "not used" and r.get("brings") is None:
            out.append(f"{where}: nobody counted what {r['name']} brings")
        if r["scope"] == "not used" and any(r["marks"].get(k) != one.get(k) for k in ("fit", "known")):
            out.append(f"{where}: the marks of {r['name']} are older than the list; run the program again")
    return out


def problems(register, matrix, hand, facts, used, judged=None):
    out, limit, judged = [], (matrix.get("limits") or {}).get("scorecard"), judged or marks.load(marks.HAND)
    if not limit:
        return ["the decision matrix has no limit for the safety score"]
    if str(facts.get("read_on")) < hand["date"]:
        out.append(f"{OUT} was read on {facts.get('read_on')}, before the list of {hand['date']}; run the program again")
    table = options(matrix, hand, facts, used)
    areas = {a["adr"]: a for a in matrix["areas"]}
    out += [f"ADR-{i}: is not in the matrix" for i in sorted((hand["areas"].keys() | facts["areas"].keys()) - areas.keys())]
    for number, a in areas.items():
        mine = hand["areas"].get(number)
        if not mine:
            out.append(f"ADR-{number}: no needs and options in {HAND}")
            continue
        out += [f"ADR-{number}: the need {k} is empty" for k in NEEDS if len(str(mine.get("needs", {}).get(k) or "").strip()) < 5]
        out += [] if len(str(mine.get("built_in") or "").strip()) > 10 else [f"ADR-{number}: nothing says what we already have"]
        if len(a["options"]) + len(later(mine)) < FEWEST and len(str(mine.get("fewer") or "")) < 20:
            out.append(f"ADR-{number}: fewer than {FEWEST} options and no line why")
        if len(mine["options"]) > MOST:
            out.append(f"ADR-{number}: more than {MOST} options; compare the best ones only")
        decided = mine["options"].keys() - later(mine).keys()
        if decided != a["options"].keys():
            out += [f"ADR-{number}: {name} stands in one of the two lists only" for name in sorted(decided ^ a["options"].keys())]
            continue
        if lost := [gap for name, o in mine["options"].items() for gap in by_hand(f"ADR-{number} {name}", o)]:
            out += lost
            continue
        out += [f"ADR-{number} {name}: fit is not the one of the matrix" for name, o in mine["options"].items() if o["fit"] != {**a["options"], **later(mine)}[name][0]]
        for name in mine["options"]:
            out += of_an_option(f"ADR-{number} {name}", name, mine["options"].get(name, {}), table[number][name], name == a["chosen"])
        out += of_the_matrix(a, limit, table[number], judged)
        better = ahead(table[number], a["chosen"], mine["options"])
        out += [f"ADR-{number}: the facts speak for {name}, and nothing says why we keep ours" for name in better if len(str(mine.get("kept", {}).get(name) or "")) < 20]
        out += [f"ADR-{number}: the line kept for {name} is not needed any more" for name in mine.get("kept", {}).keys() - set(better)]
    compared = {i for a in matrix["areas"] for i in a["component"].split(", ")}
    for c in register["components"]:
        if (c["id"] in compared) == (c["id"] in hand["not_compared"]):
            out.append(f"{c['id']} {c['name']}: needs either an area in the matrix or a line in not_compared")
    return out


def main(argv):
    register, matrix, hand = (marks.load(n) for n in (marks.REGISTER, MATRIX, HAND))
    if argv != ["--check"]:
        now = datetime.now(UTC)
        jobs = [(number, name, part, {**one, "fit": one["fit"]}) for number, area in hand["areas"].items() for name, one in area["options"].items() for part in one.get("parts", [])]
        with ThreadPoolExecutor(10) as pool:
            rows = list(pool.map(lambda j: facts_of(j[2], j[3], now), jobs))
        areas = {}
        for (number, name, _, _), row in zip(jobs, rows, strict=True):
            areas.setdefault(number, {}).setdefault(name, []).append(row)
        text = {"id": "library-option-facts", "generated_by": "tools/stack/gen_library_options.py", "read_on": now.astimezone().date().isoformat(), "areas": areas}
        (marks.ROOT / OUT).write_text(json.dumps(text, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    facts, used = marks.load(OUT), marks.load(marks.OUT)
    found = problems(register, matrix, hand, facts, used)
    print(*found, sep="\n", end="\n" if found else "")
    print(f"library options: {len(matrix['areas'])} choices, {sum(len(a['options']) for a in hand['areas'].values())} options, {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
