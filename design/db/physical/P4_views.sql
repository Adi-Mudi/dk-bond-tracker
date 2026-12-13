-- P4 views — DK Bond Tracker physical v0.4.0 (db-claude lane). Design source; moves into the Liquibase changelog at P6.
-- Build order: tables (gen_ddl.py) → THESE VIEWS → triggers (P2_triggers.sql; the B1 trigger reads v_bond_position).
-- Rules for every view:
--   * read-only, nothing stored (DBC-31);
--   * deterministic: no 'now' / date('now') — anything that depends on today is calculated by the engine,
--     which passes the device-local date as a parameter (P4 §3);
--   * one definition per derived fact, so the engine, the API and the B1 trigger can never disagree.

-- v_bond_position — the lifecycle state of every position, defined ONCE.
--   watch_state    : contract WatchState — 'watching' (no holding yet) | 'holding' (moved to Portfolio)
--   has_final_exit : a RECORDED Maturity redemption or Early exit exists (B15, DBC-37)
--   is_active      : counts for the one-active-ISIN-per-company rule (B1, DBC-01/02):
--                    a position not yet held (unmoved watchlist entry, or one still being saved),
--                    or a holding without a recorded final exit
CREATE VIEW v_bond_position AS
SELECT
  p.id                 AS bond_position_id,
  p.bond_instrument_id,
  b.isin,
  b.issuer_company_id,
  c.normalised_name,
  p.broker_name,
  p.goal_id,
  p.saved_at,
  CASE WHEN h.bond_position_id IS NULL THEN 'watching' ELSE 'holding' END AS watch_state,
  CASE WHEN h.bond_position_id IS NULL THEN 0
       ELSE EXISTS (SELECT 1 FROM monthly_payment m
                    WHERE m.holding_id = p.id
                      AND m.payment_type IN ('maturityRedemption', 'earlyExit')
                      AND m.recorded_at IS NOT NULL)
  END AS has_final_exit,
  CASE WHEN h.bond_position_id IS NULL THEN (w.moved_at IS NULL)  -- no watchlist row yet (mid-save) also counts as active (P7)
       ELSE NOT EXISTS (SELECT 1 FROM monthly_payment m
                        WHERE m.holding_id = p.id
                          AND m.payment_type IN ('maturityRedemption', 'earlyExit')
                          AND m.recorded_at IS NOT NULL)
  END AS is_active
FROM bond_position p
JOIN bond_instrument b ON b.id = p.bond_instrument_id
JOIN issuer_company  c ON c.id = b.issuer_company_id
LEFT JOIN watchlist_entry w ON w.bond_position_id = p.id
LEFT JOIN holding         h ON h.bond_position_id = p.id;

-- v_payment — the payment row plus its pure arithmetic (L3 F1/F2, PF-E3/E5; contract payment.json).
--   is_paid        : contract paid       — the row has been recorded
--   gross_minor    : received + TDS      (regular payments; NULL for unrecorded / early exit)
--   interest_minor : gross − principal   (TDS applies to this part only)
--   is_tds_applied : contract tdsApplied — TDS > 0
-- Scheduled Gross / Expected Net (DBC-27) are NOT here: they need official facts × quantity and the
-- cycle context, so the engine calculates them.
CREATE VIEW v_payment AS
SELECT
  m.*,
  (m.recorded_at IS NOT NULL)                          AS is_paid,
  m.received_minor + m.tds_minor                       AS gross_minor,
  m.received_minor + m.tds_minor - m.principal_minor   AS interest_minor,
  (m.tds_minor > 0)                                    AS is_tds_applied
FROM monthly_payment m;
