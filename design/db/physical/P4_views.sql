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
--   is_active      : counts for the company rule (B1, DBC-01/02, CR-016):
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
  p.broker_key,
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

-- v_bond_fact — for every position the value that counts for each fact: the owner's own value, else the website's (FEAT-242).
--   website_...  : the website's value, unchanged
--   fact_sources : whose value counts, by column name; "user" = the owner's
-- The shown rating is NOT here: its two-year limit depends on today, so one engine function works it out.
CREATE VIEW v_bond_fact AS
SELECT
  p.id AS bond_position_id,
  p.bond_instrument_id,
  coalesce(json_extract(p.own_values, '$.company_name'), c.company_name) AS company_name,
  coalesce(json_extract(p.own_values, '$.issuer_type'), b.issuer_type) AS issuer_type,
  coalesce(json_extract(p.own_values, '$.listing_status'), b.listing_status) AS listing_status,
  coalesce(json_extract(p.own_values, '$.is_secured'), b.is_secured) AS is_secured,
  coalesce(json_extract(p.own_values, '$.face_value_minor'), b.face_value_minor) AS face_value_minor,
  coalesce(json_extract(p.own_values, '$.coupon_percent'), b.coupon_percent) AS coupon_percent,
  coalesce(json_extract(p.own_values, '$.payout_cycle'), b.payout_cycle) AS payout_cycle,
  CASE WHEN coalesce(json_extract(p.own_values, '$.payout_cycle'), b.payout_cycle) = 'atMaturity' THEN NULL ELSE coalesce(json_extract(p.own_values, '$.credit_day'), b.credit_day) END AS credit_day,
  CASE WHEN json_extract(p.own_values, '$.maturity_on') = 'noEndDate' THEN NULL ELSE coalesce(json_extract(p.own_values, '$.maturity_on'), b.maturity_on) END AS maturity_on,
  CASE WHEN json_extract(p.own_values, '$.maturity_on') IS NULL THEN b.has_no_end_date
       ELSE json_extract(p.own_values, '$.maturity_on') = 'noEndDate' END AS has_no_end_date,
  c.company_name AS website_company_name,
  b.issuer_type AS website_issuer_type,
  b.listing_status AS website_listing_status,
  b.is_secured AS website_is_secured,
  b.face_value_minor AS website_face_value_minor,
  b.coupon_percent AS website_coupon_percent,
  b.payout_cycle AS website_payout_cycle,
  b.credit_day AS website_credit_day,
  b.maturity_on AS website_maturity_on,
  b.has_no_end_date AS website_has_no_end_date,
  CASE WHEN json_extract(p.own_values, '$.is_secured') IS NULL THEN b.cover_percent END AS cover_percent,
  CASE WHEN json_extract(p.own_values, '$.is_secured') IS NULL THEN b.cover_kind END AS cover_kind,
  CASE WHEN json_extract(p.own_values, '$.is_secured') IS NULL THEN b.cover_description END AS cover_description,
  b.cover_percent AS website_cover_percent,
  b.cover_kind AS website_cover_kind,
  b.cover_description AS website_cover_description,
  json_patch(coalesce(b.field_sources, '{}'),
    (SELECT json_group_object(o.key, 'user') FROM json_each(coalesce(p.own_values, '{}')) o)) AS fact_sources
FROM bond_position p
JOIN bond_instrument b ON b.id = p.bond_instrument_id
JOIN issuer_company  c ON c.id = b.issuer_company_id;
