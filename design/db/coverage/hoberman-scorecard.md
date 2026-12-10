# Hoberman Data Model Scorecard — requirements and completeness (S4-12.2)

Model: physical v0.5.1 · scored 2026-12-10 by the db-claude modeller · confirmed by the owner at the S4 gate.

| Category (Hoberman) | Weight | Score | Evidence | Action |
|---|---|---|---|---|
| 1. Correctness: the model meets the requirements | 15 | 15 | 298/298 requirements and 324/324 ACs mapped (`coverage-report.md`); 73 tests | — |
| 2. Completeness: the model has everything it needs and nothing more | 15 | 14 | 188/188 contract fields have a home; 205/205 columns traced back; no orphan column | GAP-CK2-02 (contract nullability), waived with the contract owner until 2027-01-09 |

**Requirements + completeness: 29 / 30.** The other scorecard categories (structure, abstraction, conventions, readability, definitions, consistency, data) are scored in later batches (Logical, Physical).

## Conceptual model (CDM v0.2.6 · ERD v0.2.4) — all six categories (S6-4.8)

| Category | Score (0–10) | Evidence | Action |
|---|---|---|---|
| Requirements fit | 10 | every DBC requirement and contract entity traced (`conceptual_design.md` §10, §12.2; coverage run 1) | — |
| Completeness | 9 | 11 entities + 12 relationships; the system entities are deliberately added at Logical (§12.11) | none: recorded choice |
| Structure | 10 | no fan or chasm trap (§12.4); M:N kept as a note and resolved at Logical; EER total and overlapping-in-sequence (§12.5) | — |
| Readability | 9 | 3 named, colour-keyed areas; verbs both ways; legend; crow's-foot SVG | conceptual layout: lines cross 2 boxes in the generated SVG (drawn beneath the boxes) |
| Definitions | 10 | "This stores …" definition, owner, identity, states and sources per entity (§12.2); glossary v0.2.6 | — |
| Enterprise consistency | 9 | entity terms added to the project glossary `docs/planning/glossary.csv` (draft, Requirements owns approval) | the Requirements owner approves the glossary rows |

**CDM total: 57 / 60.**

