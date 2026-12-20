# Restructure run — 2026-12-21

PROVISIONAL until the Developer signs.

| | |
|---|---|
| Order | the Developer, 2026-12-21: "i have updated folder structure, could you migatre to new folder structre, only re arrange no remove" |
| Standard | `tools/structure/structure.json` 2.5.518 (the Developer's new tools kit), tailored for this project (`tailoredFrom` 2.5.518, real names in the tailoring values) |
| Rule | move only: no file deleted; file content kept, except the paths written inside files |

## What was found

The new plan, checked against the folders as they were: 13 top-level items outside the plan and 39 folders that the plan does not name (`legacy/` left out).

## Batch 1: what was moved (`git mv`, history kept)

| Old place | New place | Why (plan entry) |
|---|---|---|
| `frontend/` (Flutter project) | `apps/frontend/` | `apps/frontend/` Flutter app |
| `frontend/confirmed/` (locked Stitch screens) | `design/frontend/stitch/confirmed/` | `design/frontend/stitch/` Stitch exports. Files byte-identical; the locked design is unchanged |
| `backend/` | `apps/backend/` | `apps/backend/` server code |
| `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, `.importlinter.ini` | `apps/backend/` | `apps/backend/{dependency-file}`; the earlier run (2026-12-08) had this move open |
| test settings from `pyproject.toml` | `tests/pytest.ini` | `tests/{test-config}`; the root test run still finds them |
| `scripts/` (2 release scripts) | `config/scripts/` | `config/scripts/`; the earlier run had this move open |
| `.githooks/` | `tools/git-hooks/` | `tools/{tool}/` |
| `.email-guard-allow` | `config/settings/email-guard/email-guard-allow.txt` | `config/settings/{area}/`; no tool in the repository reads it |
| `db/changelog/` (`v001/`, master list, connection settings) | `db/on-device/` | `db/on-device/{schema-version}/`; database change record CR-020 |
| `db/tools/` | `tools/db-changelog/` | `tools/{tool}/` |
| `contracts/spectral/` | `tools/spectral-rules/` | `tools/{tool}/`; `contracts/.spectral.yaml` points there |
| `contracts/fixtures/README.md` | `tests/fixtures/contract-fixtures.md` | `tests/fixtures/` |
| `observability/templates/` | runbook template → `observability/runbooks/`; incident, postmortem, problem templates → `docs/operations/incidents/`, `postmortems/`, `problems/` | one home each |
| `design/architecture/diagrams/` | `design/architecture/` | no sub-folder in the plan |
| `design/frontend/foundations/`, `guidelines/`, `patterns/` (one file each) | `design/frontend/themes.md`, `guidelines.md`, `patterns.md` | no sub-folder in the plan |
| `docs/reviews/fe-design/pictures/` | `docs/reviews/fe-design/` | `docs/reviews/{gate}/` has no sub-folder |
| `docs/specs/locks/` | `docs/planning/locks/` | lock records of the requirement documents |
| `docs/architecture/decisions/` | `docs/adr/` | project-level decisions |
| `docs/requirements/`, `docs/status/` | `docs/planning/` | living requirement documents |

Local files that git does not track (build output, IDE files in `frontend/`, caches in `db/tools/`) were moved with their folders. Empty old folders were removed.

## What changed inside files

Only paths. Every text that named an old place now names the new one (354 files, then the generated documents were rebuilt). Not touched: `legacy/`, the locked Stitch screens, the Developer's tools kit, `CHANGELOG.md` files, the 2026-12-08 record and old auditor reports (they say what was true on their day).

Locks: every current lock record rehashed; the contract baseline got CR-API-15, the database locks CR-020 (`docs/reviews/db-changes/2026-12-21-cr-020-new-folder-plan.md`), and the feature spec FEAT-009 a new version 0.9.2 with its lock record. No requirement, operation, schema, table or screen changed.

The automatic checks that name paths were updated in the same commit: `.github/workflows/ci.yml` (install file and layer guard), `db-migrate.yml` (builder path). The folder checker `tools/structure/check_structure.py` was kept (the new kit has none) and reads the new plan.

## How it was verified

All local checks pass (versions, locks, contract lock, database tests and drift, back-end and requirement generators) except the two items below. The folder check: 30 errors left, all in batch 2.

## Still open

- **Batch 2:** the plan has no place for the sub-folders of the database design (`design/db/`: `checklist_audit`, `conceptual`, `inputs`, `logical`, `physical`, `tools`), of the back-end design (`design/backend/`: 14 stage folders) and for `contracts/schemas/`. These hold locked design files; the way to place them waits for the Developer's choice.
- **New kit checkpoint:** the back-end checklist in kit 2.5.518 has a new point 10-3.8 "One settings list" (`design/backend/settings.json`). The back-end count check shows it as not yet written; it is design work, not a move.
