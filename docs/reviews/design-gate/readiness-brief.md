# Final readiness document — check (both auditors)

**READ-ONLY: no file created, edited, moved or deleted; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`). Never run rm.**

Audit the commit named in the dispatch. The new file `docs/planning/implementation-readiness.html` summarises the pre-implementation work for the Developer's one final signature (step 6.2).

Check: every number and state in it matches its record (docs/reviews/**, the lock records, check_locks.py); the conditions table equals `docs/reviews/design-gate/batch01-gate.json` conditions C1–C8; the "decide before implementation" list is complete against the open questions, the front-end gaps report and the Design Gate conditions; nothing claims more than the records show. Run check_versions (fetch the real origin feat), check_locks, the structure check.

Reply (≤ 4000 characters): findings `# | REAL/MINOR | what | evidence | fix`; last line `TAG: RD-1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RD-1-OC <…>` (OpenCode). Send with `hc send t29n`.

## Round 2
Round 1: AGY FAIL (count 1,835 → 2,035 and label; the decide list missed OQ-06, 07, 09, 11, HO-NFR-05, FE-S-07, FE-B-01, FE-D-01, OD-1 … OD-4; locks 'with conditions'; flowchart 98 %), OpenCode FAIL (OQ-06 and OQ-11 missing; the 2,035 count; no database and back-end rows). Fixes: 292803a5 and 19e637ed. Check each fix. Never run rm.

## Round 3 (grouping)
The Developer asked for the conditions split into groups. New section 2b sorts C1–C8 into: before implementation (C1, C2, C3, C7, the AGENTS.md approval part of C4, the signature), at the start (C5, the rest of C4), during (C6, C8). Check every condition appears once in the right group and matches batch01-gate.json; nothing else changed. Never run rm.
