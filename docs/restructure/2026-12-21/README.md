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
| `contracts/fixtures/README.md` | `tests/fixtures/contract-fixtures.json` | `tests/fixtures/` |
| `observability/templates/` | runbook template → `observability/runbooks/`; incident, postmortem, problem templates → `docs/operations/incidents/`, `postmortems/`, `problems/` | one home each |
| `design/architecture/diagrams/` | `design/architecture/` | no sub-folder in the plan |
| `design/frontend/foundations/`, `guidelines/`, `patterns/` (one file each) | `design/frontend/themes.json`, `guidelines.json`, `patterns.json` | no sub-folder in the plan |
| `docs/reviews/fe-design/pictures/` | `docs/reviews/fe-design/` | `docs/reviews/{gate}/` has no sub-folder |
| `docs/specs/locks/` | `docs/planning/locks/` | lock records of the requirement documents |
| `docs/architecture/decisions/` | `docs/adr/` | project-level decisions |
| `docs/requirements/`, `docs/status/` | `docs/planning/` | living requirement documents |

Local files that git does not track (build output, IDE files in `frontend/`, caches in `db/tools/`) were moved with their folders. Empty old folders were removed.

## What changed inside files

Only paths. Every text that named an old place now names the new one (354 files, then the generated documents were rebuilt). Not touched: `legacy/`, the locked Stitch screens, the Developer's tools kit, `CHANGELOG.md` files, the 2026-12-08 record and old auditor reports (they say what was true on their day).

Locks: every current lock record rehashed; the contract baseline got CR-API-15, the database locks CR-020 (`docs/reviews/db-changes/2026-12-21-cr-020-new-folder-plan.json`), and the feature spec FEAT-009 a new version 0.9.2 with its lock record. No requirement, operation, schema, table or screen changed.

The automatic checks that name paths were updated in the same commit: `.github/workflows/ci.yml` (install file and layer guard), `db-migrate.yml` (builder path). The folder checker `tools/structure/check_structure.py` was kept (the new kit has none) and reads the new plan.

## Batch 2: design sub-folders (after the Developer's kit 2.5.545)

The Developer answered the open question with kit 2.5.545: the plan now names the design sub-folders (`design/db/inputs`, `conceptual`, `logical`, `physical`; the back-end stage folders; `contracts/schemas/`), so the locked design files stay where they are. What was still outside the plan moved:

| Old place | New place | Why (plan entry) |
|---|---|---|
| `design/backend/async/`, `auth/`, `runtime/` | `design/backend/async-jobs/`, `auth-security/`, `runtime-config/` | the plan's names for these stage folders |
| `design/backend/coverage/` (2 generated files) | `design/backend/inputs/` | traceability of the requirements the back end uses |
| `design/backend/checklist-audit/` | `docs/reviews/be-design/` | `docs/reviews/{gate}/` |
| `design/backend/tools/` | `tools/be-design/` | `tools/{tool}/` |
| `design/db/checklist_audit/` (with `reports/`), `logical/L6_audit/`, `physical/P7_audit/` | `docs/reviews/db-design/` | `docs/reviews/{gate}/`; database change record CR-021 |
| `design/db/tools/`, `design/db/physical/tools/` | `tools/db-design/`, `tools/db-physical/` | `tools/{tool}/` |
| `design/db/physical/tests/` | `tests/integration/` | `tests/integration/` |

The folder rule in `CLAUDE.md` (back-end design stage folders) now names the new folder names.

## Audit round 1 — what was kept on purpose

- **The Developer's tools kit keeps `db/changelog/`.** The plan (`tools/structure/structure.json`) and four checklists name `db/changelog/` for a server-side Liquibase changelog. This app has none: its only changelog is the on-device one in `db/on-device/` (plan entry `db/on-device/{schema-version}/`), so the conditional `db/changelog/` entries stay unused. The kit's own texts are the Developer's and are not edited here; read `db/changelog/` in them as `db/on-device/` for this project.
- **The locked Stitch screens keep their old self-paths.** About 20 files in `design/frontend/stitch/confirmed/` (`INDEX.json`, `STITCH_LOCK_REGISTRY.json`, the manifests, `DESIGN.md`, …) still write `frontend/confirmed/`. They are locked and byte-identical to the approved import, so they are left as they are; the path means `design/frontend/stitch/confirmed/` today.
- **`tmp/.gitkeep` taken out of version control** (audit round 1, AGY): the plan keeps `tmp/` as local scratch that is never committed. The empty file stays on disk; nothing was deleted.
- **The kit's checklists:** when the implementation steps run (02_stack 3.2, 03_foundation, 08_db-build), their `db/changelog/` points are answered for `db/on-device/` (OpenCode round 2 note).
- **Old review records** (briefs and responses of earlier batches) keep the paths of their day.

## How it was verified

After batch 2 all local checks pass, the folder check included, except the back-end count check (the new kit checkpoints below).

## Still open

- **New kit checkpoints (not a move):** the back-end checklist of kits 2.5.518 and 2.5.545 has 16 new points (section 4: +3, section 5: +3, section 6: +3, section 7: +3, section 10: +4), for example 10-3.8 "One settings list" (`design/backend/settings.json`). The back-end count check (`tools/be-design/check_counts.py`) lists them as not yet written. They are design work for a separate batch.
