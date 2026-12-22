# Database design change report — CR-012, coverage only (2026-12-17)

**No table, column, trigger or index changed.** `schema.sql`, the ERDs and the migrations are untouched. PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | Requirement baseline PRD v1.1 → v1.2 (256 → 260): AF-A12, AF-A13 (nothing stored), ST-X7, ST-X8 (coming soon) | Developer decisions on the front-end gaps report |
| 2 | `moveBond.limitOverride` mapped to `bond_position.limit_override_minor` (the column existed) | missing since CR-API-04; the coverage tool stopped with an error |
| 3 | `prefs.gmailConnected` and 22 response fields mapped, with a formula for each calculated one | missing since contract 0.3.0 / CR-API-05 |

Result: contract fields mapped 377 of 377, requirements 308 of 308, `gen_coverage.py --check` targets met, 120 database tests pass. Lock record 02 (Requirements Coverage) v0.5.0 lists CR-012, pending signature.
