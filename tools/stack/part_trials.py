"""Is the trial of each part of the app whole and good? The numbers stand in docs/stack/trials.json (kit: Adding a Library 6 and 13.3).

A trial counts for a part only when it ran with this part, in the version of the register, and everything in it worked.
A later version of the same main number needs no new trial (Semantic Versioning: only a new main number may break);
below 1.0 the second number is the main one. gen_part_pages.py asks here before it writes a page."""

import re
import statistics

FIVE = ("start_ms", "use_ms", "frame_ms", "frame_90_ms", "frame_99_ms", "memory_mb")
POINTS = ("6.1", "6.2", "6.3", "12.3")
WORKED = {
    "widget_test": r"passed",
    "device_test": r"passed",
    "debugger": r"stopped\b.*",
    "profiler": r"[1-9]\d* samples",
}


def main_number(version):
    numbers = [*version.split("."), "0"]
    return numbers[:2] if numbers[0] == "0" else numbers[:1]


def tried_versions(option):
    """name -> version of what the small app of this option had inside: "http 1.7.0" and "flask==3.1.3"."""
    return dict(re.split(r"==| (?=\S+$)", one, maxsplit=1) for one in option["packages"] if re.search(r"==| \S+$", one))


def numbers_gaps(option):
    out = [] if option["apk_arm64_bytes"] >= 1_000_000 else ["no size"]
    for name in FIVE:
        five = option.get(name, {}).get("five", [])
        if len(five) < 5:
            out.append(f"{name} has fewer than 5 runs")
        elif round(statistics.median(five), 2) != option[name]["middle"]:
            out.append(f"the middle of {name} is wrong")
    return out


def worked_gaps(option):
    """What did not work with our own part."""
    out = [
        f"{key} says {option.get(key)}" for key, good in WORKED.items() if not re.fullmatch(good, str(option.get(key)))
    ]
    if not option.get("said") or str(option["said"]).startswith("fault") or option.get("faults"):
        out.append(f"the real job said {option.get('said')} {option.get('faults')}")
    return out if option.get("picture") else [*out, "no picture of the running page"]


def part_gaps(part, trials):
    """What is missing in the trial of one part of the register."""
    group = next((g for g in trials["groups"] if part["id"] in g["parts"]), None)
    if group is None:
        said = trials["tried_elsewhere"].get(part["id"], {})
        return [] if all(said.get(point) for point in POINTS) else ["was never tried"]
    ours = next(o for o in group["options"] if o["option"] == group["chosen"])
    version = tried_versions(ours).get(part["name"])
    if version is None:
        return [f"the trial {group['group']} ran without it"]
    if main_number(version) != main_number(part["version"]):
        return [f"was tried as {version}, the app has {part['version']}"]
    return worked_gaps(ours)


def gaps(register, trials):
    """Every mistake in the trials, with the part or the trial that it belongs to."""
    used = {part["id"]: part for part in register["components"]}
    out = [
        f"{part['name']}: {gap}" for part in used.values() if part["scope"] == "app" for gap in part_gaps(part, trials)
    ]
    for group in trials["groups"]:
        names = [option["option"] for option in group["options"]]
        if len(names) != 3 or not {group["without"], group["chosen"]} <= set(names):
            out.append(f"{group['group']}: the app without the part, the part and its other option are needed")
        if set(group["parts"]) - used.keys() and not group.get("left"):
            out.append(f"{group['group']}: its part is not in the app and the record does not say why")
        out += [
            f"{group['group']}, {option['option']}: {gap}"
            for option in group["options"]
            for gap in numbers_gaps(option)
        ]
    return out
