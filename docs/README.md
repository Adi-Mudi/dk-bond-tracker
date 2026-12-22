# DK Bond Tracker — Documentation

Entry point for everything people-read. The machine-readable surface map is [INDEX.json](INDEX.json). The folder standard itself is [`tools/structure/structure.json`](../tools/structure/structure.json) (enforced by `tools/structure/check_structure.py`); the tailoring record is [`adr/0001-folder-structure.md`](adr/0001-folder-structure.md).

## Folder map

| Folder | What lives there |
| --- | --- |
| `adr/` | Project-level decision records; `0001-folder-structure.md` is the tailoring record |
| `ai/` | AI-assisted build records: use policy, tool register, skills, task template |
| `architecture/` | Early decision records of the documentation folders (`decisions/001` to `005`); system architecture lives in `design/architecture/` |
| `archive/` | Superseded documents, one folder per year |
| `build/` | Build-order records: feature order, story map, definitions of ready and done |
| `evidence/` | Evidence per feature and per release (current runs only; pre-professional evidence lives in `legacy/pre-professional/evidence/`) |
| `implementation/` | Implementation exit records (exit criteria, exit review) |
| `onboarding/` | `setup.md` — run the project locally |
| `operations/` | Operations records: incidents, postmortems, problems, changes, vulnerabilities, SLO and contract monitoring |
| `planning/` | Living planning documents: readiness document, design status, requirements documents, inventories, traceability matrix, glossary, open questions; signed lock records in `locks/` |
| `release/` | Release records: `RELEASING.md`, per-version notes/checklists/go-no-go/rollback, compliance texts |
| `requirements/` | The requirement suites: the global PRD and RTM and the core database rules are valid; files with status superseded are history |
| `restructure/` | Restructure runs, one folder per run (`2026-12-08/`) |
| `reviews/` | Audit and review records per area; database change reports in `db-changes/`; the Design Gate and the findings register in `design-gate/` |
| `specs/` | Feature specs: template and rules, pilot `FEAT-009.md`, lock records |
| `stack/` | Stack register and decision records |
| `status/` | Stage-flow status and release checklist records |
| `testing/` | Test cases, plans and defects — filled when the testing stage starts |
| `user/` | User documentation, Diátaxis: tutorials, how-to, reference, explanation (+ admin when needed) |
| `verification/` | Contract verification records |

At the docs root: `README.md` (this file), `INDEX.json`, `design_catalog.json`, `release_note_template.json` (path pinned by the legacy test suite).

## Where the other disciplines live

People-read records stay in `docs/`. The rest of the repository:

| Folder | What lives there |
| --- | --- |
| `design/` | The design baseline: `architecture/`, `apps/backend/`, `db/`, `deployment/`, `apps/frontend/`, `integration/`, `nfr/`, `security/`, each with its decision records and lock record |
| `contracts/` | The API contract `openapi.yaml`, its schemas, shared conventions, layer and third-party contracts, lock records |
| `db/` | Liquibase changelog (17 tables) and the migration runner of the phone; generated from `design/db/` |
| `apps/frontend/` | The Flutter scaffold and the confirmed page designs in `confirmed/` |
| `apps/backend/` | The Python engine; empty folders until the build starts |
| `observability/` | Telemetry design, runbooks and lock record |
| `tests/` | Tests that need more than one part of the app; empty until the build starts |
| `config/` | Runtime configuration and helper scripts |
| `tools/` | The folder standard, the version and lock checks, the checklists |
| `scripts/` | Two release scripts; they move to `config/scripts/` with the release work |
| `generated/`, `tmp/` | Build output and temporary files; only a placeholder is committed |
| `.github/`, `tools/git-hooks/`, `.agents/`, `.devcontainer/` | Automatic checks, git hooks, agent skills, ready-made development environment |

`legacy/` is a frozen reference of the old application and is never modified. `legacy/pre-professional/` holds displaced older files (moved, never deleted).

## Rules

1. One home per document — no copies at two paths.
2. A new top-level docs folder requires a decision record in `adr/` before creation.
3. Superseded documents are archived under `archive/YYYY/` with a pointer to their replacement, or marked superseded in place.
4. Every checkpoint of the folder standard is enforced by the checker; the pipeline runs it on every pull request.
