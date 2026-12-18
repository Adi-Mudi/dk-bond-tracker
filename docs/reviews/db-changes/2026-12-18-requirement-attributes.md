# Database design change report — requirement attributes (2026-12-18)

**No table, column, trigger or index changed, and no rule text changed.** `schema.sql`, the ERDs, the migrations and the tests are untouched. PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | `docs/requirements/db_claude_core_rules_psrs_20261209.json` 1.7.0 → 1.8.0: every one of the 48 rules now carries `priority`, `owner`, `verification_method` and `changed` | requirements audit step 4.2, overview checklist 2.7: each requirement carries its attributes |
| 2 | `rationale` added to 36 rules, taken from the owner ruling already written in `source`; the other 12 are marked open until the owner confirms a written reason | 2.7 and 7.6: each requirement says why it exists; nothing is invented |
| 3 | `attribute_rules` added to the file: how each attribute is set | so the values can be checked |

Priority follows the RTM: 42 Must, 2 Must for the version-1 part (DBC-04, DBC-07), 4 Won't this time (DBC-H1 to DBC-H4, on hold).

Checks after the change: `design/db/tools/gen_coverage.py --check` targets met (308 of 308), config audit PASS, lock drift none, `tools/versioning/check_locks.py` 0 problems. The back-end evidence manifest was re-recorded as BE-GO-14 because the PRD checksum it stores changed.
