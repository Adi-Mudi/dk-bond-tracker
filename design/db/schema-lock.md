# Schema Lock — DK Bond Tracker database (checklist S13)

Baseline: **db-baseline 1.1.0** (locked 2026-12-11, tag `db-baseline-1.1.0`; 1.0.0 superseded the same day by CR-008, minor = additive) = schema `user_version` 1 (`db/on-device/v001/`, not yet released, so regenerated) · physical v0.6.0 · logical v0.7.0 · conceptual v0.2.5 (CDM text v0.2.7) · requirements v1.6 · NFR v1.0.6 (pack NFR-P4).

**CR-009 + CR-010 + CR-011 (2026-12-13, developer approved the db-claude database update and ordered the audit fixes — "fix and give me final DB design"; lock records 02–06 wait for the developer's signature):** CR-009 = 13 columns from the 4-way comparison (ADR-0009); CR-010 = `watchlistExpiry` job type and Data Sources DS-01..06 (ADR-0010); CR-011 = fixes from the AGY + OpenCode final audit — DS-03 merge priority seed, B17 final-exit rule, payment credit date / note empty until recorded, `field_sources` a JSON object, ST-X6 id, send_attempts traced to the contract (ADR-0011). Logical v0.9.0, Physical v0.9.0; 232 columns; 60 triggers; 304 requirements covered; checker 0/0/0; 120 tests; config audit PASS. The baseline stays `db-baseline-1.1.0` until the lock records are signed; then `db-baseline-1.2.0` (minor = additive).

## 1. Lock package (S13-1.1) — what the reviewers receive

| Part | Files |
|---|---|
| ER diagrams (3 levels, JSON + SVG) | `design/db/erd/{conceptual,logical,physical}_erd.{json,svg}`, `erd/README.md` |
| Data dictionary and index list | `design/db/dictionary.md`, `design/db/physical/index-list.md` |
| DDL and changelog (= the physical SQL export) | `design/db/schema.sql`, `db/on-device/` (master + `v001/`), `tools/db-changelog/migrate.py` |
| Requirements coverage | `design/db/coverage/` (coverage-report.md: every target met; gap-log.csv: 0 open gaps) |
| Governance and operations | `design/db/governance/`, `design/db/operations/` |
| Migration policy | `design/db/migration-plan.md` (v1.1) |
| Verification evidence | `design/db/verification/` (proof plan, evidence pack, configuration audit, go-live plan) |
| Locks, gates, decisions | `design/db/locks/`, `design/db/gates.md`, `design/db/adr/`, `design/db/standards_register.md` |
| Review records | `docs/reviews/db-design/` (briefs, AGY + OpenCode reports, `batchNN_dispositions.md`) |

## 2. Checks before the lock

| Item | Status | Evidence |
|---|---|---|
| All subtab gates (S13-1.2) | 9 of 9 signed (`gates.md`); lock records 02–06 re-signature pending after CR-009/010/011; Verification design-time GO recorded, build GO at step 8 | `gates.md`, `verification/go-live-plan.md` |
| Upstream versions current (S13-1.3) | requirements v1.6 approved; NFR v1.0.6 (NFR-P4); contract `contracts/openapi.yaml` (signed API style) — same versions as in `inputs/inputs_baseline.md` §3 | inputs §3 |
| All pass 1 locks signed (S13-1.4) | signed; CR-006 versions waiting for the Developer | `locks/` |
| Master ER diagram (S13-2.1) | every table, column and link on `physical_erd.json` (config audit: ERD = changelog) | `verification/config-audit.md` |
| Changelog on an empty database (S13-2.2) | 0 errors (`test_p6_migrations.py`, config audit) | tests |
| Rollback noted (S13-2.3) | forward-only versions; failed version rolls back atomically; data path back = verified backup restore | `migration-plan.md` |
| Growth decision (S13-2.4) | no partitioning (single ≤ 48.6 MB file, of it the rating sentences estimated 36.4 MB (404 bytes × 90,000 rows; CR-031); inputs §16); purge: raw snapshots after 1 day, alerts after the retention days; re-decide if the file passes 100 MB or a table passes 1 million rows | `operations/topology.md`, `physical/P8_measured_baseline.md` |
| Configuration audit (S13-3.2, 6.2) | changelog = schema.sql = ERD = dictionary: empty diff, with SHA-256 of every artefact | `verification/config-audit.md` |
| Cross-tab consistency (S13-3.3) | 188 / 188 contract fields have a home; 68 calculated fields with formulas; NFR numbers in `operations/topology.md` = NFR v1.0.6 | `coverage/field_register.csv`, `coverage/data-requirements-inventory.csv` |
| Privacy + security approved (S13-3.4) | Governance gate signed 2026-12-10 | `gates.md` |
| Restore drill (S13-3.5) | design-time drill passed (30,000 payments, counts + money totals equal, `test_p10_restore_volume.py`); timed phone drill at build step 8 | `verification/evidence-pack.md` |
| Terms match the glossary (S13-3.6) | checker glossary rules 0 errors (conceptual box names, logical name words); glossary.csv rows are draft until the Requirements owner approves them | `conceptual/glossary.json` v0.3.0, `docs/planning/glossary.csv` |
| Functional configuration audit (S13-6.1) | 304 requirements / 330 acceptance criteria mapped; 38 rules each with enforcement + a test id; DB-level tests pass; engine-side tests open by phase (coverage H4, H9) | `coverage/coverage-report.md` |
| Standards register closed (S13-6.3) | D15 decided — see §5 | `standards_register.md` |
| Decision log (S13-6.4) | ADR-0001 engine · 0002 keys · 0003 delete · 0004 tenancy · 0005 changelog naming · 0006 SVG · 0007 audit columns · 0008 row version · 0009 fetch limits / error detail / backup check (CR-009) · 0010 watchlist expiry job + Data Sources (CR-010) · 0011 final-audit fixes (CR-011); linked to this baseline | `adr/` |
| DPIA outcome (S13-6.6) | "not required", decided by the Developer 2026-12-10 | `inputs/inputs_baseline.md` §9, §20 |
| Input coverage (S13-8.6) | 67 / 71 done; the 4 pending (DBC-H1..H4) waived — §3 | `coverage/README.md` |
| Coverage report + gap log (S13-8.9) | every target met; 0 open gaps (GAP-CK2-02 waived to 2027-01-09) | `coverage/coverage-report.md`, `coverage/gap-log.csv` |

## 3. Waivers and open items, each with owner and expiry (S13-4.2)

| Item | Owner | Reason | Expiry / review |
|---|---|---|---|
| Two-pass rule (pass 2 before pass 1 lock) | Developer | design built before the rule existed | approved 2026-12-10; permanent for this baseline |
| GAP-CK2-02 contract nullability | contract owner | company/name may be empty after an offline save | 2027-01-09 |
| DBC-H1..H4 (v1.1 inputs) | Developer | not in MVP | at the v1.1 release plan, latest 2027-06-30 |
| Build-step-8 proofs (GO run, timed restore, APK checks, UAT) | Developer + backend lane | need the phone build | build step 8 |
| Engine tests H4/H9, hand-over items | backend lane | need the engine | backend build |
| Liquibase CLI run in CI | db-claude lane | first push | first push |
| DrawDB SQL re-import | db-claude lane | tool has no SQL import | when DrawDB gains SQL import |
| Branch protection / code owners (S13-8.1) | Developer | outside the design (Developer ruling) | at merge time |

## 4. Risk register review (S13-6.5) — reviewed 2026-12-11, next review at build step 8

R1 loss · R2 leak · R3 wrong source data · R4 upgrade failure · R5 growth · R6 wrong user entry · R7 old device SQLite — owner Developer, treatments in `inputs/inputs_baseline.md` §13; all still valid; no new risk found by the checklist audit.

## 5. D15 migration linter — decision (S13-6.3)

Liquibase policy checks are a paid Liquibase feature and need the JDBC driver; the design uses instead: `test_p9_lint.py` (naming, types, STRICT, reserved words), `liquibase validate` in CI, `build_changelog.py --check` (released versions frozen) and `config_audit.py --check`. D15 = **confirmed with this alternative**; the register entry is updated under CR-006.

## 6. After the lock

- **Change control (S13-5.1, 8.8):** any change = change request → impact on tables, migrations and contract → DrawDB first, re-export → new `vNNN/` → new baseline tag (`gen_locks.py --change-request`).
- **Re-lock triggers (S13-5.2):** a new entity class, a new personal-data class, tenancy, or an engine change → full re-review of all subtabs.
- **Version rule (S13-8.3):** baseline semver — major = breaking for the contract or the engine; minor = additive (new table / nullable column); patch = no shape change (text, comments).
- **Drift detection (S13-8.2):** CI on every change (`build_changelog --check`, `config_audit --check`); on the phone every start (`user_version`, `quick_check`, `foreign_key_check`) — there is no server to diff on a schedule.
- **Consumers (S13-8.4):** Python engine repository layer (backend lane) · contract `contracts/openapi.yaml` (contract owner) · tests and CI (db-claude lane) · backup/restore feature (backend lane). No reports or exports read the file (ST-D1).
- **Communication (S13-4.4):** Back End, Contract, Testing and Operations are told the baseline version through `gates.md` and the hand-over lists when the lock is signed.
- **Branch (S13-4.5):** design work stays on `db-claude`; it is merged only by the Developer after this lock.

## 7. Lessons learned for the checklist (S13-8.5)

1. The two-pass rule should be in the checklist from the start; adding it later forces a retrospective waiver.
2. The checker's B15 rule needed a `system` kind for System-area tables (fixed in this branch).
3. Generated records (dictionary, index list, coverage, locks, config audit) with `--check` in CI removed most stale-text findings; hand-written status lines were the main source of later findings.
4. Phone-only proofs need their own phase in the checklist (build step 8) so design-time audits can mark them "open by phase".

## 8. Lock decision (S13-4.3)

| Decision | Deciders | Date |
|---|---|---|
| **LOCKED WITH CONDITIONS** — conditions = the open items in §3 · baseline tag `db-baseline-1.1.0` (CR-008 row_version, Developer instruction 2026-12-11) | Developer (product owner, tech lead, data owner) | 2026-12-11 |
