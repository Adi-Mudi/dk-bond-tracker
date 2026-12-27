--liquibase formatted sql
-- The rating of every agency, a bond without an end date, a bond never fetched, own values and the broker for comparing.

--changeset db-claude:v003-010-001-bond_instrument_new labels:schema splitStatements:false
--comment: rebuild: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TABLE bond_instrument_new (
  id TEXT NOT NULL
    CONSTRAINT ck_bond_instrument_id CHECK (length(id) = 26),
  isin TEXT NOT NULL
    CONSTRAINT ck_bond_instrument_isin CHECK (isin GLOB '[A-Z][A-Z][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][0-9]'),
  issuer_company_id TEXT NOT NULL
    CONSTRAINT ck_bond_instrument_issuer_company_id CHECK (length(issuer_company_id) = 26),
  bond_name TEXT
    CONSTRAINT ck_bond_instrument_bond_name CHECK (length(bond_name) <= 120),
  series TEXT
    CONSTRAINT ck_bond_instrument_series CHECK (length(series) <= 60),
  exchange TEXT
    CONSTRAINT ck_bond_instrument_exchange CHECK (length(exchange) <= 20),
  issuer_type TEXT
    CONSTRAINT ck_bond_instrument_issuer_type CHECK (issuer_type IN ('corporate_bond', 'ncd', 'sdi', 'government', 'fd', 'nbfc')),
  is_secured INTEGER
    CONSTRAINT ck_bond_instrument_is_secured CHECK (is_secured IN (0, 1)),
  face_value_minor INTEGER
    CONSTRAINT ck_bond_instrument_face_value_minor CHECK (face_value_minor >= 0),
  coupon_percent INTEGER
    CONSTRAINT ck_bond_instrument_coupon_percent CHECK (coupon_percent BETWEEN 0 AND 1000000),
  payout_cycle TEXT
    CONSTRAINT ck_bond_instrument_payout_cycle CHECK (payout_cycle IN ('monthly', 'quarterly', 'halfYearly', 'annual', 'atMaturity')),
  credit_rating TEXT
    CONSTRAINT ck_bond_instrument_credit_rating CHECK (length(credit_rating) <= 10),
  rating_agency TEXT
    CONSTRAINT ck_bond_instrument_rating_agency CHECK (rating_agency IN ('crisil', 'icra', 'care', 'acuite', 'indiaRatings', 'other')),
  dissenting_rating TEXT
    CONSTRAINT ck_bond_instrument_dissenting_rating CHECK (length(dissenting_rating) <= 10),
  start_on TEXT
    CONSTRAINT ck_bond_instrument_start_on CHECK (start_on IS date(start_on)),
  maturity_on TEXT
    CONSTRAINT ck_bond_instrument_maturity_on CHECK (maturity_on IS date(maturity_on) AND (maturity_on IS NULL OR start_on IS NULL OR maturity_on >= start_on)),
  listing_status TEXT
    CONSTRAINT ck_bond_instrument_listing_status CHECK (listing_status IN ('listed', 'unlisted', 'unknown')),
  liquidity_grade TEXT
    CONSTRAINT ck_bond_instrument_liquidity_grade CHECK (liquidity_grade IN ('liquid', 'active', 'thin', 'noTrades')),
  field_sources TEXT
    CONSTRAINT ck_bond_instrument_field_sources CHECK (json_valid(field_sources) AND json_type(field_sources) = 'object'),
  last_fetched_at INTEGER
    CONSTRAINT ck_bond_instrument_last_fetched_at CHECK (last_fetched_at > 0),
  credit_day INTEGER
    CONSTRAINT ck_bond_instrument_credit_day CHECK (credit_day BETWEEN 1 AND 31),
  created_at INTEGER NOT NULL DEFAULT (CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER))
    CONSTRAINT ck_bond_instrument_created_at CHECK (created_at > 0),
  updated_at INTEGER NOT NULL DEFAULT (CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER))
    CONSTRAINT ck_bond_instrument_updated_at CHECK (updated_at > 0),
  row_version INTEGER NOT NULL DEFAULT 1
    CONSTRAINT ck_bond_instrument_row_version CHECK (row_version >= 1),
  is_unrated INTEGER NOT NULL DEFAULT 0
    CONSTRAINT ck_bond_instrument_is_unrated CHECK (is_unrated IN (0, 1)),
  has_no_end_date INTEGER NOT NULL DEFAULT 0
    CONSTRAINT ck_bond_instrument_has_no_end_date CHECK (has_no_end_date IN (0, 1) AND (has_no_end_date = 0 OR maturity_on IS NULL)),
  CONSTRAINT pk_bond_instrument PRIMARY KEY (id),
  CONSTRAINT fk_bond_instrument_issuer_company FOREIGN KEY (issuer_company_id) REFERENCES issuer_company (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) STRICT;

