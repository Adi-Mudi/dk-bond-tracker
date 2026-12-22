"""G-013: a new file lands only where the folder plan allows it (tools/structure/structure.json): AM-003, a step 7
record was written to docs/build/features/, a closed folder."""

import subprocess
from pathlib import Path

GUARD = "G-013"
COVERS = ["AM-003"]
ALTERNATIVE = "put the file in a folder that tools/structure/structure.json lists (docs/build/ takes slices/{slice-id}/ only)"
_done: dict = {}


def check(ev: dict, root: Path) -> list[str]:
    if ev["kind"] != "change" or not ev["paths"] or not (root / "config/scripts/check_structure.sh").exists():
        return []
    if str(root) not in _done:
        r = subprocess.run(["bash", "config/scripts/check_structure.sh"], cwd=root, capture_output=True, text=True, timeout=60, check=False)
        _done[str(root)] = (r.returncode, (r.stdout + r.stderr).strip().splitlines()[-3:])
    rc, tail = _done[str(root)]
    return [f"the folder check fails (exit {rc}): {' / '.join(tail) or 'no output'}"] if rc else []
