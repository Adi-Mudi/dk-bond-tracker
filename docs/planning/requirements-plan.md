# Requirements plan — DK Bond Tracker

| | |
|---|---|
| Version | 0.2.0-dev.4+owner-check-explained · 2026-12-26 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer (owns the requirement set); written by Claude |
| Related | `problem.md`, `stakeholders.md`, `assumptions.md`, `open-questions.md`, `test-plan.md`, `glossary.csv` |

## 1. Scope

All requirements of version 1 of the Android app with its embedded engine: 288 product requirements in `docs/planning/dk_bond_tracker_global_prd_20261130.json` (PRD 1.6.0) and 49 core data rules in `docs/planning/db_claude_core_rules_psrs_20261209.json`. Together they are the 337 rows of the traceability list (RTM 1.6.0; WL-D9 and PF-E10 added 2026-12-19 from the Developer's front-end answers FE-S-10 and FE-S-15; WL-C15 to WL-C28 and DS-07 added 2026-12-25 from FEAT-009; DBC-49 added 2026-12-26 from FEAT-237). Not in scope: a server, a web app, other users (`problem.md`).

## 2. Order of the work

Initial requirements (area documents, consolidated into the PRD on 2026-11-30) → foundations: glossary, non-functional (`design/nfr/`), interface (`contracts/`), design constraints, security (`design/security/`), Test Plan (`docs/planning/test-plan.md`) → design (database, back end, architecture, integration, deployment, observability; front end locked by the Developer) → requirements audit (step 4.2) → handoff and baseline (step 4.3) → Design Gate (6.1) → implementation.

The checklist puts the foundations before design. In this project the designs (database, back end, contract, architecture, integration, non-functional, deployment, observability) were made and locked first, and the Test Plan, the design constraints and the requirements audit come after them. After the Design Gate, each feature runs the feature loop: feature spec → handoff checklist → build. Where a foundation changed a design, a change request was written (for example CR-API-06, CR-012, CR-BE-L-04).

## 3. How requirements were gathered

| Stakeholder group | Techniques | Where the notes are |
|---|---|---|
| Owner and user | document analysis of the owner's spreadsheet and the retired app (`legacy/`, reference only); prototypes (Stitch boards, locked in `design/frontend/stitch/confirmed/`); the owner's written rulings | area documents in `docs/planning/` (`source` of the core data rules, dated rulings); `docs/reviews/fe-design/decisions-2026-12-17.json`; `design/db/inputs/inputs_baseline.json` |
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
| Interface requirement | `IR-NNN` | IR-002 | `docs/planning/interface-requirements.md` (every boundary the app crosses) |
| Outside interface | `IF-EXT-nnn` | IF-EXT-001 | `contracts/third_party_contract.json` (the integration seams that realise IR-003…007) |
| Component | a group letter and a number | E1, W12 | `docs/planning/component-inventory.html` |
| Design constraint | `DC-nnn` | DC-001 | `docs/planning/design-constraints.md` (27 constraints, written in the design-constraints checklist 05; assumptions stay in `assumptions.md`) |

**Difference from the checklist:** it asks for `FEAT-NNN.FR-n`, `BR-n`, `IR-NNN` and `CMP-NNN`; `IR-NNN` is used as asked for the interface requirements (2026-12-19). The product requirements already carry stable area IDs, used in 310 RTM rows, 310 test cases (with 339 acceptance criteria) and the contract. Renaming them would break those links, so the area IDs stay. Business rules use `DBC-nn`, the integration seams keep `IF-EXT-nnn` (each realises an IR row), and components the IDs of the component inventory (`CMP-` is already taken by the compatibility NFRs, `NFR-CMP-nnn`). No ID is ever reused: a replaced requirement keeps its ID with status "superseded".

### Old IDs still cited

The ten requirement suites of 2026-11-09 to 2026-11-23 were written before the PRD. They carry the status superseded since 2026-12-20 and are history; `frontend_redesign_track_brief_20261123.json` is a design brief, not a requirement document.

Some locked designs and change logs still cite IDs from documents written before the PRD. They are not requirements of the set; this table gives the current ID for each.

| Old ID | Came from | Current requirement |
|---|---|---|
| BR-S23 (never defined; cited in `contracts/openapi.yaml` watchlistAutoDeleteDays, the domain model and two change logs) | the watchlist auto-delete ruling of 2026-12-05 | WL-X7 and ST-X5, both superseded by DBC-11 (no automatic deletion in version 1); returns with approval as DBC-H2 (coming soon) |
| AF-01 to AF-15, PV-nn, LIQ-nn | `docs/planning/isin_autofetch_psrs_20261112.json` | generalised by DS-01 to DS-06 and the core data rules (for example DBC-28, DBC-39); **AF-nn with two digits is not the App Frame prefix** (AF-A, AF-X) |
| ILF-nn | `docs/planning/isin_lookup_forms_psrs_20261117.json` | WL-C and DBC rules that cite them (for example DBC-28 replaces ILF-05) |

## 5. What every requirement carries

ID, statement, rationale, source, owner, priority, status, version and verification method. Until 2026-12-18 the PRD had only the ID, the statement (`text`), the status, the phase and the check method. Step 4.2, batch 1 added the others to all 308 requirements of that day, and the 2 added on 2026-12-19 carry them too (`attribute_rules` in both files):

- **Source:** the area document (PRD › area_index) and, for screen requirements, the locked board.
- **Owner:** the Developer.
- **Priority:** see §7.
- **Version:** `changed`, the date of the last change-log entry that names the requirement (the PRD change log has dates, not numbers); the file's own version line counts up with every change.
- **Verification method:** see §8.
- **Rationale:** written only where it follows from the source: 133 product requirements whose locked board shows them, and 44 core data rules with a recorded owner decision. The other 131 are marked open (`rationale_status`) until a reason is written and the owner confirms it (§11).

## 6. How requirements are written

System requirements use the word SHALL with one obligation each (EARS style: "When …, the app SHALL …"). Acceptance criteria use Given / When / Then. Both templates are already used in the PRD.

## 7. Priority

MoSCoW, set from the phase and status in the RTM. Version 1 (phase MVP, or the version-1 part of a split requirement) = **Must**; v1.1 = **Could**; on hold or coming soon = **Won't this time**; a replaced requirement (status superseded) has no priority (`none (superseded)`) because it is not built.

**Difference from the checklist:** it caps Must at about 60 % of the effort. Here 323 of 337 requirements are version 1. Version 1 is the owner's smallest useful app, so the cap is not met. Whether some version-1 requirements should become Should is a question for the owner (open-questions OQ-02).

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
| draft | each requirement carries accepted, but the PRD as a document is still `draft`: the owner approves the set at the baseline (step 4.3). The core data rules carry their recorded approval (2026-12-10) |
| approved | accepted |
| implemented, verified | set in the RTM when the code exists and its test has passed |
| deferred | on_hold (and phase v1.1 for later ones) |
| retired | superseded (with `superseded_by`) |

## 10. Who does what

| Kind | Writes | Reviews | Approves | Informed |
|---|---|---|---|---|
| Business needs, product requirements | Claude, from the owner's rulings and the locked boards | AGY, then Kimi | the Developer | — (one person) |
| Business rules (DBC) | Claude (database lane) | AGY, then Kimi | the Developer as data owner | back-end and front-end designs through change requests |
| Non-functional, security, interface | Claude (their design stage) | AGY, then Kimi; AGY also as security reviewer | the Developer | the Test Plan and the RTM |
| Design constraints | Claude (checklist 05) | AGY, then Kimi | the Developer | all designs |
| Features, components, outside interfaces | Claude (feature inventory, component inventory, third-party contract) | AGY, then Kimi | the Developer | the RTM and the feature map |

**Reviews by area.** Security, non-functional (performance, accessibility, legal), observability (operations) and integration were each written and audited by AGY and OpenCode in their own design stage. Privacy, legal and support are self-assessed by the Developer: there is no other person, and no support desk (the Developer is builder, operator and only user; `design/backend/output-gate/output-gate.json`, support handover). The product requirements that touch these areas (hidden amounts, consent, accessibility of each page) are reviewed now, in step 4.2, and through the open front-end points (open-questions OQ-03).

- **Conflicts:** when two requirements contradict each other, Claude writes both down with their sources and sends them to the Developer, who decides within 5 working days. The decision is recorded with its reason in the document it changes, and the losing requirement gets status superseded with `superseded_by`.
- **Baseline signer:** the Developer, as product owner, architect and QA lead (one person), signs the requirements baseline record at step 4.3 (PROVISIONAL until step 6.2).

## 11. Tools, reviews, baseline, time-box

- **Tools:** JSON documents in this repository, with GitHub pull requests and issues (`docs/adr/0004-requirements-tool.json`).
- **Reviews:** every change is audited by AGY first and by Kimi last, in a new session each time (OpenCode until 2026-12-22); the owner rules on findings that change scope.
- **AI-written requirements:** the existing 308 were drafted with AI help and approved by the owner document by document (status accepted; `approval_record` of the core data rules). They are **not yet marked one by one**. From now on, a requirement that Claude writes or changes gets `drafted_by: Claude` and `owner_check: open`, and its words stay unconfirmed until the owner has checked them against the source, at the latest at the final signature (step 6.2). `status: accepted` on such a requirement means that the decision is the Developer's; `owner_check: open` means that Claude's wording of it is not confirmed yet. Marking the existing 308 is another task and is done before the baseline (step 4.3).
- **Baseline:** at step 4.3 the approved set is tagged (`requirements-v1.0.0`), with a file list and SHA-256 in `docs/planning/requirements-baseline.md`. After that, every change needs a change request with its effect on design, tests, cost and date.
- **Time-box:** requirements steps 1–2 end at the handoff (step 4.3). An item still open then goes to `open-questions.md` with an owner and a date before the Design Gate, never into an open-ended extension.
