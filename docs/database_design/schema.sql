-- DK Bond Tracker schema SSOT (locked db-schema-v1.0.0 + CHG-0002 bond_id)
-- ALIAS (FEATDB-OC-01): DrawDB canvas title "web_scraping_cache" = physical table bond_master.
-- ALIAS (FEATDB-OC-01): DrawDB canvas title "watchlist_portfolio" = physical table bonds.
-- PAYMENT GUARD (FEATDB-OC-02 / F-FEATDB-04): payment_ledger rows MUST reference bonds
--   with watch_state='holding' — enforced in Service/Repository (SQLite FK cannot check state).
-- GOALS TIERS (FEATDB-OC-03 / GL-09): status column stores active|achieved|archived only;
--   On-track/Behind display tiers are derived in UI when Goals track resumes (Q14 parked).
-- F-PDM2-05: inline comments on non-obvious constraints
-- DK Bond Tracker physical schema v1 (DBD-PHYSICAL-DESIGN)
-- DEC-Q1 money INTEGER >= 0 · DEC-Q2 ISIN stored uppercase · user_version migrations
-- CONFIRMED 2026-12-05: payment_ledger ON DELETE CASCADE (Q-DELETE-LEDGER closed)
-- F-01/F-02 audit fix 2026-12-05: payment_ledger PF-E* columns; bonds qty/broker_ref/interest_payout_minor; partial UNIQUE isin (holding global, watching per broker)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS financial_goals (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  monthly_amount_minor INTEGER NOT NULL CHECK (monthly_amount_minor >= 0),
  start_date TEXT NOT NULL,
  end_date TEXT NOT NULL CHECK (end_date >= start_date),
  total_months INTEGER NOT NULL CHECK (total_months > 0),
  target_amount_minor INTEGER NOT NULL CHECK (target_amount_minor >= 0),
  saved_amount_minor INTEGER DEFAULT 0 CHECK (saved_amount_minor >= 0),
  note TEXT,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','achieved','archived')),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX IF NOT EXISTS idx_goals_status ON financial_goals (status);

CREATE TABLE IF NOT EXISTS bonds (
  id INTEGER PRIMARY KEY,
  isin TEXT NOT NULL CHECK (length(isin)=12 AND isin = upper(isin)),
  company TEXT NOT NULL,
  name TEXT NOT NULL,
  watch_state TEXT NOT NULL DEFAULT 'holding' CHECK (watch_state IN ('holding','watching')),
  status TEXT NOT NULL DEFAULT 'On-going' CHECK (status IN ('Danger','Maturing','On-going','Matured','Delayed','Settled')),
  credit_day INTEGER NOT NULL CHECK (credit_day BETWEEN 1 AND 31),
  listing_status TEXT NOT NULL DEFAULT 'unknown' CHECK (listing_status IN ('listed','unlisted','unknown')),
  amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
  goal_id INTEGER,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  start_date TEXT CHECK (start_date IS NULL OR (length(start_date)=10 AND substr(start_date,5,1)='-' AND substr(start_date,8,1)='-')),
  end_date TEXT CHECK (end_date IS NULL OR (length(end_date)=10 AND substr(end_date,5,1)='-' AND substr(end_date,8,1)='-' AND (start_date IS NULL OR end_date >= start_date))),
  tenure_months INTEGER CHECK (tenure_months IS NULL OR tenure_months > 0),
  maturity_minor INTEGER CHECK (maturity_minor >= 0),
  maturity_date TEXT CHECK (maturity_date IS NULL OR (length(maturity_date)=10 AND substr(maturity_date,5,1)='-' AND substr(maturity_date,8,1)='-')),
  face_value_minor INTEGER CHECK (face_value_minor >= 0),
  rating TEXT,
  agency TEXT,
  coupon_percent REAL CHECK (coupon_percent IS NULL OR (coupon_percent >= 0 AND coupon_percent <= 100)),
  expected_yield_percent REAL CHECK (expected_yield_percent IS NULL OR (expected_yield_percent >= 0 AND expected_yield_percent <= 100)),
  payout_cycle TEXT CHECK (payout_cycle IS NULL OR payout_cycle IN ('monthly','quarterly','annual')),
  issuer_type TEXT CHECK (issuer_type IS NULL OR issuer_type IN ('corporate_bond','ncd','sdi','government','fd')),
  secured INTEGER CHECK (secured IS NULL OR secured IN (0,1)),
  broker TEXT,
  broker_ref TEXT,
  qty REAL CHECK (qty IS NULL OR qty > 0),
  interest_payout_minor INTEGER CHECK (interest_payout_minor IS NULL OR interest_payout_minor >= 0),
  purchase_date TEXT CHECK (purchase_date IS NULL OR (length(purchase_date)=10 AND substr(purchase_date,5,1)='-' AND substr(purchase_date,8,1)='-')),
  source_note TEXT,
  -- RESTRICT: goal archive never deletes bonds (GL-23)
  FOREIGN KEY (goal_id) REFERENCES financial_goals(id) ON DELETE RESTRICT ON UPDATE NO ACTION
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_bonds_isin_holding ON bonds (isin) WHERE watch_state = 'holding';
-- WL-D6: watching unique per (isin, broker); COALESCE treats NULL broker as ''
CREATE UNIQUE INDEX IF NOT EXISTS idx_bonds_isin_broker_watch ON bonds (isin, COALESCE(broker, '')) WHERE watch_state = 'watching';
CREATE INDEX IF NOT EXISTS idx_bonds_watch_status ON bonds (watch_state, status);
CREATE INDEX IF NOT EXISTS idx_bonds_goal ON bonds (goal_id);
CREATE INDEX IF NOT EXISTS idx_bonds_created ON bonds (created_at);

CREATE TABLE IF NOT EXISTS payment_ledger (
  id INTEGER PRIMARY KEY,
  bond_id INTEGER NOT NULL,
  month TEXT NOT NULL CHECK (month LIKE '____-__' AND substr(month,5,1)='-' AND length(month)=7 AND CAST(substr(month,6,2) AS INTEGER) BETWEEN 1 AND 12 AND CAST(substr(month,1,4) AS INTEGER) BETWEEN 2000 AND 2100),
  amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
  paid INTEGER NOT NULL DEFAULT 0 CHECK (paid IN (0,1)),
  tds_applied INTEGER NOT NULL DEFAULT 1 CHECK (tds_applied IN (0,1)),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  payment_type TEXT CHECK (payment_type IS NULL OR payment_type IN ('interest_after_tds','gross_interest','interest_plus_principal','principal_only','maturity_redemption','early_exit')),
  interest_minor INTEGER CHECK (interest_minor IS NULL OR interest_minor >= 0),
  principal_minor INTEGER CHECK (principal_minor IS NULL OR principal_minor >= 0),
  tds_minor INTEGER CHECK (tds_minor IS NULL OR tds_minor >= 0),
  credit_date TEXT CHECK (credit_date IS NULL OR (length(credit_date)=10 AND substr(credit_date,5,1)='-' AND substr(credit_date,8,1)='-' AND CAST(substr(credit_date,1,4) AS INTEGER) BETWEEN 2000 AND 2100 AND CAST(substr(credit_date,6,2) AS INTEGER) BETWEEN 1 AND 12 AND CAST(substr(credit_date,9,2) AS INTEGER) BETWEEN 1 AND 31)),
  remarks_chip TEXT CHECK (remarks_chip IS NULL OR remarks_chip IN ('on_time','late_bank_holiday','late_other','tds_adjusted','other')),
  note TEXT,
  exit_remark TEXT,
  FOREIGN KEY (bond_id) REFERENCES bonds(id) ON DELETE CASCADE ON UPDATE NO ACTION,
  UNIQUE (bond_id, month),
  -- interest+principal must not exceed total payout
  CHECK (interest_minor IS NULL OR principal_minor IS NULL OR (interest_minor + principal_minor) <= amount_minor),
  CHECK (payment_type IS NOT 'early_exit' OR exit_remark IS NOT NULL)
);

-- idx_ledger_bond REMOVED: redundant leftmost prefix of UNIQUE(bond_id, month) [F-PDM-06]
CREATE INDEX IF NOT EXISTS idx_ledger_month ON payment_ledger (month);
CREATE INDEX IF NOT EXISTS idx_ledger_paid_month ON payment_ledger (paid, month);

CREATE TABLE IF NOT EXISTS bond_master (
  isin TEXT NOT NULL PRIMARY KEY CHECK (length(isin)=12 AND isin = upper(isin)),
  company TEXT,
  coupon_percent REAL CHECK (coupon_percent IS NULL OR (coupon_percent >= 0 AND coupon_percent <= 100)),
  payout_cycle TEXT CHECK (payout_cycle IS NULL OR payout_cycle IN ('monthly','quarterly','annual')),
  face_value_minor INTEGER CHECK (face_value_minor >= 0),
  rating TEXT,
  rating_agency TEXT,
  issuer_type TEXT CHECK (issuer_type IS NULL OR issuer_type IN ('corporate_bond','ncd','sdi','government','fd')),
  secured INTEGER CHECK (secured IS NULL OR secured IN (0,1)),
  listing_status TEXT CHECK (listing_status IS NULL OR listing_status IN ('listed','unlisted','unknown')),
  maturity_date TEXT,
  source TEXT NOT NULL,
  fetched_at TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS notifications (
  id INTEGER PRIMARY KEY,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  severity TEXT NOT NULL CHECK (severity IN ('Danger','Mismatch','Reminder')),
  message TEXT NOT NULL,
  read INTEGER NOT NULL DEFAULT 0 CHECK (read IN (0,1)),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  -- F-FEATDB-01 / AL-D3: optional bond target for Advisory Detail "Open bond" (0002+)
  bond_id INTEGER REFERENCES bonds(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_alerts_sev_created ON notifications (severity, created_at);
CREATE INDEX IF NOT EXISTS idx_alerts_read_created ON notifications (read, created_at);

CREATE TABLE IF NOT EXISTS alert_prefs (
  id INTEGER PRIMARY KEY,
  key TEXT NOT NULL UNIQUE,
  value TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);


CREATE TABLE IF NOT EXISTS feedback_outbox (
  id INTEGER PRIMARY KEY,
  payload TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','sent','failed')),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  last_error TEXT,
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX IF NOT EXISTS idx_outbox_status_created ON feedback_outbox (status, created_at);

CREATE TABLE IF NOT EXISTS app_meta (
  key TEXT NOT NULL PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

