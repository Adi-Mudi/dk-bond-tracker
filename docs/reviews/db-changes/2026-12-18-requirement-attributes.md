# Database design change report — requirement attributes (2026-12-18)

**No table, column, trigger or index changed, and no rule text changed.** `schema.sql`, the ERDs, the migrations and the tests are untouched. PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | `docs/requirements/db_claude_core_rules_psrs_20261209.json` 1.7.0 → 1.8.0: every one of the 48 rules now carries `priority`, `owner`, `verification_method` and `changed` | requirements audit step 4.2, overview checklist 2.7: each requirement carries its attributes |
| 2 | `rationale` added to 44 rules, taken from the owner decision already written in `source` (ruling, lock, approval or accepted recommendation); the other 4 (DBC-39 to DBC-41, whose source is an audit, and DBC-H4) are marked open until the owner confirms a written reason | 2.7 and 7.6: each requirement says why it exists; nothing is invented |
| 3 | `attribute_rules` added to the file: how each attribute is set | so the values can be checked |
| 4 | DBC-04 and DBC-07 `phase` MVP → split, as the RTM and their own `phase_note` already said | statuses in step with the RTM (audit round 1) |

Priority follows the RTM: 42 Must, 2 Must for the version-1 part (DBC-04, DBC-07), 4 Won't this time (DBC-H1 to DBC-H4, on hold).

**Change request:** recorded as CR-013 in database lock 02 (requirements coverage) v0.5.0, pending the Developer's signature, because `design/db/coverage/requirement-extraction.csv` carries the DBC-09 criterion.

Checks after the change: `design/db/tools/gen_coverage.py --check` targets met (308 of 308), config audit PASS, lock drift none, `tools/versioning/check_locks.py` 0 problems. The back-end evidence manifest was re-recorded as BE-GO-14 because the PRD checksum it stores changed.

## Addendum — overview batch 2 (same day)

| # | Change | Why |
|---|---|---|
| 5 | DBC-20 text: "(status, payout type, payout cycle, etc.)" → "(status, payout type, payout cycle and every other enum of the signed contract, contracts/openapi.yaml)"; file 1.8.0 → 1.8.1; marked `drafted_by: Claude` | overview checklist 7.3: no vague words; the meaning is unchanged |
| 6 | DBC-09 acceptance criterion: "several companies are bought" → "2 or more companies are bought in that month"; marked `drafted_by: Claude` | overview checklist 8.1: no vague words in criteria; meaning unchanged (audit round 1) |

The RTM row of DBC-20 carries the same text; `design/db/coverage/requirement-extraction.csv` and `coverage_tracker.csv` are regenerated with the new wording. Still no table, column, trigger or index changed.
