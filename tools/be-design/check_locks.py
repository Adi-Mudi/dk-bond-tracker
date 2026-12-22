#!/usr/bin/env python3
"""Check the pass 1 lock discipline of every back-end subtab (checklist 2.2-2.4 / 3.2-3.4).

For each subtab:
  1. the newest lock record's SHA-256 values match the files at HEAD (nothing changed since the lock);
  2. the first commit of the subtab's pass 2 detail file is later than the first lock commit
     (pass 2 started only after the lock);
  3. every lock that supersedes an earlier one names its change request (changes only by CR).

Usage: python3 -B tools/be-design/check_locks.py [--check]
Prints one line per subtab and a summary; exits 1 when any check fails.
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOCKS = ROOT / "design/backend/locks"
DETAIL = {
    "s3": "design/backend/layers/layers-detail.json",
    "s4": "design/backend/api/api-detail.json",
    "s5": "design/backend/data-access/data-access-detail.json",
    "s6": "design/backend/async-jobs/async-detail.json",
    "s7": "design/backend/auth-security/auth-detail.json",
    "s8": "design/backend/integrations/integration-detail.json",
    "s9": "design/backend/errors-logs/errors-detail.json",
    "s10": "design/backend/runtime-config/runtime-detail.json",
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def first_commit_time(path):
    out = git("log", "--diff-filter=A", "--format=%ct", "--", path).splitlines()
    return int(out[-1]) if out else None


def version_key(path):
    m = re.search(r"v(\d+)\.(\d+)\.(\d+)", path.name)
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def main():
    failures = []
    for subtab, detail in DETAIL.items():
        locks = sorted(LOCKS.glob(f"{subtab}-*-pass1-v*.json"), key=version_key)
        if not locks:
            failures.append(f"{subtab}: no lock record")
            print(f"{subtab}: FAIL no lock record")
            continue
        notes = []
        current = json.loads(locks[-1].read_text())
        bad = []
        for rec in current["records"]:
            p = pathlib.Path(rec["path"])
            p = p if p.is_absolute() else ROOT / p
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != rec["sha256"]:
                bad.append(p.name)
        if bad:
            failures.append(f"{subtab}: hash mismatch {bad}")
        notes.append(f"{len(current['records'])} files {'match' if not bad else 'MISMATCH ' + ','.join(bad)}")
        lock_t = first_commit_time(str(locks[0].relative_to(ROOT)))
        det_t = first_commit_time(detail)
        if lock_t is None or det_t is None or det_t <= lock_t:
            failures.append(f"{subtab}: pass 2 file not after the first lock")
            notes.append("pass 2 NOT after lock")
        else:
            notes.append("pass 2 after lock")
        for later in locks[1:]:
            if not json.loads(later.read_text()).get("change_request"):
                failures.append(f"{subtab}: {later.name} has no change_request")
        notes.append(f"{len(locks)} lock version(s), {len(locks) - 1} by change request")
        print(f"{subtab} {locks[-1].name}: " + "; ".join(notes))
    be_lock = ROOT / "design/backend/be-lock.json"
    if be_lock.exists():
        base = json.loads(be_lock.read_text())["baseline"]
        manifest = ROOT / base["evidence_manifest"]["path"]
        ok = manifest.exists() and hashlib.sha256(manifest.read_bytes()).hexdigest() == base["evidence_manifest"]["sha256"]
        current = {sub: lock for sub, lock in base["pass1_locks"].items()}
        newest = {s: sorted(LOCKS.glob(f"{s}-*-pass1-v*.json"), key=version_key)[-1].name for s in DETAIL}
        stale = [s for s in DETAIL if current.get(s) != f"design/backend/locks/{newest[s]}"]
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import gen_evidence_manifest  # noqa: E402 — same folder
        fresh = manifest.exists() and manifest.read_text() == json.dumps(gen_evidence_manifest.build(), ensure_ascii=False, indent=2) + "\n"
        if not fresh:
            failures.append("be-lock: evidence manifest is stale (a design file changed; regenerate it and add a decision entry)")
        if not ok:
            failures.append("be-lock: evidence manifest changed since the lock (new decision entry needed)")
        if stale:
            failures.append(f"be-lock: pass 1 locks not current {stale}")
        print(f"be-lock: manifest {'matches' if ok else 'CHANGED'}; pass 1 locks {'current' if not stale else 'STALE ' + ','.join(stale)}")
    print("lock discipline: " + ("clean" if not failures else "FAILED — " + " | ".join(failures)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
