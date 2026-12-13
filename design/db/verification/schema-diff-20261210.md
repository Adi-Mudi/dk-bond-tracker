# Schema diff — 2026-12-10 (v0.5.0 physical → v0.5.1, P7 audit fixes)

| Object | Change |
|---|---|
| `alert.holding_id` CHECK | `maturityNear` now requires `payout_month` |
| `monthly_payment.recorded_at` CHECK (B8) | early exit: `remarks_chip IS NULL`, `exit_remark` non-blank |
| 7 text CHECKs | non-blank (`length(trim(x)) > 0`) |
| `v_bond_position.is_active` | a not-yet-held position is active unless moved |
| Triggers | + `tr_issuer_company_au_b1_rename`, + `tr_alert_bu_dbc30_history` (56 → 58) |
| Pragmas | `busy_timeout` first |

Produced from `git diff 6a0cbc20 v0.5.1-db-claude-physical -- design/db/schema.sql` (6a0cbc20 = physical before the P7 fixes). The full reasoning is in `design/db/physical/P7_review_freeze.md`.
