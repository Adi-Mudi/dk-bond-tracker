# Go-live plan — database (checklist S12-7.x)

The database ships inside the app; "go-live" = the first release build that carries `db/changelog/v001/` (build step 8).

**Rollback / revert criteria (S12-7.2)** — any one stops the release (NO-GO) or reverts it:
- any test in `design/db/physical/tests/` fails, any `--check` reports drift or stale files, or the level checker reports an error;
- on the phone: a startup check fails (`quick_check`, `foreign_key_check`, `application_id`, version) or a migration error on a clean install;
- a restore of the test backup does not reproduce row counts and money totals, or takes > 5 min for 10k ledger rows;
- a screen read > 2 s on the reference phone, or any database call ≥ 50 ms in the slow-query log during the smoke test.
Revert = do not publish the build (the store keeps the previous version); for a user already on the new build, the restore of the last backup is the data path back (forward-only schema, `migration-plan.md`).

**First hours (S12-7.3):** there is no server to watch. During the smoke test and the first day of the Developer's own use: the startup checks run on every open, the slow-query log (≥ 50 ms) and any MigrationError are read from the engine log, and the Settings screen shows the backup age.

**Hypercare window (S12-7.12):** 72 hours after the first release on the Developer's phone. Who watches: the Developer (owner) with the backend lane. Daily review: engine log (errors, slow queries), one backup + restore, the data-quality profile (governance G6). Exit: 72 hours with no failed startup check, no slow query, a successful restore, and no open defect.

**14-day post-cutover audit (S12-7.15):** owner the Developer, at day 14: re-run the first real-data quality profile (null rates, ranges vs CHECK rules, row counts vs `coverage/entities.csv`), a backup + timed restore, `p8_measure.py` against the baseline, and a review of open hand-over items; result recorded in `evidence-pack.md`.

**Residual risks accepted for go-live (S12-7.11):** single-owner backup (2 copies, no WORM, `operations/backup-and-restore.md`); DrawDB re-import not possible with the tool (`physical/P7_review_freeze.md` §5); v1.1 inputs DBC-H1..H4 not in MVP (`coverage/README.md`).

**GO / NO-GO sign-off (S12-7.5, 7.9, 7.11)** — signed at build step 8, after the proofs marked "step 8" in `proof-plan.md`:

| Role | Name | Date | Decision |
|---|---|---|---|
| Product owner and data owner (UAT on real data) | Developer | PENDING (build step 8) | — |
| Backend lane (engine duties, hand-over items) | backend lane | PENDING (build step 8) | — |
| Database design (db-claude lane) | db-claude lane | 2026-12-11 | GO for the design: all design-time proofs in `proof-plan.md` pass (evidence-pack.md) |
