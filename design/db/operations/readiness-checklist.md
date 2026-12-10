# Readiness checklist — before the schema ships in a build

- [x] Design tagged: `v0.5.1-db-claude-physical` (P7 freeze approval by the Developer still pending, `physical/P7_review_freeze.md` §4).
- [x] All tests in `design/db/physical/tests/` pass through the real migration path (97 on 2026-12-10); drift check `drift: none`; checker 0 errors on all three levels.
- [x] Changelog v001 generated and checked; master lists all versions.
- [x] Pragmas, startup checks and refusals tested (P5, P6, P7).
- [ ] Liquibase CLI cross-check (needs the `sqlite-jdbc` download; inputs §17 O1).
- [ ] On-device GO run in the official Flutter Android build: fresh install, kill-during-write, restore (S1-1.7; inputs §17 O6).
- [ ] Engine duties handed over to the backend lane (fetch merge, midnight job, first-start rows, "today", error mapping, backup).

Open items are tracked with owner, target and proof in `handover.md` (O1–O8).

## Go-live sign-off

| Role | Name | Date | Decision |
|---|---|---|---|
| Data owner / product owner | Developer | PENDING | — |
| Backend lane (engine duties) | backend lane | PENDING | — |

