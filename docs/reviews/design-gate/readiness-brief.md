# Final readiness document — check (both auditors)

**READ-ONLY: no file created, edited, moved or deleted; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`). Never run rm.**

Audit the commit named in the dispatch. The new file `docs/planning/implementation-readiness.html` summarises the pre-implementation work for the Developer's one final signature (step 6.2).

Check: every number and state in it matches its record (docs/reviews/**, the lock records, check_locks.py); the conditions table equals `docs/reviews/design-gate/batch01-gate.json` conditions C1–C8; the "decide before implementation" list is complete against the open questions, the front-end gaps report and the Design Gate conditions; nothing claims more than the records show. Run check_versions (fetch the real origin feat), check_locks, the structure check.

Reply (≤ 4000 characters): findings `# | REAL/MINOR | what | evidence | fix`; last line `TAG: RD-1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RD-1-OC <…>` (OpenCode). Send with `hc send t29n`.
