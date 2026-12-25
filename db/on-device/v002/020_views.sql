--liquibase formatted sql
-- The same rules as version 1, created again after the rebuild of 010.

--changeset db-claude:v002-020-001-v_bond_position labels:schema,view splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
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
  CASE WHEN h.bond_position_id IS NULL THEN (w.moved_at IS NULL)  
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

--changeset db-claude:v002-020-002-v_payment labels:schema,view splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
CREATE VIEW v_payment AS
SELECT
  m.*,
  (m.recorded_at IS NOT NULL)                          AS is_paid,
  m.received_minor + m.tds_minor                       AS gross_minor,
  m.received_minor + m.tds_minor - m.principal_minor   AS interest_minor,
  (m.tds_minor > 0)                                    AS is_tds_applied
FROM monthly_payment m;
