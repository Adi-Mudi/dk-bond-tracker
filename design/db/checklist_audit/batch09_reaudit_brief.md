# Checklist audit · Batch 9 RE-AUDIT — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Everything in `design/db/checklist_audit/batch09_brief.md` still applies: the same checkpoints, the same rules, the same reply format. This is the re-audit after the fixes. Audit the HEAD of `db-claude` (report the hash).

## What changed since the first round (updated checklist, 1,222 checkpoints)
- **Round 1 on the updated checklist:** `design/db/checklist_audit/reports/batch09_v2_agy.txt` (FAIL 36/27/4/20). Every finding and its disposition (1 rejected with evidence): `design/db/checklist_audit/batch09_dispositions.md`.
- **Fix commit:** the HEAD you audit (message starts "db-claude: checklist batch 9").
  - `design/db/migration-plan.md` policy v1.1: source ERD version; phone vs dev/CI tracking and checksums; contexts/labels; views/triggers; preconditions; release tags; expand → backfill → contract, constraints on populated tables, table rebuild, heavy-load rehearsal; risk tiers, proposer ≠ approver, audit record, requirement ids; emergency path "none"; linter status; hand-over M1–M7;
  - `tools/db-changelog/build_changelog.py` + `db/on-device/v001/*`: labels on every changeset (v001 regenerated — not released yet); `.github/pull_request_template.md`: database checklist.
- **Change control:** CR-004 on lock 09 (v0.2.0, waiting for the developer's approval).
- **Read-only checks:** `tools/db-changelog/build_changelog.py --check`, `gen_docs.py --check`, `gen_coverage.py --check`, `gen_locks.py --check`, `tools/drawdb/check_levels.py` (3 levels), unittest.
- **Waiting for the developer:** CR-001…004, gate signatures, P7 freeze, branch protection (M5).

## Reply
Use exactly the format of the batch brief §4, with these TAG lines:
- AGY: `TAG: DB-CHECKLIST-B9-R2 <PASS|PASS-WITH-MINORS|FAIL>`
- OpenCode: `TAG: DB-CHECKLIST-B9-R2-OC <PASS|PASS-WITH-MINORS|FAIL>`
