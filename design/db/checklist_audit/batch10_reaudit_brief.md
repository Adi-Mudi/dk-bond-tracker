# Checklist audit · Batch 10 RE-AUDIT — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Everything in `design/db/checklist_audit/batch10_brief.md` still applies: the same checkpoints, the same rules, the same reply format. This is the re-audit after the fixes. Audit the HEAD of `db-claude` (report the hash).

## What changed since the first round (updated checklist, 1,222 checkpoints)
- **Round 1 on the updated checklist:** `design/db/checklist_audit/reports/batch10_v2_agy.txt` (FAIL 33/36/8/7). Every finding and its disposition: `design/db/checklist_audit/batch10_dispositions.md`.
- **Fix commit:** the HEAD you audit (message starts "db-claude: checklist batch 10").
  - new `design/db/verification/proof-plan.md` (tool, command, expected result per check; incoming hand-over items placed), `go-live-plan.md` (rollback criteria, first hours, 72-hour hypercare, day-14 audit, residual risks, GO/NO-GO roles), `handover.md` (V1–V7);
  - `verification/evidence-pack.md` refreshed (version line, all tests, restore at volume, P8, index list, dev vs phone, limitations, coverage waiver);
  - new test `design/db/physical/tests/test_p10_restore_volume.py` (30,000 payments: counts + money totals equal after backup/restore); `db-migrate.yml` secret scan covers `db/`.
- **Since round 1:** the Developer approved CR-001…CR-005, signed the Select, Logical, Physical, Governance and Operations gates and the P7 freeze (`design/db/gates.md`).
- **Phase rule:** proofs that need the phone build (build step 8), the backend engine or the first CI push cannot run in the design; they are planned with tool, command and expected result and owned in `handover.md` — judge them PARTIAL "open by phase" when that is complete.
- **Read-only checks:** `build_changelog.py --check`, `gen_docs.py --check`, `gen_coverage.py --check`, `gen_locks.py --check`, `tools/drawdb/check_levels.py` (3 levels), unittest.

## Reply
Use exactly the format of the batch brief §4, with these TAG lines:
- AGY: `TAG: DB-CHECKLIST-B10-R2 <PASS|PASS-WITH-MINORS|FAIL>`
- OpenCode: `TAG: DB-CHECKLIST-B10-R2-OC <PASS|PASS-WITH-MINORS|FAIL>`
