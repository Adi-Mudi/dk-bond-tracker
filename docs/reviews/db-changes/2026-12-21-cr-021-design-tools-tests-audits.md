# Database design change report — CR-021, design tools, tests and audit records moved (2026-12-21)

**No table, column, trigger, view, key or index changed. No SQL text changed.** PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | `design/db/tools/` → `tools/db-design/`; `design/db/physical/tools/` → `tools/db-physical/` | folder plan 2.5.545 keeps project tools in `tools/{tool}/`; the design folders hold design records only |
| 2 | `design/db/physical/tests/` (15 test files) → `tests/integration/` | the plan's home for tests that span parts; the CI test run now runs them too |
| 3 | `design/db/checklist_audit/` (briefs, dispositions, `reports/`) and the two audit reports of `logical/L6_audit/` and `physical/P7_audit/` → `docs/reviews/db-design/` (the two pairs of reports renamed `l6-audit-…`, `p7-audit-…`, so the names stay unique) | review records live in `docs/reviews/{gate}/` |
| 4 | Paths in the design documents, tools, tests and lock records updated; generated files rebuilt; locks rehashed | the files moved, the content did not |

**Open:** nothing.
