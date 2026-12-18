# Requirements plan — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.0 · 2026-12-18 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer (owns the requirement set); written by Claude |
| Related | `problem.md`, `stakeholders.md`, `assumptions.md`, `open-questions.md`, `test-plan.md`, `glossary.csv` |

## 1. Scope

All requirements of version 1 of the Android app with its embedded engine: 260 product requirements in `docs/requirements/dk_bond_tracker_global_prd_20261130.json` (PRD 1.2.1) and 48 core data rules in `docs/requirements/db_claude_core_rules_psrs_20261209.json`. Together they are the 308 rows of the traceability list (RTM 1.3.1). Not in scope: a server, a web app, other users (`problem.md`).

## 2. Order of the work

Initial requirements (area documents, consolidated into the PRD on 2026-11-30) → foundations: glossary, non-functional (`design/nfr/`), interface (`contracts/`), design constraints, security (`design/security/`), Test Plan (`docs/planning/test-plan.md`) → design (database, back end, architecture, integration, deployment, observability; front end locked by the Developer) → requirements audit (step 4.2) → handoff and baseline (step 4.3) → Design Gate (6.1) → implementation.

The checklist puts the foundations before design. In this project the database and back-end designs were made first and locked, and the foundations were audited after them. Where a foundation changed a design, a change request was written (for example CR-API-06, CR-012, CR-BE-L-04).

## 3. How requirements were gathered

| Stakeholder group | Techniques | Where the notes are |
|---|---|---|
| Owner and user | document analysis of the owner's spreadsheet and the retired app (`legacy/`, reference only); prototypes (Stitch boards, locked in `frontend/confirmed/`); the owner's written rulings | area documents in `docs/requirements/` (`source` of the core data rules, dated rulings); `docs/reviews/fe-design/decisions-2026-12-17.md`; `design/db/inputs/inputs_baseline.md` |
| Security, privacy, accessibility, legal, operations | standards analysis (ASVS, MASVS, WCAG 2.2, ISO 25010), threat modelling | `design/security/`, `design/nfr/` |
| Outside data sources | analysis of their public pages, saved as fixtures | `contracts/third_party_contract.json`, `design/integration/fixtures/` |

Interviews and workshops did not happen: there is one person. Each ruling of the owner is stored with its date in the document it changed.

## 4. Kinds of requirement and their IDs

| Kind | ID | Example | Where |
|---|---|---|---|
| Business need | `PRD-<area>-n` | PRD-WL-1 | PRD › prd_items |
| Product (functional) requirement | `<area>-<group><n>` | WL-C4, PF-E3 | PRD › requirements |
| Business rule | `DBC-nn` | DBC-05 | core data rules |
| Non-functional | `NFR-<char>-nnn` | NFR-PERF-001 | `design/nfr/` |
| Security | `SEC-nn` | SEC-02 | `design/security/` |
| Interface | operation id in the contract | createPayment | `contracts/openapi.yaml` |
| Feature | `FEAT-nnn` | FEAT-164 | feature inventory, `x-feature-ids` in the contract |

**Difference from the checklist:** it asks for `FEAT-NNN.FR-n` and `BR-n`. The product requirements already carry stable area IDs, used in 308 RTM rows, 334 test cases and the contract. Renaming them would break those links, so the area IDs stay. Business rules use `DBC-nn`. No ID is ever reused: a replaced requirement keeps its ID with status "superseded".

## 5. What every requirement carries

ID, statement, rationale, source, owner, priority, status, version and verification method. Until 2026-12-18 the PRD had only the ID, the statement (`text`), the status, the phase and the check method. Step 4.2, batch 1 added the others to all 308 requirements (`attribute_rules` in both files):

- **Source:** the area document (PRD › area_index) and, for screen requirements, the locked board.
- **Owner:** the Developer.
- **Priority:** see §7.
- **Version:** `changed`, the date of the last change-log entry that names the requirement (the PRD change log has dates, not numbers); the file's own version line counts up with every change.
- **Verification method:** see §8.
- **Rationale:** written only where it follows from the source: 133 product requirements whose locked board shows them, and 36 core data rules with a recorded owner ruling. The other 139 are marked open (`rationale_status`) until a reason is written and the owner confirms it (§10).

## 6. How requirements are written

System requirements use the word SHALL with one obligation each (EARS style: "When …, the app SHALL …"). Acceptance criteria use Given / When / Then. Both templates are already used in the PRD.

## 7. Priority

MoSCoW, set from the phase. Version 1 (phase MVP, or the version-1 part of a split requirement) = **Must**; v1.1 = **Could**; on hold = **Won't this time**.

**Difference from the checklist:** it caps Must at about 60 % of the effort. Here 291 of 308 requirements are version 1. Version 1 is the owner's smallest useful app, so the cap is not met. Whether some version-1 requirements should become Should is a question for the owner (open-questions OQ-02).

## 8. Verification methods

| Check method in the PRD | Method (one per requirement) |
|---|---|
| ui_review | inspection (the page against the requirement) |
| logic_review | analysis |
| code_review | inspection |
| test | test |
| db_review (core data rules) | inspection of the database rule |

Besides its method, every requirement has its test case (TC-…) in the PRD, run at the level the Test Plan names. Each feature gets its own feature spec in the feature loop (checklist 08), and enters the build only after its handoff checklist is approved (checklist 09). User documentation is written for each release, before the staging app gets it.

## 9. Status values

| Checklist status | Status here |
|---|---|
| draft | not used: all 308 were approved by the owner |
| approved | accepted |
| implemented, verified | set in the RTM when the code exists and its test has passed |
| deferred | on_hold (and phase v1.1 for later ones) |
| retired | superseded (with `superseded_by`) |

## 10. Tools, reviews, baseline, time-box

- **Tools:** JSON documents in this repository, with GitHub pull requests and issues (`docs/adr/0004-requirements-tool.md`).
- **Reviews:** every change is audited by AGY and OpenCode in batches; the owner rules on findings that change scope.
- **AI-written requirements:** requirements drafted by Claude are marked (`drafted_by: Claude`) and checked against their source by the owner before the baseline.
- **Baseline:** at step 4.3 the approved set is tagged (`requirements-v1.0.0`), with a file list and SHA-256 in `docs/planning/requirements-baseline.md`. After that, every change needs a change request with its effect on design, tests, cost and date.
- **Time-box:** requirements steps 1–2 end at the handoff (step 4.3). An item still open then goes to `open-questions.md` with an owner and a date before the Design Gate, never into an open-ended extension.
