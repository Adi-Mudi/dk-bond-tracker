--liquibase formatted sql
-- Payment cycles halfYearly and atMaturity: SQLite changes a CHECK only by a table rebuild.

--changeset db-claude:v002-010-001-bond_instrument_new labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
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
  last_fetched_at INTEGER NOT NULL
    CONSTRAINT ck_bond_instrument_last_fetched_at CHECK (last_fetched_at > 0),
  credit_day INTEGER
    CONSTRAINT ck_bond_instrument_credit_day CHECK (credit_day BETWEEN 1 AND 31),
  created_at INTEGER NOT NULL DEFAULT (CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER))
    CONSTRAINT ck_bond_instrument_created_at CHECK (created_at > 0),
  updated_at INTEGER NOT NULL DEFAULT (CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER))
    CONSTRAINT ck_bond_instrument_updated_at CHECK (updated_at > 0),
  row_version INTEGER NOT NULL DEFAULT 1
    CONSTRAINT ck_bond_instrument_row_version CHECK (row_version >= 1),
  CONSTRAINT pk_bond_instrument PRIMARY KEY (id),
  CONSTRAINT fk_bond_instrument_issuer_company FOREIGN KEY (issuer_company_id) REFERENCES issuer_company (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) STRICT;

--changeset db-claude:v002-010-002-bond_instrument_copy labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
INSERT INTO bond_instrument_new (id, isin, issuer_company_id, bond_name, series, exchange, issuer_type, is_secured, face_value_minor, coupon_percent, payout_cycle, credit_rating, rating_agency, dissenting_rating, start_on, maturity_on, listing_status, liquidity_grade, field_sources, last_fetched_at, credit_day, created_at, updated_at, row_version)
SELECT id, isin, issuer_company_id, bond_name, series, exchange, issuer_type, is_secured, face_value_minor, coupon_percent, payout_cycle, credit_rating, rating_agency, dissenting_rating, start_on, maturity_on, listing_status, liquidity_grade, field_sources, last_fetched_at, credit_day, created_at, updated_at, row_version FROM bond_instrument;

--changeset db-claude:v002-010-003-bond_instrument_drop labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
DROP TABLE bond_instrument;

--changeset db-claude:v002-010-004-bond_instrument_rename labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
ALTER TABLE bond_instrument_new RENAME TO bond_instrument;

--changeset db-claude:v002-010-005-uq_bond_instrument_isin labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
CREATE UNIQUE INDEX uq_bond_instrument_isin ON bond_instrument (isin);

--changeset db-claude:v002-010-006-ix_bond_instrument_issuer_company_id labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
CREATE INDEX ix_bond_instrument_issuer_company_id ON bond_instrument (issuer_company_id);

