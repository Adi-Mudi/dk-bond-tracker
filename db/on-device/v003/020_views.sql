--liquibase formatted sql
-- The views of version 2 with the broker for comparing, and the value that counts for each fact.

--changeset db-claude:v003-020-001-v_bond_position labels:schema,view splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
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

--changeset db-claude:v003-020-002-v_payment labels:schema,view splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE VIEW v_payment AS
SELECT
  m.*,
  (m.recorded_at IS NOT NULL)                          AS is_paid,
  m.received_minor + m.tds_minor                       AS gross_minor,
  m.received_minor + m.tds_minor - m.principal_minor   AS interest_minor,
  (m.tds_minor > 0)                                    AS is_tds_applied
FROM monthly_payment m;

--changeset db-claude:v003-020-003-v_bond_fact labels:schema,view splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240, FEAT-242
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
