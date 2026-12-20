# Checklist audit · Batch 1 RE-AUDIT — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Everything in `design/db/checklist_audit/batch01_brief.md` still applies: the same 120 checkpoints, the same rules, the same reply format. This is the re-audit after the fixes. Audit the HEAD of `db-claude` (report the hash).

## What changed since the first round (updated checklist, 1,222 checkpoints)
- **Round 1 on the updated checklist:** `design/db/checklist_audit/reports/batch01_v2_agy.txt` (FAIL 115/18/5). Earlier rounds on the old checklist: `batch01_agy.txt`, `batch01_opencode.txt` (fix `9e23dc76`).
- **Fix commit:** `da93003e` (later commits `32deef60` and HEAD only regenerate lock hashes and batch 2 files):
  - `design/db/locks/` — 9 pass 1 lock records (subtab, pass 1, v0.1.0, SHA-256 of every pass 1 record, approver block) + `README.md` (retrospective status and the waiver request); `design/db/tools/gen_locks.py` (`--check` proves the hashes);
  - `standards_register.md` — D35–D41 added;
  - `DESIGN_JOURNEY.md` — coverage 67 / 71 = 94.4 %; "Two-pass rule and pass 1 locks" note (actual order of the records, GAP-CK1-03 closure);
  - `inputs/inputs_baseline.md` — §3 IN-10 / IN-12 pinned by commit; §12 count 71; §17 O5 due-date note;
  - `seed-data-plan.md` (reference data, no dev-only seed), `erd/README.md` (folder layout, `schema.sql` placement), coverage README due-date note.
- **Waiting for the developer (do not count as a fix failure, but report the status):** the lock signatures, the retrospective waiver (`design/db/locks/README.md`), and the pending gate sign-offs. Judge the lock checkpoints (S1-2.14, S1-3.6, S3-8.2, S3-8.3, S3-14.1) on whether the records are complete except for the signature, and say so.
- Read-only checks: `gen_docs.py --check`, `gen_coverage.py --check`, `gen_locks.py --check`, `tools/db-changelog/build_changelog.py --check`, unittest (89 OK).

## Developer rulings to apply (they override the checklist wording)
1. **File naming (ADR-0005):** one changeset file per change.
   - Server stores: `YYYYMMDDHHMMSS-FEAT-NNN-[feature-name]-[description].sql`.
   - **On-device store (this project): named by schema version, for example `v002/010_tables.sql`.**
   - Judge S1-2.2 by this rule.
2. **SVG pictures** are generated from the DrawDB JSON (ADR-0006); this counts as the SVG export.
3. **Sign-off:** the developer approved requirements v1.6 and inputs baseline v1.0 on 2026-12-10 (inputs §20).

## Items recorded as open by phase (judge them, but they cannot be done before the build)
- S1-1.7 on-device GO run: build step 8 (inputs §17 O6).
- S1-4.1 Schema Lock record: batch 11.
- D15 migration linter "To check": `standards_register.md`.

If you consider such an item correctly recorded with an owner and a due point, say so in the finding.

## Reply
Use exactly the format of batch 1 §4, with these TAG lines:
- AGY: `TAG: DB-CHECKLIST-B1-R2 <PASS|PASS-WITH-MINORS|FAIL>`
- OpenCode: `TAG: DB-CHECKLIST-B1-R2-OC <PASS|PASS-WITH-MINORS|FAIL>`
