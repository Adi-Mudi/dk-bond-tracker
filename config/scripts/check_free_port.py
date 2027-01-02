"""No fixed port in the app and its engine, and nothing else that two apps on one phone would share (FEAT-118 XC-9).

The real app and the TEST app must run together (ADR-0073), so the phone gives each engine a free port. This is only the
quick look at the words: apps/backend/tests/test_feat118_free_port.py starts two engines and finds a port that is written
in another way. Not read: the tests, and the scripts that run an engine on a computer (run.sh, attack_scan.sh, the older
app in journeys.sh), because nothing of them is in the app.

Usage: python3 -B config/scripts/check_free_port.py [project folder]
"""

import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
ENGINE_SETTINGS = "apps/backend/src/shared/config/engine-settings.json"
APP_SETTINGS = "config/settings/app/app-settings.json"
CODE = {
    "apps/frontend/lib": (".dart",),
    "apps/frontend/android/app/src": (".kt", ".java"),
    "apps/backend/src": (".py",),
}
MANIFESTS = "apps/frontend/android/app/src"
NOT_IN_THE_APP = ("androidTest", "test")  # folders beside src/main
OLD = 5000  # the port of every app until version 3.5.1
FIXED = (
    re.compile(r"(?:127\.0\.0\.1|localhost|engineHost\}?)[\"']?\s*[:,]\s*[1-9]\d{1,4}\b"),
    re.compile(r"(?i)(?:\b|_|[a-z])port[\"'\])]*\s*(?::\s*\w+\s*)?(?:=|:|\bto\b|,|\?\?)\s*[\"']?[1-9]\d{1,4}\b"),
    re.compile(rf"(?<![\w.]){OLD}(?![\w.])"),
)
ANDROID = "{http://schemas.android.com/apk/res/android}"
OWN = "${applicationId}"


def ports_in(given, way=""):
    """Every number that a settings file gives under a name with port; 0 asks the phone for a free one."""
    for name, value in given.items() if isinstance(given, dict) else enumerate(given):
        at = f"{way}.{name}".lstrip(".")
        if isinstance(value, dict | list):
            yield from ports_in(value, at)
        elif "port" in str(name).lower().split("_") and value != 0:
            yield at


def in_settings(root):
    given = {name: json.loads((root / name).read_text(encoding="utf-8")) for name in (ENGINE_SETTINGS, APP_SETTINGS)}
    for name, settings in given.items():
        yield from (f"{name}: {at} is a fixed port" for at in ports_in(settings))
    if given[ENGINE_SETTINGS]["server"].get("port") != 0:
        yield f"{ENGINE_SETTINGS}: server.port must be 0, so that the phone gives a free port"


def in_code(root):
    for folder, kinds in CODE.items():
        files = [f for f in sorted((root / folder).rglob("*")) if f.suffix in kinds]
        if not files:
            yield f"{folder}: no file was read"
        for file in files:
            name = file.relative_to(root)
            if file.relative_to(root / folder).parts[0] in NOT_IN_THE_APP:
                continue
            for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
                if any(rule.search(line) for rule in FIXED):
                    yield f"{name}:{number}: a fixed port"


def in_manifests(root):
    """Android refuses a second app with the same provider; a shared user id or permission opens one app to the other."""
    files = [f for f in sorted((root / MANIFESTS).glob("*/AndroidManifest.xml")) if f.parent.name not in NOT_IN_THE_APP]
    if not files:
        yield f"{MANIFESTS}: no manifest was read"
    for file in files:
        name = file.relative_to(root)
        tree = ElementTree.parse(file).getroot()  # noqa: S314 - a file of this project
        if tree.get(f"{ANDROID}sharedUserId") is not None:
            yield f"{name}: a shared user id"
        for provider in tree.iter("provider"):
            for one in provider.get(f"{ANDROID}authorities", "").split(";"):
                if OWN not in one:
                    yield f"{name}: the provider name {one!r} does not carry {OWN}"
        for kind in ("permission", "permission-group", "permission-tree"):
            for one in tree.iter(kind):
                if OWN not in one.get(f"{ANDROID}name", ""):
                    yield f"{name}: the {kind} {one.get(f'{ANDROID}name')!r} does not carry {OWN}"


def problems(root):
    return [*in_settings(root), *in_code(root), *in_manifests(root)]


def main(argv):
    found = problems(Path(argv[0]) if argv else ROOT)
    print(*found, f"free port: {len(found)} problem(s)", sep="\n")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
