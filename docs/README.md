# DK Bond Tracker — Documentation

Entry point for everything people-read. The machine-readable surface map is [INDEX.json](INDEX.json). The folder standard itself is [`tools/structure/structure.json`](../tools/structure/structure.json) (enforced by `tools/structure/check_structure.py`); the tailoring record is [`adr/0001-folder-structure.md`](adr/0001-folder-structure.md).

## Folder map

| Folder | What lives there |
| --- | --- |
| `adr/` | Project-level decision records; `0001-folder-structure.md` is the tailoring record |
| `ai/` | AI-assisted build records: use policy, tool register, skills, task template |
| `architecture/` | Governance rulings and gate records (`fix_round_rulings`, `documentation_issues_and_gate`) |
| `build/` | Build-order records: feature order, story map, definitions of ready and done |
| `evidence/` | Evidence per feature and per release (current runs only; pre-professional evidence lives in `legacy/pre-professional/evidence/`) |
| `implementation/` | Implementation exit records (exit criteria, exit review) |
| `onboarding/` | `setup.md` — run the project locally |
| `operations/` | Operations records: incidents, postmortems, problems, changes, vulnerabilities, SLO and contract monitoring |
| `planning/` | Living planning documents: feature/component inventories, feature-component map, traceability matrix, glossary |
| `release/` | Release records: `RELEASING.md`, per-version notes/checklists/go-no-go/rollback, compliance texts |
| `requirements/` | PSRS requirement suites (born-JSON, per initiative) — completed stream |
| `restructure/` | Restructure run records (inventory, findings, move map, verification) |
| `reviews/` | Review index, per-gate review records, audits, folder-lock reviews |
| `specs/` | Feature specs — reserved until the spec stage starts |
| `stack/` | Stack register and decision records |
| `status/` | Stage-flow status and release checklist records |
| `testing/` | Test plans, cases, reports, defects — reserved until the testing stage starts |
| `user/` | User documentation, Diátaxis: tutorials, how-to, reference, explanation (+ admin when needed) |
| `verification/` | Contract verification records |

At the docs root: `README.md` (this file), `INDEX.json`, `design_catalog.json`, `release_note_template.json` (path pinned by the legacy test suite).

## Where the other disciplines live

People-read records stay in `docs/`. The rest of the standard places machine-read and design material outside docs:

- `design/` — the design baseline: `architecture/`, `frontend/`, `backend/`, `security/`, `integration/`, `deployment/`, `nfr/`, one `adr/` folder per area, lock records
- `contracts/` — API and layer contracts, machine-read source of truth (`openapi.yaml`, `layers.md`, `errors.md`, `catalog.md`, `.spectral.yaml`)
- `db/` — Liquibase changelogs, seeds, schema snapshot (empty; database design was retired 2026-12-08 and will be rebuilt from scratch — see ADR-0001)
- `frontend/`, `backend/` — code, one folder per deployable part
- `observability/`, `tests/`, `config/`, `deploy/`, `tools/structure/` — telemetry, cross-stack tests, runtime config, manifests, the folder standard and its checker

`legacy/` is a frozen reference of the pre-professional application — never modified. `legacy/pre-professional/` holds displaced pre-professional-era files (moved, never deleted).

## Rules

1. One home per document — no copies at two paths.
2. A new top-level docs folder requires a decision record in `adr/` before creation.
3. Superseded documents are archived under `archive/YYYY/` with a pointer to their replacement, or marked superseded in place.
4. Every checkpoint of the folder standard is enforced by the checker; the pipeline runs it on every pull request.
