# Checklist audit · Batch 8 RE-AUDIT — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Everything in `design/db/checklist_audit/batch08_brief.md` still applies: the same checkpoints, the same rules, the same reply format. This is the re-audit after the fixes. Audit the HEAD of `db-claude` (report the hash).

## What changed since the first round (updated checklist, 1,222 checkpoints)
- **Round 1 on the updated checklist:** `design/db/checklist_audit/reports/batch08_v2_agy.txt` (FAIL 21/26/2/16). Every finding and its disposition: `design/db/checklist_audit/batch08_dispositions.md`.
- **Fix commit:** the HEAD you audit (message starts "db-claude: checklist batch 8").
  - `design/db/operations/topology.md`: service levels (NFR v1.0.6 / NFR-P4), error-budget policy, capacity forecast + review, connection settings + maintenance + slow-query log, platform versions;
  - `design/db/operations/backup-and-restore.md`: cadence, copies, failure surfacing, verification, drill cadence, restore warnings (G4), recovery window;
  - `design/db/operations/runbooks.md`: disk full, database busy; `readiness-checklist.md`: test count, freeze wording, go-live sign-off block; new `operations/handover.md` (O1–O8).
- **Change control:** CR-003 is folded into lock 08 v0.2.0 (already pending with CR-002) — waiting for the developer's approval. The backup stale age (O3) is a developer decision (proposal 7 days).
- **Read-only checks:** `gen_docs.py --check`, `gen_coverage.py --check`, `gen_locks.py --check`, `tools/db-changelog/build_changelog.py --check`, `tools/drawdb/check_levels.py` (3 levels), unittest.
- **Waiting for the developer:** CR-001/002/003 approval, gate signatures, P7 freeze approval, the stale-age decision.

## Reply
Use exactly the format of the batch brief §4, with these TAG lines:
- AGY: `TAG: DB-CHECKLIST-B8-R2 <PASS|PASS-WITH-MINORS|FAIL>`
- OpenCode: `TAG: DB-CHECKLIST-B8-R2-OC <PASS|PASS-WITH-MINORS|FAIL>`
