"""judge-scroll.py <folder of a run>: says what the four visits prove, and nothing when one of them is missing (code 1).

These rules stood before any number was seen (#748, 2027-01-02):
- A scroll is bad with more than 30 % late frames.
- Something is a cause only when every bad scroll differs in it from every good one: no value of the one group lies among those
  of the other. Otherwise the answer is "not found".
- The same rule holds for the start: A (faster start) against B (without it), and 12 bonds against 100.
- Only whole visits count, and all of them: nothing is left out because of its number."""

import json
import math
import re
import statistics
import sys
from pathlib import Path

BAD = 30.0
STARTS, SCROLLS, IN_ONE = 6, 6, 3  # of each file with each number of bonds; 3 scrolls after one opening
FILES, SIZES = ("A", "B"), (12, 100)
PLAIN = {"put", "warm"}
# the way from the tap to the first card; the certificate is made beside Python in A, before it in B
STEPS = [
    ("Android opens the app, until Dart runs", "tapped", "dart"),
    ("the app, until it wants the engine", "dart", "wanted"),
    ("B makes its certificate here, A starts Python at once", "wanted", "run"),
    ("Python starts", "run", "python"),
    ("Python loads its first libraries", "python", "main"),
    ("the engine loads its parts and checks the bond file", "main", "built"),
    ("the engine opens its door; A may wait for its certificate here", "built", "open"),
    ("THE ENGINE IS READY AND NOBODY ASKS", "open", "asked"),
    ("the first question and its answer", "asked", "answered"),
    ("until the app knows it", "answered", "ready"),
    ("until the app asks for the list", "ready", "listAsked"),
    ("the engine reads the list", "listAsked", "listAnswered"),
    ("the list is drawn", "listAnswered", "cardAt"),
    ("ALL, from the tap to the first card", "tapped", "cardAt"),
]


class NotWhole(Exception):
    pass


def said(text, name):
    return [line for line in text.splitlines() if line.startswith(f"SPEED {name}")]


def tail(line):
    return json.loads(line[line.index("{") :])


def whole(file):
    text = file.read_text(encoding="utf-8", errors="replace")
    if "All tests passed!" not in text or "SPEED mode release" not in text:
        raise NotWhole(f"{file.name}: not finished, or no release build")
    return text


def a_start(text, name):
    try:
        marks = {"tapped": int(re.search(r"^TAPPED (\d{13})$", text, re.MULTILINE)[1])}
        marks |= tail(said(text, "marks ")[0]) | tail(said(text, "engineMarks ")[0])
        marks["cardAt"] = int(said(text, "cardAt ")[0].split()[2])
    except (TypeError, IndexError, ValueError) as e:
        raise NotWhole(f"{name}: a mark is missing") from e
    if gone := {one for step in STEPS for one in step[1:]} - set(marks):
        raise NotWhole(f"{name}: no mark {', '.join(sorted(gone))}")
    return {what: marks[end] - marks[begin] for what, begin, end in STEPS} | {"asks": marks["asks"]}


def number(word):
    return float(word) if re.fullmatch(r"-?\d+(\.\d+)?", word) else None


def mean(values):
    known = [one for one in values if one is not None]
    return round(statistics.fmean(known), 1) if known else None


def looks(file):
    """Each look as (milliseconds of the clock, cores, gpu, heat, threads)."""
    text = file.read_text(encoding="utf-8", errors="replace").replace("\r", "")
    ends = [(float(u), int(ms)) for u, ms in re.findall(r"^E (\S+) (\d{13})$", text, re.MULTILINE)]
    if not ends:
        raise NotWhole(f"{file.name}: no clock")
    if len(ends) > 1 and abs((ends[-1][1] - ends[0][1]) - (ends[-1][0] - ends[0][0]) * 1000) > 300:
        raise NotWhole(f"{file.name}: the clock of the phone was moved")
    out = []
    for line in text.splitlines():
        if not line.startswith("S "):
            continue
        words = line.split(" ")
        at = ends[0][1] + (float(words[1]) - ends[0][0]) * 1000
        given = dict(word.split("=", 1) for word in words[2:] if "=" in word)
        cores = [[number(v) for v in given.get(f"c{n}", "-,-").split(",")] for n in range(8)]
        gpu = [number(v) for v in (given.get("gpu", "") + ",,").split(",")[:3]]
        heat = [number(one.split("=")[1]) for one in given.get("heat", "").split(",") if "=" in one]
        threads = {}
        for one in given.get("threads", "").split(","):
            if found := re.fullmatch(r"(\d+)\.(.*):(\d+):(\d+)", one):
                threads[int(found[1])] = (found[2], int(found[3]), int(found[4]))
        out.append((at, cores, gpu, heat, threads))
    return out


