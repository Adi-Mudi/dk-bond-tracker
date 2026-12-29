# Migration plan

**Policy version 1.1 · 2026-12-10** (1.0 at P0/P6; 1.1 = checklist batch 9 additions). A change to this policy makes a new version and goes through change control (`design/db/locks/09_migrations_pass1_lock.md`).

**Source model:** `db/on-device/v001/` is built from `design/db/erd/physical_erd.json` **v0.5.1** (tag `v0.5.1-db-claude-physical`; freeze approved by the Developer 2026-12-10, `design/db/gates.md`) through `design/db/schema.sql` and `tools/db-changelog/build_changelog.py` (`--check` = 0 drift).

- **Order:** on-create pragmas → tables + indexes → views → triggers → seed → `user_version` (P6 §2), as changesets in `db/on-device/v001/`.
- **Phone:** `tools/db-changelog/migrate.py` applies each version in one transaction.
- **Rollback strategy:**
  1. **forward-only versions.** A failed version rolls back automatically: user_version and links are verified before COMMIT (P7).
  2. **A released version is never edited.** A fix is the next version (ADR-0005).
  3. **Data recovery:** restore the last verified Drive backup (operations/backup-and-restore.md). The engine takes a backup before a schema upgrade, a backend duty.
  4. Liquibase `rollback` blocks are not used, because the phone never runs Liquibase. Down-migrations on user data are riskier than backup restore.
- Planned at P0 §7 (2026-12-10) and approved before the first migration (P6).

## Policies added at checklist batch 9 (2026-12-10)

**Where each change is tracked — phone vs dev/CI (S11-3.2, 3.3):** the phone runs `tools/db-changelog/migrate.py`, which records only `PRAGMA user_version` (the applied version) — no per-changeset table, because a version is applied whole in one transaction or not at all. Dev and CI run Liquibase on the same files, which keeps `DATABASECHANGELOG` with id, author, checksum and time per changeset. Checksums: Liquibase checks them in CI; `build_changelog.py --check` fails if a released `vNNN/` file differs from git (frozen-version rule, ADR-0005); the phone checks only the version number, because the files ship inside the signed app.

**Contexts and labels (S11-3.8):** contexts are not used — every changeset applies in every environment, and no test data is in the changelog (tests build their own rows). Labels name the kind of change: `schema,pragma` (000), `schema` (010), `schema,view` (020), `schema,rule` (030), `seed` (040), `version` (090). A `v002+` changeset carries the same labels.

**Views and triggers (S11-2.8):** `runOnChange` is not used. A changed view or trigger is dropped and re-created in the next `vNNN/` folder, so the phone (which applies versions, not single changesets) gets it in the same atomic step.

**Preconditions (S11-3.7):** `migrate.py` already refuses: SQLite < 3.37, a foreign `application_id`, a newer `user_version`, and a version that leaves broken links (`foreign_key_check` before COMMIT). A `v002+` change that assumes something about existing data (no duplicates before a UNIQUE, no NULLs before a NOT NULL) starts with a `-- precondition:` query that must return no rows (for example the duplicates a new UNIQUE would reject); `migrate.py` runs it first and aborts the whole version with a clear error if any row comes back (the Liquibase equivalent is `preConditions onFail:HALT`). SQLite allows `RAISE` only inside triggers, so the check lives in the runner — added to `migrate.py` with the first version that needs it (M7).

**Release tags and rollback (S11-3.9):** forward-only (above). Each released schema version gets a git tag `db-vNNN` on the commit whose `db/on-device/vNNN/` ships, plus the app release tag.

