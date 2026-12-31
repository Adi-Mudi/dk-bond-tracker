"""Each part of the app ran beside its best other option, it worked, and the numbers of docs/stack/trials.json hold together."""

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/stack"))
import part_trials  # noqa: E402 - the folder of the tool must be known first

TRIALS = json.loads((ROOT / "docs/stack/trials.json").read_text(encoding="utf-8"))
REGISTER = json.loads((ROOT / "docs/stack/stack-register.json").read_text(encoding="utf-8"))


def test_every_part_of_the_app_has_its_trial():
    assert part_trials.gaps(REGISTER, TRIALS) == []


def ours(trials, group="state"):
    one = next(g for g in trials["groups"] if g["group"] == group)
    return next(o for o in one["options"] if o["option"] == one["chosen"])


def new_part(register, **more):
    register["components"].append({"id": "ST-99", "name": "leftpad", "version": "1.0.0", "scope": "app", **more})


def no_trial(trials, register):
    new_part(register)


def in_the_group_of_another(trials, register):
    new_part(register)
    trials["groups"][0]["parts"].append("ST-99")


def of_another_part(trials, register):
    ours(trials)["packages"] = ["leftpad 1.0.0"]


def of_an_old_version(trials, register):
    ours(trials)["packages"] = ["flutter_riverpod 2.0.0"]


def of_an_old_version_below_one(trials, register):
    next(c for c in register["components"] if c["name"] == "httpx")["version"] = "0.30.0"


def a_fault(trials, register):
    ours(trials)["said"] = "fault x"


def a_fault_in_one_start(trials, register):
    ours(trials)["faults"] = ["no end after 120 looks"]


def failed_tests(trials, register):
    ours(trials)["device_test"] = "failed"


def no_debugger(trials, register):
    ours(trials).pop("debugger")


def no_profiler(trials, register):
    ours(trials)["profiler"] = "0 samples"


def no_picture(trials, register):
    ours(trials)["picture"] = False


def half_a_word(trials, register):
    trials["tried_elsewhere"]["ST-01"].pop("6.3")


def four_starts(trials, register):
    ours(trials)["start_ms"]["five"].pop()


def no_slowest_frames(trials, register):
    ours(trials).pop("frame_99_ms")


def nicer(trials, register):
    ours(trials)["frame_ms"]["middle"] -= 1


def alone(trials, register):
    trials["groups"][0]["options"].pop()


def no_size(trials, register):
    trials["groups"][0]["options"][2]["apk_arm64_bytes"] = 0


def left_without_a_word(trials, register):
    next(g for g in trials["groups"] if g["group"] == "check").pop("left")


@pytest.mark.parametrize(
    ("plant", "said"),
    [
        (no_trial, "leftpad: was never tried"),
        (in_the_group_of_another, "leftpad: the trial state ran without it"),
        (of_another_part, "flutter_riverpod: the trial state ran without it"),
        (of_an_old_version, "flutter_riverpod: was tried as 2.0.0"),
        (of_an_old_version_below_one, "httpx: was tried as 0.29.0, the app has 0.30.0"),
        (a_fault, "flutter_riverpod: the real job said fault x"),
        (a_fault_in_one_start, "no end after 120 looks"),
        (failed_tests, "flutter_riverpod: device_test says failed"),
        (no_debugger, "flutter_riverpod: debugger says None"),
        (no_profiler, "flutter_riverpod: profiler says 0 samples"),
        (no_picture, "flutter_riverpod: no picture"),
        (half_a_word, "Flutter SDK: was never tried"),
        (four_starts, "state, state_riverpod: start_ms has fewer than 5 runs"),
        (no_slowest_frames, "state, state_riverpod: frame_99_ms has fewer than 5 runs"),
        (nicer, "state, state_riverpod: the middle of frame_ms is wrong"),
        (alone, "state: the app without the part, the part and its other option are needed"),
        (no_size, "no size"),
        (left_without_a_word, "check: its part is not in the app"),
    ],
)
def test_a_planted_mistake_is_found(plant, said):
    trials, register = copy.deepcopy(TRIALS), copy.deepcopy(REGISTER)
    plant(trials, register)
    assert any(said in one for one in part_trials.gaps(register, trials))


def test_a_small_raise_needs_no_new_trial():
    register = copy.deepcopy(REGISTER)
    next(c for c in register["components"] if c["name"] == "flutter_riverpod")["version"] = "3.5.1"
    assert part_trials.gaps(register, TRIALS) == []
