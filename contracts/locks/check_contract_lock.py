#!/usr/bin/env python3
"""Verify the contract lock records (contract checklist S11-L3-6.3, S11-L2-3.2).

The newest version of every record in contracts/locks/ is checked against the files in the working tree, with the
same checksum rule as the whole repository (tools/versioning/check_locks.py: released form, LF line endings).
Usage: python3 -B contracts/locks/check_contract_lock.py [--check]
Exits 1 with --check when a locked file changed without a new lock record (change request).
"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/versioning"))
import check_locks  # noqa: E402
bad = 0
for rec, _ in check_locks.current_records():
    if not rec.startswith("contracts/locks/"):
        continue
    for path, _, want in check_locks.entries(check_locks.load(rec)):
        if not (ROOT / path).exists() or check_locks.file_hash(path) != want:
            bad += 1
            print(f"{pathlib.Path(rec).name}: CHANGED {path}")
print(f"contract lock: {'clean' if not bad else str(bad) + ' changed file(s)'}")
sys.exit(1 if bad and "--check" in sys.argv else 0)
