# Migration plan

- **Order:** on-create pragmas → tables + indexes → views → triggers → seed → `user_version` (P6 §2), as changesets in `db/changelog/v001/`.
- **Phone:** `db/tools/migrate.py` applies each version in one transaction.
- **Rollback strategy:**
  1. **forward-only versions.** A failed version rolls back automatically: user_version and links are verified before COMMIT (P7).
  2. **A released version is never edited.** A fix is the next version (ADR-0005).
  3. **Data recovery:** restore the last verified Drive backup (operations/backup-and-restore.md). The engine takes a backup before a schema upgrade, a backend duty.
  4. Liquibase `rollback` blocks are not used, because the phone never runs Liquibase. Down-migrations on user data are riskier than backup restore.
- Planned at P0 §7 (2026-12-10) and approved before the first migration (P6).
