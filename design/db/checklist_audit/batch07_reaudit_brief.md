# Checklist audit · Batch 7 RE-AUDIT — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Everything in `design/db/checklist_audit/batch07_brief.md` still applies: the same checkpoints, the same rules, the same reply format. This is the re-audit after the fixes. Audit the HEAD of `db-claude` (report the hash).

## What changed since the first round (updated checklist, 1,222 checkpoints)
- **Round 1 on the updated checklist:** `design/db/checklist_audit/reports/batch07_v2_agy.txt` (FAIL 37/21/4/11). Every finding and its disposition: `design/db/checklist_audit/batch07_dispositions.md`.
- **Fix commit:** the HEAD you audit (message starts "db-claude: checklist batch 7").
  - `design/db/governance/retention-and-erasure.md`: DPIA decision link, record of processing (recipients), residency and transfer basis, consent and withdrawal, processors, breach response, rights not offered with reasons, backups vs erasure;
  - `design/db/governance/control-map.md`: injection rule, audit-integrity limits, GDPR practice rows and Statement of Applicability;
  - `design/db/governance/quality-rules.md`: failed-rule path, first real-data profile, scorecard substitute, test count;
  - `design/db/governance/handover.md` (G1–G8); `operations/runbooks.md` (72-hour defect decision); `coverage/history-and-audit.md` (request_id exclusion); `dictionary.md` Retention + Lineage lines per table.
- **Change control:** the locked files changed here are recorded as **CR-002** (locks 02, 07, 08 → v0.2.0, waiting for the developer's approval — judge as PARTIAL "waiting for developer").
- **Read-only checks:** `gen_docs.py --check`, `gen_coverage.py --check`, `gen_locks.py --check`, `tools/db-changelog/build_changelog.py --check`, `tools/drawdb/check_levels.py` (3 levels), unittest.
- **Waiting for the developer:** CR-001 and CR-002 approval, gate signatures (Select, Logical, Physical, Governance), P7 freeze approval.

## Reply
Use exactly the format of the batch brief §4, with these TAG lines:
- AGY: `TAG: DB-CHECKLIST-B7-R2 <PASS|PASS-WITH-MINORS|FAIL>`
- OpenCode: `TAG: DB-CHECKLIST-B7-R2-OC <PASS|PASS-WITH-MINORS|FAIL>`