--changeset db-claude:v003-010-002-bond_instrument_new labels:schema splitStatements:false
--comment: rebuild: CR-030, ADR-0016, FEAT-237, FEAT-240
INSERT INTO bond_instrument_new (id, isin, issuer_company_id, bond_name, series, exchange, issuer_type, is_secured, face_value_minor, coupon_percent, payout_cycle, credit_rating, rating_agency, dissenting_rating, start_on, maturity_on, listing_status, liquidity_grade, field_sources, last_fetched_at, credit_day, created_at, updated_at, row_version)
SELECT id, isin, issuer_company_id, bond_name, series, exchange, issuer_type, is_secured, face_value_minor, coupon_percent, payout_cycle, credit_rating, rating_agency, dissenting_rating, start_on, maturity_on, listing_status, liquidity_grade, field_sources, last_fetched_at, credit_day, created_at, updated_at, row_version FROM bond_instrument;

--changeset db-claude:v003-010-003-bond_instrument labels:schema splitStatements:false
--comment: rebuild: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TABLE bond_instrument;

--changeset db-claude:v003-010-004-bond_instrument_new labels:schema splitStatements:false
--comment: rebuild: CR-030, ADR-0016, FEAT-237, FEAT-240
ALTER TABLE bond_instrument_new RENAME TO bond_instrument;

--changeset db-claude:v003-010-005-uq_bond_instrument_isin labels:schema splitStatements:false
--comment: rebuild: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE UNIQUE INDEX uq_bond_instrument_isin ON bond_instrument (isin);

--changeset db-claude:v003-010-006-ix_bond_instrument_issuer_company_id labels:schema splitStatements:false
--comment: rebuild: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE INDEX ix_bond_instrument_issuer_company_id ON bond_instrument (issuer_company_id);

