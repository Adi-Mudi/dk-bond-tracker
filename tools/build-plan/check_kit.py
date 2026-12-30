import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else Path(__file__).resolve().parents[2])
KIT = ROOT / "tools/workshop-kit"
LIST = ROOT / "docs/build/workshop-kit.sha256"
PLAN = ROOT / "tools/structure/structure.json"


def main() -> int:
    known = {}
    for line in LIST.read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        known[name.removeprefix("./")] = digest
    found = {
        p.relative_to(KIT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in KIT.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    problems = [f"{n}: missing in the kit" for n in sorted(known.keys() - found.keys())]
    problems += [f"{n}: not a file of the kit" for n in sorted(found.keys() - known.keys())]
    problems += [f"{n}: changed" for n in sorted(known.keys() & found.keys()) if known[n] != found[n]]
    if not known:
        problems.append("the list of checksums is empty")
    master = KIT / "structure/structure.json"
    if master.is_file():
        kit = json.loads(master.read_text(encoding="utf-8")).get("manifestVersion")
        ours = json.loads(PLAN.read_text(encoding="utf-8")).get("tailoredFrom")
        if not kit or kit != ours:
            problems.append(f"the kit is {kit}, but tools/structure/structure.json is tailored from {ours}")
    for p in problems:
        print(p)
    print(f"workshop kit: {len(known)} files, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