**Existing user data in v002+ (S11-6.2, 6.3, 6.19, 7.3):**
- expand → backfill → contract: add the new column or table first (nullable or with a default), fill it in the same version, and drop the old one only in a later version after the app no longer reads it;
- `NOT NULL`, `UNIQUE` or a stricter `CHECK` on a table that may hold rows needs a default or a backfill and the precondition query above; never on an unchecked table;
- a change SQLite cannot do with `ALTER TABLE` uses the 12-step table rebuild (new table → copy → drop → rename); it is flagged `rebuild` in the changeset comment, and the version re-creates the table's indexes, triggers and views and must pass `build_changelog.py --check`, the full test suite and `foreign_key_check`;
- every `v002+` is rehearsed on the heavy load (`physical/tools/p3_workload.py` / `p8_measure.py`) and on a copy of a 12-month database before it ships; time and result go in the PR.

**Risk tiers and review (S11-5.2, 5.10, 5.18):**

| Tier | What | Review |
|---|---|---|
| Low | new nullable column, new table, new index, view text, seed row | PR + CI green + Developer approval |
| High | table rebuild, NOT NULL / UNIQUE / CHECK on existing rows, data change, anything on `app_settings` or `feedback_outbox` (personal data) | as Low + heavy-load rehearsal + restore test + an explicit "high risk" line in the PR |

The db-claude lane proposes; only the Developer approves and merges (AGENTS.md Q9) — the proposer never approves its own change. On GitHub this is backed by branch protection on `dev` (required review + required `db-migrate` check); the PR template's database checklist lists the gates.

**Audit record (S11-5.7, 8.7, 8.10):** each release's migration batch is traced by: issue → PR (author, reviewer, approval time) → CI run log (`db-migrate`) → git tag `db-vNNN`. The phone keeps only `user_version`. Every `v002+` changeset comment and its PR name the requirement or gap ids it implements (`coverage/handover.md` H10); `v001` traces through `schema.sql` to the coverage files (`coverage/backward-trace.csv`).

**Emergency change (S11-5.11):** none. There is no server to patch; a fix ships only as a new app release with a new `vNNN/` through the normal PR, CI and approval. If users must be protected sooner, the release can skip waiting periods, never the checks.

**Migration linter (S11-5.12):** `test_p9_lint.py` checks the schema rules on every run and CI runs `liquibase validate`. Liquibase policy checks (D15) are evaluated before Schema Lock (batch 11) — hand-over M3.

## Hand-over list — decided in Migrations, built or proved later (S11-8.15, S11-1.4)

| # | Item | Target subtab / lane | Proof expected | Status |
|---|---|---|---|---|
| M1 | Backup before a schema upgrade (engine) | Back End | `apps/backend/tests/test_database_upgrade.py`: a checked copy `bonds.before-vN.db` exists before the upgrade; no copy, no upgrade. The copy: it lives 30 days: the engine deletes it at the first start after that, only when the present database has the present version and is healthy (DBC-49, CR-041); a second upgrade replaces it earlier, by a new, checked copy with its own 30 days; until then it can hold bonds that were removed later, and after it there is no way back to the old version; an upgrade needs free space of 3 times the file with its write-ahead log, at most 146 MB for a file of 48.6 MB | done 2026-12-23 (CR-024); free space 2026-12-26 (CR-031, `test_feat237_store_upgrade.py`); 30 days 2026-12-26 (CR-041, `test_feat237_safety_copy.py`) |
| M2 | Liquibase CLI run in CI (`sqlite-jdbc`, physical P9 / operations O1) | CI on first push | `db-migrate.yml` Liquibase step green | open — first push |
| M3 | Liquibase policy checks / migration linter (D15, conventions S7) | Schema Lock (batch 11) | decision + CI step | open |
| M4 | On-device upgrade v001 → v002 on a real phone (operations O4) | Verification (build step 8) | run log | open by phase |
| M5 | Branch protection on `dev` (review + `db-migrate` required) | Developer, at merge time (outside the database design — Developer 2026-12-10) | GitHub settings | deferred by the Developer |
| M7 | `-- precondition:` support in `migrate.py` (+ test) | Migrations / Back End, with the first v002 that needs it | unit test: a failing precondition leaves the file unchanged | open |
| M6 | Naming, versions-by-folder, frozen released versions (conventions S1, S6) | Migrations | `build_changelog.py --check`, `test_p9_lint.py` | active |

