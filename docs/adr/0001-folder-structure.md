# ADR-0001: Folder structure tailoring (structure.json 1.0.0)

- Status: accepted
- Date: 2026-12-08
- Deciders: developer (direct order), PM session
- Manifest: `tools/structure/structure.json` (first accepted with manifestVersion 1.0.0; today 1.2.0, see Updates), schema-validated

## Context

The repository is being converted from a hobby-era layout to a professional-grade structure. The developer authored the folder standard as `tools/structure/structure.json` (converted from the Workshop/Folders tab pages) and ordered a folders-only restructure first, with content conversion one by one afterwards. Completed streams to preserve: front-end design, requirements, contracts, database design. `legacy/` is a frozen reference of the old structure and old code and must not be touched. Displaced files that cause trouble go to a second legacy system folder instead of being deleted.

## Decision

### Tailoring values (placeholders.tailoring.*.value)

| Placeholder | Value |
| --- | --- |
| platform-folder | `.github` |
| toolchain-version-file | `.python-version` |
| hooks-config | `.pre-commit-config.yaml` |
| editor-folder | `.vscode` |
| dependency-bot-config | `.github/dependabot.yml` |
| generated | `generated` |
| dependency-file | `apps/backend/pyproject.toml` (back end, Python) |
| lock-file | `apps/backend/requirements.txt` |
| app-entry-point | `app.py` |
| container-file | `Dockerfile` (unused while deploy/ is dropped) |
| test-config | `pytest.ini` |
| checker | `check_structure.py` |

### Roles dropped or held conditional-false in this project

| Role | Ruling |
| --- | --- |
| `apps/frontend/web/` + index.html / manifest.json / robots.txt / sitemap.xml | Dropped — platform scope is Android only (developer ruling 2026-11-24/25); entries marked conditional on "the project ships a web build" |
| `deploy/` | Conditional-false — release artifacts are the Android APK via the source platform; no container deployment |
| `shared/` | Conditional-false — one deployable part |
| `third_party/{name}/` | Conditional-false — package managers supply all code |
| `tests/characterization/{system}/`, `docs/migration/{system}/` | Conditional-false — `legacy/` is a frozen reference, not an active strangler program |
| `apps/frontend/integration_test/` | Kept as a role; populated during Flutter test conversion |

### Roles kept with special notes

| Role | Note |
| --- | --- |
| `legacy/` | FROZEN reference of the retired hobby-era app (old structure, old code). Never modified, never merged. Excluded from checker runs (`--exclude legacy`). |
| second legacy system folder | Displaced unwanted files that must not be deleted go to `legacy/pre-professional/` (the manifest's `legacy/{system}/` role, second instance). Contents listed in the restructure record before the move. |
| closed folders | The manifest was slimmed to the folder-skeleton standard (212 entries). `closed` was set to false on the 33 content-pending folders so real files can be added later without checker errors. It returns to true when content-level standards return. Still closed (fully enumerated): `docs/user/`, `apps/frontend/lib/features/`, `apps/frontend/store/`, `apps/backend/src/features/`, `tools/structure/`, `apps/frontend/lib/l10n/`, `db/on-device/`. |
| `neverCommitted` extension | Added: `node_modules/`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `.idea/`, `.IDE_Plans/`, `.agents/`, `.fleet/`, `.freebuff/`, `.kimi-code/`, `.tavily/`. Checker errors only on TRACKED files matching these patterns. |

### Root tooling dispositions (unlistedTopLevel findings)

| Path today | Disposition |
| --- | --- |
| `apps/backend/.importlinter.ini` | Stays at root (checkpoint 6.6: shared tooling config at root); manifest entry added during restructure |
| `.foundation_version`, `config/settings/email-guard/email-guard-allow.txt` | Stay at root; manifest entries added (foundation/platform tooling) |
| `apps/backend/pyproject.toml`, `apps/backend/requirements.txt`, `apps/backend/requirements-dev.txt` | Move to `apps/backend/` at code-conversion time (roles dependency-file / lock-file); root copies retired then |
| `run.sh`, `run.bat`, `setup.sh`, `setup.bat` | Move to `config/scripts/` |
| `scripts/` | Split: release scripts to `config/scripts/`, structure tooling to `tools/structure/` |
| `RELEASING.md` | Moves to `docs/release/` |

### Superseded

- ADR-005 (top-level contracts/design/db from the 2026-12-08 morning attempt) is superseded by this manifest-based standard: database DESIGN goes to `design/db/`, executable Liquibase to `db/`, front-end design to `design/frontend/` — not the morning's merged layout.

## Consequences

- The checker (`tools/structure/check_structure.py`) is the acceptance gate for every restructure batch; baseline 2026-12-08 records 183 errors (152 missing-required, 12 unlisted-top-level, 12 duplicate-content, 7 case).
- `design/frontend/stitch/confirmed/` is the frontend agent's lane; its move into `design/frontend/` happens only with lane-owner coordination, per the lane permission ruling.
- AGENTS.md store-lane sections (db-store, pre-commit projector gate) are stale after the db-store removal and hook removal; they are updated in the restructure.

## Updates

- **2026-12-20 (condition C7 of the Design Gate).** The manifest is at version 1.2.0; the tailoring above still applies. The checker now reports files in closed folders under the manifest's own rule key `unlistedFolderInClosedFolder` (it used a different word before, so the severity set in the manifest was not read; the default was the same, "error"). The run record is `docs/restructure/2026-12-08/README.md`.
- **Moves of the table "Root tooling dispositions".** Done: launcher scripts in `config/scripts/`, `RELEASING.md` in `docs/release/`. Still open until the code is written (condition C5): `apps/backend/pyproject.toml`, `apps/backend/requirements.txt`, `apps/backend/requirements-dev.txt` to `apps/backend/`; the two release scripts in `scripts/`.
- **"Not applicable yet" lines that changed.** `design/db/` and `db/` were rebuilt and locked on 2026-12-11.
