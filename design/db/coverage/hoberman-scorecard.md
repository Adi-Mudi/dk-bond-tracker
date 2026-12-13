# Hoberman Data Model Scorecard — requirements and completeness (S4-12.2)

Model: physical v0.5.1 · scored 2026-12-10 by the db-claude modeller · confirmed by the owner at the S4 gate.

| Category (Hoberman) | Weight | Score | Evidence | Action |
|---|---|---|---|---|
| 1. Correctness: the model meets the requirements | 15 | 15 | 304/304 requirements and 330/330 ACs mapped (`coverage-report.md`); all tests pass (120 on 2026-12-13, CR-011) | — |
| 2. Completeness: the model has everything it needs and nothing more | 15 | 14 | 188/188 contract fields have a home; 205/205 columns traced back; no orphan column | GAP-CK2-02 (contract nullability), waived with the contract owner until 2027-01-09 |

**Requirements + completeness: 29 / 30.** The other scorecard categories (structure, abstraction, conventions, readability, definitions, consistency, data) are scored in later batches (Logical, Physical).

## Conceptual model (CDM v0.2.6 · ERD v0.2.4) — all six categories (S6-4.8)

| Category | Score (0–10) | Evidence | Action |
|---|---|---|---|
| Requirements fit | 10 | every DBC requirement and contract entity traced (`conceptual_design.md` §10, §12.2; coverage run 1) | — |
| Completeness | 9 | 11 entities + 12 relationships; the system entities are deliberately added at Logical (§12.11) | none: recorded choice |
| Structure | 10 | no fan or chasm trap (§12.4); M:N kept as a note and resolved at Logical; EER total and overlapping-in-sequence (§12.5) | — |
| Readability | 9 | 3 named, colour-keyed areas; verbs both ways; legend; crow's-foot SVG | none: lines are routed around every table (0 crossings, `test_p9_layout.py`) |
| Definitions | 10 | "This stores …" definition, owner, identity, states and sources per entity (§12.2); glossary v0.2.6 | — |
| Enterprise consistency | 9 | entity terms added to the project glossary `docs/planning/glossary.csv` (draft, Requirements owns approval) | the Requirements owner approves the glossary rows |

**CDM total: 57 / 60.**


## Logical model (LDM v0.6.0) — completeness, structure, definitions, consistency with the CDM (S7-11.8)

Scored 2026-12-10 by the db-claude modeller after checklist batch 5.

| Category | Score (of 10) | Evidence | Action |
|---|---|---|---|
| Completeness | 10 | 17 tables cover 11 CDM boxes + 1 junction + 5 System-area tables; 205 columns incl. audit columns on every table; every column traced (`backward-trace.csv`) | — |
| Structure | 10 | every table BCNF + 4NF (L3 §7); keys and composite UNIQUEs declared; 14 links with delete and update rules; cycle-free insert order (L5 §10) | — |
| Definitions | 10 | every column has a meaning, domain, NULL meaning and source element (`dictionary.md`); glossary v0.2.8 holds every name word (checker B13 = 0) | — |
| Consistency with the CDM | 10 | every CDM box has a table (checker COVER = 0); subtypes and history follow the CDM | none: the developer-approved checker fix lets System-area tables carry the `system:` kind (Logical v0.6.1, checker 0 errors) |
| Rules | 10 | check rules on every code, count, amount and decimal field (70), defaults (23), business rules B1–B16 with error codes (L4 §5a) | — |

**LDM: 50 / 50.**