--changeset db-claude:v002-010-007-source_snapshot_new labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
CREATE TABLE source_snapshot_new (
  fetch_run_id TEXT NOT NULL
    CONSTRAINT ck_source_snapshot_fetch_run_id CHECK (length(fetch_run_id) = 26),
  bond_instrument_id TEXT NOT NULL
    CONSTRAINT ck_source_snapshot_bond_instrument_id CHECK (length(bond_instrument_id) = 26),
  data_source_id TEXT NOT NULL
    CONSTRAINT ck_source_snapshot_data_source_id CHECK (length(data_source_id) = 26),
  fetch_outcome TEXT NOT NULL
    CONSTRAINT ck_source_snapshot_fetch_outcome CHECK (fetch_outcome IN ('ok', 'notFound', 'error', 'timeout')),
  fetched_at INTEGER NOT NULL
    CONSTRAINT ck_source_snapshot_fetched_at CHECK (fetched_at > 0),
  company_name TEXT
    CONSTRAINT ck_source_snapshot_company_name CHECK (length(company_name) <= 120),
  bond_name TEXT
    CONSTRAINT ck_source_snapshot_bond_name CHECK (length(bond_name) <= 120),
  series TEXT
    CONSTRAINT ck_source_snapshot_series CHECK (length(series) <= 60),
  exchange TEXT
    CONSTRAINT ck_source_snapshot_exchange CHECK (length(exchange) <= 20),
  issuer_type TEXT
    CONSTRAINT ck_source_snapshot_issuer_type CHECK (issuer_type IN ('corporate_bond', 'ncd', 'sdi', 'government', 'fd', 'nbfc')),
  is_secured INTEGER
    CONSTRAINT ck_source_snapshot_is_secured CHECK (is_secured IN (0, 1)),
  face_value_minor INTEGER
    CONSTRAINT ck_source_snapshot_face_value_minor CHECK (face_value_minor >= 0),
  coupon_percent INTEGER
    CONSTRAINT ck_source_snapshot_coupon_percent CHECK (coupon_percent BETWEEN 0 AND 1000000),
  payout_cycle TEXT
    CONSTRAINT ck_source_snapshot_payout_cycle CHECK (payout_cycle IN ('monthly', 'quarterly', 'halfYearly', 'annual', 'atMaturity')),
  credit_rating TEXT
    CONSTRAINT ck_source_snapshot_credit_rating CHECK (length(credit_rating) <= 10),
  rating_agency TEXT
    CONSTRAINT ck_source_snapshot_rating_agency CHECK (rating_agency IN ('crisil', 'icra', 'care', 'acuite', 'indiaRatings', 'other')),
  start_on TEXT
    CONSTRAINT ck_source_snapshot_start_on CHECK (start_on IS date(start_on)),
  maturity_on TEXT
    CONSTRAINT ck_source_snapshot_maturity_on CHECK (maturity_on IS date(maturity_on)),
  listing_status TEXT
    CONSTRAINT ck_source_snapshot_listing_status CHECK (listing_status IN ('listed', 'unlisted', 'unknown')),
  liquidity_grade TEXT
    CONSTRAINT ck_source_snapshot_liquidity_grade CHECK (liquidity_grade IN ('liquid', 'active', 'thin', 'noTrades')),
  error_message TEXT
    CONSTRAINT ck_source_snapshot_error_message CHECK (length(error_message) <= 200),
  credit_day INTEGER
    CONSTRAINT ck_source_snapshot_credit_day CHECK (credit_day BETWEEN 1 AND 31),
  content_fingerprint TEXT
    CONSTRAINT ck_source_snapshot_content_fingerprint CHECK (length(content_fingerprint) = 64 AND content_fingerprint NOT GLOB '*[^0-9a-f]*'),
  CONSTRAINT pk_source_snapshot PRIMARY KEY (fetch_run_id, bond_instrument_id, data_source_id),
  CONSTRAINT fk_source_snapshot_data_source FOREIGN KEY (data_source_id) REFERENCES data_source (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_source_snapshot_bond_instrument FOREIGN KEY (bond_instrument_id) REFERENCES bond_instrument (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_source_snapshot_fetch_run FOREIGN KEY (fetch_run_id) REFERENCES fetch_run (id) ON DELETE CASCADE ON UPDATE RESTRICT
) STRICT;

--changeset db-claude:v002-010-008-source_snapshot_copy labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
INSERT INTO source_snapshot_new (fetch_run_id, bond_instrument_id, data_source_id, fetch_outcome, fetched_at, company_name, bond_name, series, exchange, issuer_type, is_secured, face_value_minor, coupon_percent, payout_cycle, credit_rating, rating_agency, start_on, maturity_on, listing_status, liquidity_grade, error_message, credit_day, content_fingerprint)
SELECT fetch_run_id, bond_instrument_id, data_source_id, fetch_outcome, fetched_at, company_name, bond_name, series, exchange, issuer_type, is_secured, face_value_minor, coupon_percent, payout_cycle, credit_rating, rating_agency, start_on, maturity_on, listing_status, liquidity_grade, error_message, credit_day, content_fingerprint FROM source_snapshot;

--changeset db-claude:v002-010-009-source_snapshot_drop labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
DROP TABLE source_snapshot;

--changeset db-claude:v002-010-010-source_snapshot_rename labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
ALTER TABLE source_snapshot_new RENAME TO source_snapshot;

--changeset db-claude:v002-010-011-ix_source_snapshot_data_source_id labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
CREATE INDEX ix_source_snapshot_data_source_id ON source_snapshot (data_source_id);

--changeset db-claude:v002-010-012-ix_source_snapshot_bond_instrument_id labels:schema splitStatements:false
--comment: rebuild: CR-024, ADR-0013, FEAT-009
CREATE INDEX ix_source_snapshot_bond_instrument_id ON source_snapshot (bond_instrument_id);