def around(all_looks, begin, end, name):
    """What the phone did between two moments."""
    seen = [one for one in all_looks if begin <= one[0] <= end]
    if len(seen) < (end - begin) / 1000:  # at least one in a second
        raise NotWhole(f"{name}: only {len(seen)} looks in {(end - begin) / 1000:.0f} s")
    out = {}
    for group, cores in (("cores 0-3", range(4)), ("cores 4-7", range(4, 8))):
        for at, what in enumerate(("speed now", "highest speed allowed")):
            value = mean(one[1][n][at] for one in seen for n in cores)
            out[f"{group}: {what}, MHz"] = None if value is None else round(value / 1000, 1)
    for at, what in enumerate(("speed now, MHz", "highest speed allowed, MHz", "busy %")):
        value = mean(one[2][at] for one in seen)
        out[f"graphics chip: {what}"] = round(value / 1e6, 1) if value and value > 1e7 else value  # told in Hz
    # the hottest place that can be a temperature; some phones tell tenths, some thousandths
    hot = [max(real) for one in seen if (real := [h for h in one[3] if h is not None and 1000 < h < 120_000])]
    out["hottest place, degrees"] = round(statistics.fmean(hot) / 1000, 1) if hot else None
    first, last, where = {}, {}, {}
    for _, _, _, _, threads in seen:
        for one, (called, core, ticks) in threads.items():
            called = re.sub(r"^\d+\.", "", called)
            first.setdefault(one, ticks)
            last[one] = (called, ticks)
            if called in ("main", "raster"):
                where.setdefault(called, []).append(core >= 4)
    used = {}
    for one, (called, ticks) in last.items():
        called = "python (all its threads)" if called.startswith("py-") else called
        used[called] = used.get(called, 0) + (ticks - first[one]) * 10 * 100 / (end - begin)
    for called, share in used.items():
        out[f"thread {called}: busy %"] = round(share, 1)
    for called, fast in where.items():
        out[f"thread {called}: on cores 4-7, %"] = round(100 * sum(fast) / len(fast), 1)
    return out


def scrolls_of(text, watch, name, version, size):
    out = []
    for nr in range(1, IN_ONE + 1):
        try:
            main = tail(said(text, f"scroll {nr} ")[0])
            parts = {one: tail(said(text, f"{one} {nr} ")[0]) for one in ("build", "raster", "vsync", "step", "queue", "cache")}
        except (IndexError, ValueError) as e:
            raise NotWhole(f"{name}: scroll {nr} is missing") from e
        each = " ".join(line.split(" ", 3)[3] for line in said(text, f"each {nr} ")).split()
        if len(each) != main["frames"] or not each:
            raise NotWhole(f"{name}: scroll {nr} tells {len(each)} of {main['frames']} frames")
        where = {
            "late in building, %": main["lateBuild"],
            "late in the raster, %": main["lateRaster"],
            "building, middle ms": parts["build"]["middle"],
            "raster, middle ms": parts["raster"]["middle"],
            "waiting for the raster, middle ms": parts["queue"]["middle"],
            "late begin of a frame (vsyncOverhead), middle ms": parts["vsync"]["middle"],
            "from picture to picture, middle ms": parts["step"]["middle"],
        }
        phone = {
            "bonds in the list": size,
            "the file, A = 0, B = 1": FILES.index(version),
            "pictures a second of the screen": main["rate"],
            "raster cache, layers": parts["cache"]["layers"],
            "raster cache, pictures": parts["cache"]["pictures"],
            "which scroll since the app was opened": nr,
        } | around(watch, main["start"], main["end"], name)
        out.append({"name": f"{name} {nr}", "late": main["late"], "file": version, "parts": parts, "main": main, "where": where, "phone": phone})
    return out


def apart(ones, others):
    """True when no value of the one group lies among those of the other."""
    return max(ones) < min(others) or min(ones) > max(others)


def split(bad, good, kind):
    """(what differs in every bad one, what does not, what could not be read)."""
    names = list(dict.fromkeys(one for scroll in bad + good for one in scroll[kind]))
    yes, no, unread = [], [], []
    for one in names:
        pair = [[scroll[kind].get(one) for scroll in group] for group in (bad, good)]
        if one.startswith("thread "):  # a thread that was never there did no work
            pair = [[0.0 if v is None else v for v in group] for group in pair]
        if None in pair[0] + pair[1]:
            unread.append(one)
        else:
            (yes if apart(*pair) else no).append((one, *pair))
    return yes, no, unread


def span(values):
    return f"{min(values):g} to {max(values):g} (middle {statistics.median(values):g})"


