# Hoberman Data Model Scorecard — requirements and completeness (S4-11.2)

Model: physical v0.5.1 · scored 2026-12-10 by the db-claude modeller · confirmed by the owner at the S4 gate.

| Category (Hoberman) | Weight | Score | Evidence | Action |
|---|---|---|---|---|
| 1. Correctness: the model meets the requirements | 15 | 15 | 298/298 requirements and 324/324 ACs mapped (`coverage-report.md`); 73 tests | — |
| 2. Completeness: the model has everything it needs and nothing more | 15 | 14 | 188/188 contract fields have a home; 205/205 columns traced back; no orphan column | GAP-CK2-02 (contract nullability), waived with the contract owner until 2027-01-09 |

**Requirements + completeness: 29 / 30.** The other scorecard categories (structure, abstraction, conventions, readability, definitions, consistency, data) are scored in later batches (Logical, Physical).