--changeset db-claude:v003-010-007-instrument_rating labels:schema splitStatements:false
--comment: CR-031, ADR-0016, FEAT-237
CREATE TABLE instrument_rating (
  id TEXT NOT NULL
    CONSTRAINT ck_instrument_rating_id CHECK (length(id) = 26),
  bond_instrument_id TEXT NOT NULL
    CONSTRAINT ck_instrument_rating_bond_instrument_id CHECK (length(bond_instrument_id) = 26),
  data_source_id TEXT
    CONSTRAINT ck_instrument_rating_data_source_id CHECK (length(data_source_id) = 26),
  rating_agency TEXT NOT NULL
    CONSTRAINT ck_instrument_rating_rating_agency CHECK (rating_agency IN ('crisil', 'icra', 'care', 'acuite', 'indiaRatings', 'other')),
  agency_name TEXT
    CONSTRAINT ck_instrument_rating_agency_name CHECK (length(trim(agency_name)) > 0 AND length(agency_name) <= 100 AND (agency_name IS NULL OR rating_agency = 'other')),
  statement_kind TEXT NOT NULL
    CONSTRAINT ck_instrument_rating_statement_kind CHECK (statement_kind IN ('valid', 'earlier', 'ended')),
  grade TEXT
    CONSTRAINT ck_instrument_rating_grade CHECK (length(trim(grade)) > 0 AND length(grade) <= 10),
  sent_grade TEXT
    CONSTRAINT ck_instrument_rating_sent_grade CHECK ((sent_grade IS NOT NULL OR statement_kind = 'ended') AND length(trim(sent_grade)) > 0 AND length(sent_grade) <= 100),
  outlook TEXT
    CONSTRAINT ck_instrument_rating_outlook CHECK (length(trim(outlook)) > 0 AND length(outlook) <= 100),
  rating_action TEXT
    CONSTRAINT ck_instrument_rating_rating_action CHECK (length(trim(rating_action)) > 0 AND length(rating_action) <= 100),
  rating_watch TEXT
    CONSTRAINT ck_instrument_rating_rating_watch CHECK (length(trim(rating_watch)) > 0 AND length(rating_watch) <= 100),
  rated_on TEXT
    CONSTRAINT ck_instrument_rating_rated_on CHECK (rated_on IS date(rated_on)),
  first_seen_at INTEGER NOT NULL
    CONSTRAINT ck_instrument_rating_first_seen_at CHECK (first_seen_at > 0),
  last_seen_at INTEGER NOT NULL
    CONSTRAINT ck_instrument_rating_last_seen_at CHECK (last_seen_at >= first_seen_at),
  CONSTRAINT pk_instrument_rating PRIMARY KEY (id),
  CONSTRAINT fk_instrument_rating_bond_instrument FOREIGN KEY (bond_instrument_id) REFERENCES bond_instrument (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_instrument_rating_data_source FOREIGN KEY (data_source_id) REFERENCES data_source (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) STRICT;

--changeset db-claude:v003-010-008-uq_instrument_rating_1 labels:schema splitStatements:false
--comment: CR-031, ADR-0016, FEAT-237
CREATE UNIQUE INDEX uq_instrument_rating_1 ON instrument_rating (bond_instrument_id, coalesce(data_source_id, ''), rating_agency, coalesce(agency_name, ''), statement_kind, coalesce(grade, ''), coalesce(sent_grade, ''), coalesce(outlook, ''), coalesce(rating_action, ''), coalesce(rating_watch, ''), coalesce(rated_on, ''), first_seen_at);

--changeset db-claude:v003-010-009-ix_instrument_rating_data_source_id labels:schema splitStatements:false
--comment: CR-031, ADR-0016, FEAT-237
CREATE INDEX ix_instrument_rating_data_source_id ON instrument_rating (data_source_id);

--changeset db-claude:v003-010-010-instrument_rating labels:schema splitStatements:false
--comment: CR-031, ADR-0016, FEAT-237
INSERT INTO instrument_rating (id, bond_instrument_id, rating_agency, statement_kind, grade, sent_grade, first_seen_at, last_seen_at)
SELECT substr(o.id, 1, 10) || hex(randomblob(8)), o.id, o.agency, 'valid',
  CASE WHEN o.letters IN ('AAA', 'AA+', 'AA', 'AA-', 'A+', 'A', 'A-', 'BBB+', 'BBB', 'BBB-', 'BB+', 'BB', 'BB-', 'B+', 'B', 'B-', 'CCC+', 'CCC', 'CCC-', 'CC+', 'CC', 'CC-', 'C+', 'C', 'C-', 'D') THEN o.letters || o.ending END,
  o.sent, o.last_fetched_at, o.last_fetched_at
FROM (
  SELECT s.*, rtrim(substr(s.sent, 1, length(s.sent) - length(s.ending)), char(9, 10, 13, 32, 160)) AS letters
  FROM (
    SELECT t.*, CASE WHEN substr(t.sent, -4) IN ('(CE)', '(SO)') THEN substr(t.sent, -4) ELSE '' END AS ending
    FROM (
      SELECT id, coalesce(rating_agency, 'other') AS agency, trim(credit_rating, char(9, 10, 13, 32, 160)) AS sent, last_fetched_at
      FROM bond_instrument
    ) t
  ) s
) o WHERE o.sent <> '';

--changeset db-claude:v003-010-016-source_snapshot labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
ALTER TABLE source_snapshot ADD COLUMN all_ratings TEXT
    CONSTRAINT ck_source_snapshot_all_ratings CHECK (json_valid(all_ratings) AND json_type(all_ratings) = 'array');

--changeset db-claude:v003-010-017-source_snapshot labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
ALTER TABLE source_snapshot ADD COLUMN has_no_end_date INTEGER
    CONSTRAINT ck_source_snapshot_has_no_end_date CHECK (has_no_end_date IN (0, 1) AND (has_no_end_date IS NOT 1 OR maturity_on IS NULL));

--changeset db-claude:v003-010-018-bond_position labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-242
ALTER TABLE bond_position ADD COLUMN own_values TEXT
    CONSTRAINT ck_bond_position_own_values CHECK (json_valid(own_values) AND json_type(own_values) = 'object' AND length(own_values) <= 1000);

--changeset db-claude:v003-010-019-bond_position labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
ALTER TABLE bond_position ADD COLUMN broker_key TEXT GENERATED ALWAYS AS (CASE WHEN replace(replace(lower(trim(coalesce(broker_name, ''))), ' ', ''), '-', '') IN ('zerodha', 'kite', 'zerodhakite') THEN 'zerodha-kite' ELSE lower(trim(coalesce(broker_name, ''))) END) VIRTUAL;

--changeset db-claude:v003-010-020-bond_instrument labels:schema splitStatements:false
--comment: CR-042, FEAT-240
ALTER TABLE bond_instrument ADD COLUMN cover_percent INTEGER
    CONSTRAINT ck_bond_instrument_cover_percent CHECK (cover_percent IS NULL OR (cover_percent BETWEEN 100000 AND 10000000 AND is_secured IS 1));

--changeset db-claude:v003-010-021-bond_instrument labels:schema splitStatements:false
--comment: CR-042, FEAT-240
ALTER TABLE bond_instrument ADD COLUMN cover_kind TEXT
    CONSTRAINT ck_bond_instrument_cover_kind CHECK ((cover_kind IS NULL) = (cover_percent IS NULL) AND (cover_kind IS NULL OR cover_kind IN ('principal', 'principalAndInterest')));

--changeset db-claude:v003-010-022-bond_instrument labels:schema splitStatements:false
--comment: CR-042, FEAT-240
ALTER TABLE bond_instrument ADD COLUMN cover_description TEXT
    CONSTRAINT ck_bond_instrument_cover_description CHECK (cover_description IS NULL OR (length(trim(cover_description)) > 0 AND length(cover_description) <= 1000 AND is_secured IS 1));

--changeset db-claude:v003-010-023-source_snapshot labels:schema splitStatements:false
--comment: CR-042, FEAT-240
ALTER TABLE source_snapshot ADD COLUMN cover_percent INTEGER
    CONSTRAINT ck_source_snapshot_cover_percent CHECK (cover_percent IS NULL OR (cover_percent BETWEEN 100000 AND 10000000 AND is_secured IS 1));

--changeset db-claude:v003-010-024-source_snapshot labels:schema splitStatements:false
--comment: CR-042, FEAT-240
ALTER TABLE source_snapshot ADD COLUMN cover_kind TEXT
    CONSTRAINT ck_source_snapshot_cover_kind CHECK ((cover_kind IS NULL) = (cover_percent IS NULL) AND (cover_kind IS NULL OR cover_kind IN ('principal', 'principalAndInterest')));

--changeset db-claude:v003-010-025-source_snapshot labels:schema splitStatements:false
--comment: CR-042, FEAT-240
ALTER TABLE source_snapshot ADD COLUMN cover_description TEXT
    CONSTRAINT ck_source_snapshot_cover_description CHECK (cover_description IS NULL OR (length(trim(cover_description)) > 0 AND length(cover_description) <= 1000 AND is_secured IS 1));

--changeset db-claude:v003-010-026-alert labels:schema splitStatements:false
--comment: CR-043, FEAT-006
ALTER TABLE alert ADD COLUMN rating_agency TEXT
    CONSTRAINT ck_alert_rating_agency CHECK (rating_agency IN ('crisil', 'icra', 'care', 'acuite', 'indiaRatings', 'other') AND (rating_agency IS NULL OR alert_type = 'ratingChange'));

--changeset db-claude:v003-010-027-alert labels:schema splitStatements:false
--comment: CR-043, FEAT-006
ALTER TABLE alert ADD COLUMN agency_name TEXT
    CONSTRAINT ck_alert_agency_name CHECK (length(trim(agency_name)) > 0 AND length(agency_name) <= 100 AND (agency_name IS NULL OR rating_agency IS 'other'));

--changeset db-claude:v003-010-028-alert labels:schema splitStatements:false
--comment: CR-043, FEAT-006
ALTER TABLE alert ADD COLUMN old_grade TEXT
    CONSTRAINT ck_alert_old_grade CHECK (length(trim(old_grade)) > 0 AND length(old_grade) <= 10 AND (old_grade IS NULL OR rating_agency IS NOT NULL));

--changeset db-claude:v003-010-029-alert labels:schema splitStatements:false
--comment: CR-043, FEAT-006
ALTER TABLE alert ADD COLUMN new_grade TEXT
    CONSTRAINT ck_alert_new_grade CHECK (length(trim(new_grade)) > 0 AND length(new_grade) <= 10 AND ((new_grade IS NULL) = (rating_agency IS NULL)));

--changeset db-claude:v003-010-030-alert labels:schema splitStatements:false
--comment: CR-043, FEAT-006
ALTER TABLE alert ADD COLUMN changed_on TEXT
    CONSTRAINT ck_alert_changed_on CHECK (changed_on IS date(changed_on) AND (changed_on IS NULL OR rating_agency IS NOT NULL));

--changeset db-claude:v003-010-031-alert labels:schema splitStatements:false
--comment: CR-043, FEAT-006
ALTER TABLE alert ADD COLUMN ended_at INTEGER
    CONSTRAINT ck_alert_ended_at CHECK (ended_at > 0 AND (ended_at IS NULL OR rating_agency IS NOT NULL));

--changeset db-claude:v003-010-032-bond_instrument labels:schema splitStatements:false
--comment: CR-044, FEAT-249
ALTER TABLE bond_instrument ADD COLUMN has_early_end INTEGER
    CONSTRAINT ck_bond_instrument_has_early_end CHECK (has_early_end IN (0, 1));

--changeset db-claude:v003-010-033-bond_instrument labels:schema splitStatements:false
--comment: CR-044, FEAT-249
ALTER TABLE bond_instrument ADD COLUMN call_days TEXT
    CONSTRAINT ck_bond_instrument_call_days CHECK (json_valid(call_days) AND json_type(call_days) = 'array' AND length(call_days) <= 200 AND (call_days IS NULL OR has_early_end IS 1));

--changeset db-claude:v003-010-034-bond_instrument labels:schema splitStatements:false
--comment: CR-044, FEAT-249
ALTER TABLE bond_instrument ADD COLUMN payment_rank TEXT
    CONSTRAINT ck_bond_instrument_payment_rank CHECK (payment_rank IN ('senior', 'subordinated', 'perpetual'));

--changeset db-claude:v003-010-035-source_snapshot labels:schema splitStatements:false
--comment: CR-044, FEAT-249
ALTER TABLE source_snapshot ADD COLUMN has_early_end INTEGER
    CONSTRAINT ck_source_snapshot_has_early_end CHECK (has_early_end IN (0, 1));

--changeset db-claude:v003-010-036-source_snapshot labels:schema splitStatements:false
--comment: CR-044, FEAT-249
ALTER TABLE source_snapshot ADD COLUMN call_days TEXT
    CONSTRAINT ck_source_snapshot_call_days CHECK (json_valid(call_days) AND json_type(call_days) = 'array' AND length(call_days) <= 200 AND (call_days IS NULL OR has_early_end IS 1));

--changeset db-claude:v003-010-037-source_snapshot labels:schema splitStatements:false
--comment: CR-044, FEAT-249
ALTER TABLE source_snapshot ADD COLUMN payment_rank TEXT
    CONSTRAINT ck_source_snapshot_payment_rank CHECK (payment_rank IN ('senior', 'subordinated', 'perpetual'));

--changeset db-claude:v003-010-038-bond_instrument labels:schema splitStatements:false
--comment: CR-044, FEAT-250
ALTER TABLE bond_instrument ADD COLUMN field_days TEXT
    CONSTRAINT ck_bond_instrument_field_days CHECK (json_valid(field_days) AND json_type(field_days) = 'object');

--changeset db-claude:v003-010-039-market_day labels:schema splitStatements:false
--comment: CR-044, FEAT-248
CREATE TABLE market_day (
  trade_on TEXT NOT NULL
    CONSTRAINT ck_market_day_trade_on CHECK (trade_on IS date(trade_on)),
  day_outcome TEXT NOT NULL
    CONSTRAINT ck_market_day_day_outcome CHECK (day_outcome IN ('read', 'noFile')),
  read_at INTEGER NOT NULL
    CONSTRAINT ck_market_day_read_at CHECK (read_at > 0),
  CONSTRAINT pk_market_day PRIMARY KEY (trade_on)
) STRICT;

--changeset db-claude:v003-010-040-market_trade labels:schema splitStatements:false
--comment: CR-044, FEAT-248
CREATE TABLE market_trade (
  trade_on TEXT NOT NULL
    CONSTRAINT ck_market_trade_trade_on CHECK (trade_on IS date(trade_on)),
  isin TEXT NOT NULL
    CONSTRAINT ck_market_trade_isin CHECK (isin GLOB '[A-Z][A-Z][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][0-9]'),
  bonds_traded INTEGER NOT NULL
    CONSTRAINT ck_market_trade_bonds_traded CHECK (bonds_traded >= 0),
  value_minor INTEGER NOT NULL
    CONSTRAINT ck_market_trade_value_minor CHECK (value_minor >= 0),
  trade_count INTEGER NOT NULL
    CONSTRAINT ck_market_trade_trade_count CHECK (trade_count >= 0 AND (trade_count > 0 OR bonds_traded > 0)),
  last_price_minor INTEGER
    CONSTRAINT ck_market_trade_last_price_minor CHECK (last_price_minor > 0),
  CONSTRAINT pk_market_trade PRIMARY KEY (trade_on, isin),
  CONSTRAINT fk_market_trade_market_day FOREIGN KEY (trade_on) REFERENCES market_day (trade_on) ON DELETE CASCADE ON UPDATE RESTRICT
) STRICT;
