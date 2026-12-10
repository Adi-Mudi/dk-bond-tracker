# Readiness checklist — before the schema ships in a build

- [x] Design frozen: `v0.5.1-db-claude-physical`.
- [x] 73 tests pass through the real migration path; drift check `drift: none`.
- [x] Changelog v001 generated and checked; master lists all versions.
- [x] Pragmas, startup checks and refusals tested (P5, P6, P7).
- [ ] Liquibase CLI cross-check (needs the `sqlite-jdbc` download; inputs §17 O1).
- [ ] On-device GO run in the official Flutter Android build: fresh install, kill-during-write, restore (S1-1.7; inputs §17 O6).
- [ ] Engine duties handed over to the backend lane (fetch merge, midnight job, first-start rows, "today", error mapping, backup).
