"""Packs the engine for the app, and looks if everything of it is inside the finished app.

apps/backend/src/shared/packed.py holds the one list of the files beside the code that the engine reads; the engine
itself opens no other. config/scripts/build_android.sh calls both ways, so an app without one of its files is no build.

Usage: pack_engine.py pack <new folder> [journeys]     main.py, backend/, migrate.py and on-device/
       pack_engine.py check [journeys] APP.apk ...     exit 1: a file is missing, or one too many
"""

import importlib.util
import io
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START = "import journey_engine\n\njourney_engine.start()\n"
INFO = "build_info.json"  # written by build_android.sh


def listed(root):
    """The list of the engine: its files beside the code. A name in the list without a file is a mistake."""
    source = root / "apps/backend/src"
    spec = importlib.util.spec_from_file_location("packed", source / "shared/packed.py")
    packed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(packed)
    found = {pattern: sorted(source.glob(pattern)) for pattern in packed.FILES}
    if empty := [pattern for pattern, files in found.items() if not files]:
        raise SystemExit(f"packed.py names files that are not there: {', '.join(empty)}")
    return [file for files in found.values() for file in files]


def parts(root, journeys=False):
    """{name in the app: file here}, before the compiling."""
    source, tests = root / "apps/backend/src", root / "apps/backend/tests"
    files = [*source.rglob("*.py"), *listed(root)]
    out = {f"backend/src/{one.relative_to(source).as_posix()}": one for one in files if "__pycache__" not in one.parts}
    out["main.py"] = out.pop("backend/src/main.py")
    out["backend/__init__.py"] = root / "apps/backend/__init__.py"
    out["migrate.py"] = root / "tools/db-changelog/migrate.py"
    changes = root / "db/on-device"
    out |= {f"on-device/{one.relative_to(changes).as_posix()}": one for one in changes.rglob("*") if one.is_file()}
    if journeys:  # the same engine with saved answers in place of the websites
        out |= {name: tests / name for name in ("journey_engine.py", "web_double.py")}
        out["saved_bond.json"] = tests / "fixtures/bondcentral/half_yearly__security.json"
    return out


def pack(folder, journeys=False, root=ROOT):
    if folder.exists():
        shutil.rmtree(folder)  # no old file stays
    for name, file in parts(root, journeys).items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, folder / name)
    if journeys:
        (folder / "main.py").write_text(START, encoding="utf-8")


def in_the_app(name):
    """Only main.py stays as text; every other code file is compiled (compile_engine.py)."""
    return f"{name}c" if name.endswith(".py") and name != "main.py" else name


def problems(app, journeys=False, root=ROOT):
    wanted = {in_the_app(name) for name in parts(root, journeys)}
    with zipfile.ZipFile(app) as files:
        inside = set(zipfile.ZipFile(io.BytesIO(files.read("assets/app.zip"))).namelist())
    out = [f"{name} is missing in the app" for name in sorted({*wanted, INFO} - inside)]
    return out + [f"{name} is in the app, but not packed by us" for name in sorted(inside - wanted - {INFO})]


def main(args):
    way, journeys = args[0] if args else "", "journeys" in args[1:]
    names = [one for one in args[1:] if one != "journeys"]
    if way not in ("pack", "check") or not names:
        print(__doc__)
        return 1
    if way == "pack":
        pack(Path(names[0]), journeys)
        return 0
    bad = 0
    for name in names:
        found = problems(Path(name), journeys)
        print(*(f"ERROR {name}: {one}" for one in found), sep="\n", end="\n" if found else "")
        print(f"{name}: the engine inside, {len(found)} problem(s)")
        bad += len(found)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
