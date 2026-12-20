# Batch 2 (Requirements Coverage, S4) — one merged findings list with dispositions (S4-12.4, S4-12.5)

Rounds: old checklist round 1 + R2 (AGY + OpenCode, `reports/batch02_agy.txt`, `batch02_opencode.txt`, `batch02_r2_*`; dispositioned as GAP-CK2-01..03 in `coverage/gap-log.csv`) · new checklist (1,222 checkpoints) round 1: AGY `reports/batch02_v2_agy.txt` (FAIL 60/30/4/4). The OpenCode report for the new-checklist round was not received: its OpenCode Go account hit the monthly limit mid-audit; it is added here when it arrives.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1 | S4-4.7 | role matrix misaligned with entity order | **fixed**: `role-access.csv` is now built from `crud-matrix.csv`; hand-over to Security / Back End recorded | gen_coverage.py `role_rows`, governance/access-roles.md, coverage/handover.md H6 |
| 2 | S4-12.7 | no hand-over list | **fixed** | coverage/handover.md (H1–H10) |
| 3 | S4-7.3 | pass 2 dated before the pass 1 lock | **waiting for the developer**: retrospective waiver requested | locks/README.md, locks/02_* |
| 4 | S4-17.7 | same as #3 | **waiting for the developer** | as #3 |
| 5 | S4-7.2 | lock 02 approver PENDING | **waiting for the developer** (signature) | locks/02_* |
| 6 | S4-1.1 | lock 01 approver PENDING | **waiting for the developer** (signature) | locks/01_* |
| 7 | S4-9.2 | FM-page excluded; blank element ids / columns | **fixed**: every row has an element id or an explicit "none — not stored (reason)"; page rows in the forward count; multi-column homes listed | field-mapping.csv, coverage-report.md (368 / 368) |
| 8–10 | S4-9.4/9.5/9.6 | stored FM-op rows lack size / required / enum comparison | **fixed**: all 91 stored FM-op rows compared (own body schema or the same contract field row) | field-mapping.csv |
| 11 | S4-14.2 | report denominator | **fixed** with #7 | coverage-report.md |
| 12 | S4-8.9 | "On track" fallback examples | **fixed**: type-appropriate examples | data-requirements-inventory.csv |
| 13 | S4-8.7 | generic derived text | **fixed**: explicit formula for all 68 calculated fields | coverage/definitions.py FORMULA |
| 14 | S4-8.3 | empty / truncated size-format | **fixed**: no truncation; every row filled | data-requirements-inventory.csv |
| 15–16 | S4-8.10 / 1.4 | system and computed terms missing; glossary versions not cited | **fixed**: `system_terms` in glossary.json v0.2.7 and glossary.csv; every D-row names its entity term; versions cited in coverage/README.md | glossary.json, docs/planning/glossary.csv |
| 17 | S4-8.6 | privacy "confidential" vs "personal"; D rows all internal | **fixed**: "· personal data" marked; D rows take the highest class of the columns they read | data-requirements-inventory.csv |
| 18 | S4-12.6 | stale text and old S4 ids | **fixed**: feature-order line, role-access, ids renumbered to the new checklist | coverage/*.md, gen_docs.py, gen_coverage.py |
| 19–20 | S4-12.4 / 12.5 | no merged list / dispositions | **fixed**: this file | — |
| 21–22 | S4-1.3 / 3.3 | `design/frontend/pages/` stub; page rows unlinked | **fixed**: marked not yet written (owner frontend lane); page rows linked to elements | coverage/README.md, field-mapping.csv |
| 23 | S4-3.4 | not-stored op fields without disposition | **fixed**: explicit "none — not stored (reason)" + hand-over H7 | field-mapping.csv |
| 24 | S4-1.5 | model snapshot files not cited | **fixed** | coverage-report.md header |
| 25–27 | S4-5.1 / 5.3 / 10.3 | state models: markers, roles, update_check, service-only reasons | **fixed** | coverage/state-models.md §4–§8 |
| 28–29 | S4-12.1 / 7.1 | walked file list; owner confirmation | **partly fixed**: the six pass 1 files listed; owner confirmation **waiting for the developer** | docs/reviews/2026-12-10-db-requirements-coverage-review.md |
| 30 | S4-7.4 | change control active only after signing | **waiting for the developer** | locks/ |
| 31 | S4-15.1 | old commits lack requirement ids | **accepted (history)**: retrospective table kept; rule for future commits = hand-over H10 | coverage-report.md, handover.md |
| 32–33 | S4-10.5 / 15.3 | engine acceptance tests | **deferred by phase**: backend build | handover.md H4, H9 |
| 34 | S4-18.1 | gate signatures, old ids | ids **fixed**; signatures **waiting for the developer** | coverage/gate-signoff.md |
