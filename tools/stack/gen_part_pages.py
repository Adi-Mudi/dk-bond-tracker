"""The page of every part in use (kit: Adding a Library 14.1), written from our records into docs/stack/part-pages-in-use.json.

Each page answers the points that a part answers for itself (need, what we had, options, maker, upkeep, weaknesses, trial,
decision) from the register, the matrix, the options and the marks; the points that are the same for a kind stand in
docs/stack/part-answers.json. A page by hand in docs/stack/part-pages.json counts too. A signature is never made here by itself: it belongs
to one version, so a raised part is unsigned until somebody signs it again.

Usage: gen_part_pages.py                      write the pages again; the signatures stay
       gen_part_pages.py --sign NAME DAY BY   the tech lead signs the page of NAME (or: every) for the version in use
       gen_part_pages.py --check              every part in use has its page, it fits the records, no point is open
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_library_changes as changes
import gen_library_marks as marks
import gen_library_options as others

ME, OUT = "tools/stack/gen_part_pages.py", changes.IN_USE
OLD = 365


def done(why):
    return {"status": "done", "why": why}


def upkeep_line(row, read_on):
    newest, count = row["newest_release"], row["source"]["half_of_the_changes_by"]
    said = f"last release {newest or 'not dated'}, {'one person makes' if count == 1 else f'{count} people make'} half of the changes, kept by {row['source']['run_by']}"
    if newest and (marks.when(read_on) - marks.when(newest)).days > OLD:
        said += "; older than 12 months, so issue 561 looks at it again"
    return said + f" (docs/stack/library-marks.json, {read_on})"


def points(part, area, option, row, kind, read_on, without):
    """What this part answers for itself."""
    decision = f"docs/adr/{area['adr']}-{area['slug']}.json" if area else part["decision"].split(" (")[0]
    count = len(area["options"]) + len(others.later(option)) if area else 0
    package = (row or {}).get("package", {})
    weak = package.get("weaknesses") or []
    out = {
        "1.1": done(f"{', '.join(part['requirements'])}: {part['area']}"),
        "2.1": done(option["built_in"] if option else without),
        "3.2": done(f"{count} ways compared in {decision}" + (f"; {option['fewer']}" if option.get("fewer") else "") if area else f"the Developer fixed it: {decision}"),
        "3.3": done(f"{part['name']}: {package.get('publisher') or (row['source']['owner'] if row else 'its makers')}" + (f", {row['source']['page']}" if row else f"; {part.get('note') or without}")),
        "4.3": done(upkeep_line(row, read_on) if row else without),
        "4.4": done(f"not closed by its makers on {read_on}; asked again every day" if row else without),
        "4.5": done((f"{len(weak)} known in all its versions, the newest {weak[0]['id']}; " if weak else "") + "searched every day for the version in use; what was read stands in docs/security/supply-chain.json" if row else without),
        "7.1": done(decision),
    }
    if kind.get("trial"):
        out["6.1"] = done(kind["trial"])
    return {k: v for k, v in out.items() if k not in kind.get("waiting", {})}


def pages(register, matrix, hand, given, answers, by_hand, old):
    """name -> page of every part in use that has no page by hand."""
    areas = {i: a for a in reversed(matrix["areas"]) for i in a["component"].split(", ")}  # the first choice brought the part in
    out = {}
    for part in register["components"]:
        name = part["name"]
        if name in answers["no_parts"] or name in by_hand["parts"]:
            continue
        kind = answers["kind_of"].get(part["id"]) or answers["kind_of"][part["scope"]]
        area = areas.get(part["id"])
        option = hand["areas"].get(area["adr"], {}) if area else {}
        without = hand["not_compared"].get(part["id"]) or marks_reason(part["id"])
        own = points(part, area, option, given["parts"].get(part["id"]), answers["kinds"][kind], given["read_on"], without)
        out[name] = {"kind": kind, "points": own, "signed": old["parts"].get(name, {}).get("signed", [])}
    return out


def marks_reason(number):
    return marks.load(marks.HAND)["without_marks"].get(number, "")


def problems(register, wanted, stored, answers, by_hand):
    out = [f"{name}: its page does not fit the records; run {ME}" for name in wanted if stored["parts"].get(name) != wanted[name]]
    out += [f"{name}: has a page, but the register does not name it" for name in stored["parts"].keys() - wanted.keys()]
    out += [f"{name}: stands in both files of pages" for name in stored["parts"].keys() & by_hand["parts"].keys()]
    book, asked = answers | {"parts": stored["parts"] | by_hand["parts"]}, changes.kit_points()
    for part in register["components"]:
        if part["name"] not in answers["no_parts"]:
            out += [f"{part['name']}: {gap}" for gap in changes.page_gaps(part["name"], part["version"], book, asked, in_use=True)]
    return out


def main(argv):
    register, matrix, hand, given, answers, by_hand, stored = (marks.load(n) for n in (marks.REGISTER, others.MATRIX, others.HAND, marks.OUT, changes.ANSWERS, changes.PAGES, OUT))
    wanted = pages(register, matrix, hand, given, answers, by_hand, stored)
    if argv[:1] == ["--sign"]:
        name, day, by = argv[1:4]
        for part in register["components"]:
            page = wanted.get(part["name"])
            if page and name in (part["name"], "every") and not any(s["version"] == part["version"] for s in page["signed"]):
                page["signed"] = [{"role": "tech lead", "by": by, "date": day, "version": part["version"]}]
    if argv != ["--check"]:
        (marks.ROOT / OUT).write_text(json.dumps(stored | {"parts": wanted}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        stored = marks.load(OUT)
    found = problems(register, wanted, stored, answers, by_hand)
    print(*found, sep="\n", end="\n" if found else "")
    waiting = sorted({p for k in answers["kinds"].values() for p in k.get("waiting", {})} | answers["waiting"].keys())
    print(f"part pages: {len(stored['parts'])} written and {len(by_hand['parts'])} by hand, {len(found)} problem(s); waiting for other lines: {', '.join(waiting)}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
