#!/usr/bin/env python3
"""Write design/backend/output-gate/evidence-manifest.json (checklist S11 2.7, 2.11).

One row per design artifact: path, version (or the lock that pins it), last changelog date,
owner, SHA-256. The manifest itself and the generated overview are left out (they change with
every commit). Run with --check to fail when the manifest is stale.

Usage: python3 -B tools/be-design/gen_evidence_manifest.py [--check]
"""
import json
import re
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/versioning"))
from check_locks import file_hash  # noqa: E402  the released form (no -dev.N), the same hash the lock check takes
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt
BASE = ROOT / "design/backend"
OUT = BASE / "output-gate/evidence-manifest.json"
# checklist-audit/ is left out: audit briefs are instructions, not design artifacts
SKIP = {OUT, BASE / "backend_design_overview.html", BASE / "stages.json", BASE / "be-lock.json"}  # be-lock holds this manifest's hash


def pinned_by():
    """Map each file to the newest lock version that hashes it."""
    pins = {}
    def order(lock):   # v0.10.0 comes after v0.9.0: compare the version numbers, not the text
        return [int(n) if n.isdigit() else n for n in re.split(r"(\d+)", lock.name)]
    for lock in sorted((BASE / "locks").glob("*.json"), key=order):
        data = rt.load(lock)
        for rec in data.get("records", []):
            pins[str(pathlib.Path(rec["path"]))] = f"locks/{lock.name}"
    return pins


def row(path, pins):
    rel = path.relative_to(ROOT).as_posix()
    version, date = None, None
    if path.suffix == ".json":
        try:
            data = rt.load(path)
        except ValueError:
            data = {}
        if isinstance(data, dict):
            version = data.get("version")
            version = re.sub(r"-dev\.\d+", "", version) if isinstance(version, str) else version   # the released form, as the hash
            log = data.get("changelog")
            if isinstance(log, list) and log and isinstance(log[-1], dict):
                date = log[-1].get("date")
            date = date or data.get("date")
    return {
        "path": rel,
        "version": version,
        "pinned_by_lock": pins.get(rel),
        "last_change": date,
        "owner": "Developer (Adi-Mudi); written by the backend-design lane",
        "sha256": file_hash(rel),
    }


def build():
    pins = pinned_by()
    # the back-end design tools moved to tools/be-design/ on 2026-12-21 (folder plan 2.5.545); they stay evidence
    tools_dir = ROOT / "tools/be-design"
    files = sorted(p for p in list(BASE.rglob("*")) + list(tools_dir.glob("*.py")) if p.is_file() and p not in SKIP
                   and "__pycache__" not in p.parts and "checklist-audit" not in p.parts and p.suffix in {".json", ".md", ".csv", ".py", ".drawio"})
    rows = [row(p, pins) for p in files]
    return {
        "id": "backend-evidence-manifest",
        "kind": "evidence_manifest",
        "lock_state": "Frozen",
        "generated_by": "tools/be-design/gen_evidence_manifest.py",
        "note": "GENERATED — do not edit; re-run the tool. Commit history is the timestamp trail (git log per path).",
        "count": len(rows),
        "artifacts": rows,
    }


def main():
    text = json.dumps(build(), ensure_ascii=False, indent=2) + "\n"
    if "--check" in sys.argv:
        ok = OUT.exists() and rt.text(OUT) == text
        print("evidence manifest: " + ("fresh" if ok else "STALE — re-run gen_evidence_manifest.py"))
        return 0 if ok else 1
    rt.save(OUT, text)
    print(f"evidence manifest written: {json.loads(text)['count']} artifacts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