def compared(title, first, second):
    """Every step of the start in two groups; returns the steps that differ in every start."""
    (one, ones), (other, others) = first, second
    print(f"\n{title}, {STARTS} starts of each, milliseconds (lowest to highest, middle)")
    found = []
    for what, _, _ in STEPS:
        values = [start[what] for start in ones], [start[what] for start in others]
        clear = apart(*values)
        gap = statistics.median(values[1]) - statistics.median(values[0])
        print(f"  {what}: {one} {span(values[0])}, {other} {span(values[1])}, {gap:+.0f}{'  <- differs in every start' if clear else ''}")
        if clear:
            found.append((what, gap))
    steps = [f"{what} ({gap:+.0f} ms)" for what, gap in found if not what.startswith("ALL")]
    total = [gap for what, gap in found if what.startswith("ALL")]
    print(f"  ANSWER: {f'yes, {other} needs {total[0]:+.0f} ms against {one}' if total else 'not found, the starts mix'}")
    print("  WHERE, differs in every start:", "; ".join(steps) or "not found")


def about_starts(starts):
    for size in SIZES:
        compared(f"#600: DOES THE APP START FASTER? {size} bonds", ("B", starts["B", size]), ("A", starts["A", size]))
    for version in FILES:
        compared(f"#749: DOES THE FIRST CARD COME LATER WITH 100 BONDS? File {version}", ("12 bonds", starts[version, 12]), ("100 bonds", starts[version, 100]))


def about_scrolls(scrolls):
    every = [one for group in scrolls.values() for one in group]
    bad = [one for one in every if one["late"] > BAD]
    good = [one for one in every if one["late"] <= BAD]
    print(f"\n#748: WHY ARE SOME SCROLLS LATE? {len(bad)} of {len(every)} are bad (more than {BAD:.0f} % late)")
    for one in every:
        main, build, raster = one["main"], one["parts"]["build"], one["parts"]["raster"]
        print(
            f"  {'BAD ' if one in bad else 'good'} {one['name']}: {main['frames']} frames at {main['rate']} Hz, late {main['late']} % | "
            + " | ".join(
                f"{word} middle {part['middle']} p90 {part['p90']} p99 {part['p99']} worst {part['worst']}"
                for word, part in (("build", build), ("raster", raster), ("vsync", one["parts"]["vsync"]))
            )
        )
    for (version, size), group in scrolls.items():
        print(f"  bad in file {version} with {size} bonds: {sum(one in bad for one in group)} of {SCROLLS}")
    if not bad or not good:
        print("  CAUSE: not found, there is no bad or no good scroll to compare")
        return
    openings = {}
    for one in every:
        openings.setdefault(one["name"].rsplit(" ", 1)[0], set()).add(one in bad)
    mixed = sum(len(kinds) == 2 for kinds in openings.values())
    print(f"  within one opening of the app: {mixed} of {len(openings)} have bad and good scrolls" + ("" if mixed else ": it is decided when the app opens"))
    for title, kind in (("WHERE the time goes (the fault itself, no cause)", "where"), ("CAUSE, differs in every bad scroll", "phone")):
        yes, no, unread = split(bad, good, kind)
        print(f"  {title}:")
        for what, ones, others in yes:
            print(f"    {what}: bad {span(ones)}, good {span(others)}")
        if not yes:
            print("    not found")
        if kind == "phone":
            chance = len(yes + no) * 2 / math.comb(len(every), len(bad))
            print(f"    (by mere accident {chance:.2g} of these {len(yes + no)} would differ like this" + ("; too few bad or good scrolls for a proof)" if chance > 0.05 else ")"))
            print("  NO cause, the values mix:")
            for what, ones, others in no:
                print(f"    {what}: bad {span(ones)}, good {span(others)}")
            print("  not readable on this phone:", "; ".join(unread) or "nothing")


def main(folder):
    groups = [(version, size) for version in FILES for size in SIZES]
    starts, scrolls = {one: [] for one in groups}, {one: [] for one in groups}
    for visit in range(1, 5):
        mark = folder / f"visit-{visit}/whole.txt"
        if not mark.is_file() or mark.read_text().strip() != f"visit {visit}":
            raise NotWhole(f"visit {visit} is not whole")
    for file in sorted(folder.glob("visit-*/part-*.txt")):
        name = file.stem.removeprefix("part-")
        _, version, size, kind, *_ = name.split("-")
        group = version, int(size)
        text = whole(file)
        if kind in PLAIN:
            continue
        if kind == "start":
            starts[group].append(a_start(text, name))
        else:
            watch = looks(file.with_name(f"watch-{name}.txt"))
            scrolls[group] += scrolls_of(text, watch, name, *group)
    for what, found, wanted in (("starts", starts, STARTS), ("scrolls", scrolls, SCROLLS)):
        for (version, size), ones in found.items():
            if len(ones) != wanted:
                raise NotWhole(f"{len(ones)} of {wanted} {what} of file {version} with {size} bonds")
    about_starts(starts)
    about_scrolls(scrolls)


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]))
    except (NotWhole, OSError) as e:
        sys.exit(f"THE RUN IS NOT WHOLE, no number is shown: {e}")
