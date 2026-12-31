"""Each part of the app ran beside its best other option, and the numbers of docs/stack/trials.json hold together."""

import json
import statistics
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TRIALS = json.loads((ROOT / "docs/stack/trials.json").read_text(encoding="utf-8"))
REGISTER = json.loads((ROOT / "docs/stack/stack-register.json").read_text(encoding="utf-8"))["components"]
MEASURED = ("start_ms", "frame_ms", "use_ms")


def gaps(trials, register):
    """What is missing: a part of the app without a trial, an option without its numbers, a wrong middle."""
    tried = {part for group in trials["groups"] for part in group["parts"]} | trials["tried_elsewhere"].keys()
    out = [f"{c['id']} {c['name']} was never tried" for c in register if c["scope"] == "app" and c["id"] not in tried]
    for group in trials["groups"]:
        names = [option["option"] for option in group["options"]]
        if len(names) != 3 or not {group["without"], group["chosen"]} <= set(names):
            out.append(f"{group['group']}: the app without the part, the part and its other option are needed")
        for option in group["options"]:
            where = f"{group['group']}, {option['option']}"
            if option["apk_arm64_bytes"] < 1_000_000:
                out.append(f"{where}: no size")
            for name in MEASURED:
                five = option[name]["five"]
                if len(five) < 5:
                    out.append(f"{where}: {name} has fewer than 5 runs")
                elif round(statistics.median(five), 2) != option[name]["middle"]:
                    out.append(f"{where}: the middle of {name} is wrong")
    return out


def test_every_part_of_the_app_has_its_trial():
    assert gaps(TRIALS, REGISTER) == []


def no_trial(trials, register):
    register.append({**register[0], "id": "ST-99", "name": "leftpad", "scope": "app"})


def four_starts(trials, register):
    trials["groups"][0]["options"][1]["start_ms"]["five"].pop()


def nicer(trials, register):
    trials["groups"][0]["options"][1]["frame_ms"]["middle"] -= 1


def alone(trials, register):
    trials["groups"][0]["options"].pop()


def no_size(trials, register):
    trials["groups"][0]["options"][2]["apk_arm64_bytes"] = 0


@pytest.mark.parametrize(
    ("plant", "said"),
    [
        (no_trial, "leftpad was never tried"),
        (four_starts, "fewer than 5 runs"),
        (nicer, "the middle of frame_ms is wrong"),
        (alone, "its other option are needed"),
        (no_size, "no size"),
    ],
)
def test_a_planted_mistake_is_found(plant, said):
    trials, register = json.loads(json.dumps(TRIALS)), json.loads(json.dumps(REGISTER))
    plant(trials, register)
    assert [one for one in gaps(trials, register) if said in one]
