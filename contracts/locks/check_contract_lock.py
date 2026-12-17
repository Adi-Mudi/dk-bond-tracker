#!/usr/bin/env python3
"""Verify the contract lock records (contract checklist S11-L3-6.3, S11-L2-3.2).

Every record in contracts/locks/*.json that lists `records` or `items` with a sha256 is checked
against the file in the working tree. Usage: python3 -B contracts/locks/check_contract_lock.py [--check]
Exits 1 when a locked file changed without a new lock record (change request).
"""
import hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
bad = 0
for rec in sorted((ROOT / "contracts/locks").glob("*.json")):
    d = json.loads(rec.read_text())
    for item in d.get("records", []) + d.get("items", []):
        p = ROOT / item["path"]
        now = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "missing"
        if now != item["sha256"]:
            bad += 1
            print(f"{rec.name}: CHANGED {item['path']}")
print(f"contract lock: {'clean' if not bad else str(bad) + ' changed file(s)'}")
sys.exit(1 if bad and "--check" in sys.argv else 0)
