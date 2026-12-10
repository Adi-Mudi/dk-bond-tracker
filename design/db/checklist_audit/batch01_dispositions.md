# Batch 1 (Overview S1 + Inputs Path B S3) — one merged findings list with dispositions (S3-15.10, S3-15.11)

Rounds: old checklist round 1 + R2 (AGY + OpenCode, `reports/batch01_agy.txt`, `batch01_opencode.txt`; fixed in `9e23dc76`, gaps GAP-CK1-01..03 closed in `coverage/gap-log.csv`) · updated checklist (1,222 checkpoints): AGY round 1 `reports/batch01_v2_agy.txt` (FAIL 115/18/5) → fixes `da93003e` → AGY re-audit `reports/batch01_v2_r2_agy.txt` (PASS-WITH-MINORS 118/20/0). The OpenCode report for the updated checklist was not received (OpenCode Go monthly limit); it is added here when it arrives.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1–5 | S1-2.14, S1-3.6, S3-8.2, S3-8.3, S3-14.1 | no signed pass 1 locks; pass 2 before lock | **fixed except signature**: 9 lock records with SHA-256 + `gen_locks.py`; retrospective waiver requested — **waiting for the developer** | design/db/locks/ |
| 6 | S1-2.8 | plans dated after the first migration; seed = production rows | **fixed**: actual record order documented; seed rows are production reference data | DESIGN_JOURNEY.md, seed-data-plan.md |
| 7 | S1-3.5 | D35–D41 unmapped | **fixed**; D15 "to check" stays open by phase (Schema Lock) | standards_register.md |
| 8 | S1-1.7 | on-device GO run | **deferred by phase**: build step 8 (O6) | inputs_baseline.md §17 |
| 9 | S1-2.5 | Liquibase CLI not run locally | **deferred by phase**: CI + sqlite-jdbc approval (O1) | inputs_baseline.md §17 |
| 10 | S1-2.7 | `schema.sql` placement; locks/ missing | **fixed** | erd/README.md, locks/ |
| 11 | S1-3.7 | gates pending sign-off | **waiting for the developer** | gate-signoff.md, conventions.md §9, locks/ |
| 12 | S1-3.8 | earlier exits not dual-reviewed at the time | **accepted (history)**: closed retrospectively by the 11 dual checklist batches; this file and batch02_dispositions.md are the merged records | checklist_audit/ |
| 13 | S1-3.9 | common-error groups not ticked at phase changes | **in progress**: batches 3–11 | checklist_audit/ |
| 14 | S1-4.1 | Schema Lock not run | **deferred by phase**: batch 11 | batch11_brief.md |
| 15 | S1-4.2 | overview gate | **waiting** for #1–5 and batches 3–11 | — |
| 16 | S3-7.3 | pending inputs without due date | **fixed**: "no date — v1.1 not scheduled" | inputs_baseline.md §17 O5, coverage README |
| 17 | S3-8.1 | Pass 1 walkthrough before Pass 2 | **waiting for the developer** (lock 01 signature) | locks/01_* |
| 18 | S3-8.4 | change control not linked to locks | **fixed**: v0.N+1.0 + re-sign rule; active once signed | locks/README.md |
| 19 | S3-13.10 | stale 66 / 70 counts | **fixed**: 67 / 71 = 94.4 % | DESIGN_JOURNEY.md, inputs_baseline.md §12 |
| 20 | S3-14.2 | IN-10 / IN-12 unversioned | **fixed**: pinned by commit; IN-10 now glossary.json v0.2.7 | inputs_baseline.md §3 |
| 21 | S3-14.5 | IN-08 correction after the models | **fixed** (closure recorded, GAP-CK1-03) | DESIGN_JOURNEY.md |
| 22 | S3-15.9, 15.14 | path gate | **waiting** for #1–5 | — |
| 23 | S3-15.10, 15.11 | no merged list / dispositions | **fixed**: this file | — |
| 24 | S3-15.12 | IN-10 stale glossary version | **fixed** | inputs_baseline.md §3 |
