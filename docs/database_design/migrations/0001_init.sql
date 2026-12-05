-- 0001_init: create full v1 schema
-- Idempotent CREATE IF NOT EXISTS. DEC-Q1/DEC-Q2 CHECKs included. Bump user_version after success.
PRAGMA foreign_keys = ON;
BEGIN;
-- DK Bond Tracker physical schema v1 (DBD-PHYSICAL-DESIGN)
-- DEC-Q1 money INTEGER >= 0 · DEC-Q2 ISIN stored uppercase · user_version migrations
-- Provisional: payment_ledger ON DELETE CASCADE (Q-DELETE-LEDGER)

CREATE TABLE IF NOT EXISTS financial_goals (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  monthly_amount_minor INTEGER NOT NULL CHECK (monthly_amount_minor >= 0),
  start_date TEXT NOT NULL,
  end_date TEXT NOT NULL,
  total_months INTEGER NOT NULL CHECK (total_months > 0),
  target_amount_minor INTEGER NOT NULL CHECK (target_amount_minor >= 0),
  saved_amount_minor INTEGER DEFAULT 0 CHECK (saved_amount_minor >= 0),
  note TEXT,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','achieved','archived'))
);

CREATE INDEX IF NOT EXISTS idx_goals_status ON financial_goals (status);

CREATE TABLE IF NOT EXISTS bonds (
  id INTEGER PRIMARY KEY,
  isin TEXT NOT NULL UNIQUE CHECK (length(isin)=12 AND isin = upper(isin)),
  company TEXT NOT NULL,
  name TEXT NOT NULL,
  watch_state TEXT NOT NULL DEFAULT 'holding' CHECK (watch_state IN ('holding','watching')),
  status TEXT NOT NULL DEFAULT 'On-going' CHECK (status IS NULL OR status IN ('Danger','Maturing','On-going','Matured','Delayed','Settled')),
  credit_day INTEGER NOT NULL CHECK (credit_day BETWEEN 1 AND 31),
  listing_status TEXT NOT NULL DEFAULT 'unknown' CHECK (listing_status IN ('listed','unlisted','unknown')),
  amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
  goal_id INTEGER,
  created_at TEXT NOT NULL,
  start_date TEXT,
  end_date TEXT,
  tenure_months INTEGER CHECK (tenure_months IS NULL OR tenure_months > 0),
  maturity_minor INTEGER CHECK (maturity_minor >= 0),
  maturity_date TEXT,
  face_value_minor INTEGER CHECK (face_value_minor >= 0),
  rating TEXT,
  agency TEXT,
  coupon_percent REAL CHECK (coupon_percent IS NULL OR (coupon_percent >= 0 AND coupon_percent <= 100)),
  expected_yield_percent REAL CHECK (expected_yield_percent IS NULL OR (expected_yield_percent >= 0 AND expected_yield_percent <= 100)),
  payout_cycle TEXT CHECK (payout_cycle IS NULL OR payout_cycle IN ('monthly','quarterly','annual')),
  issuer_type TEXT CHECK (issuer_type IS NULL OR issuer_type IN ('corporate_bond','ncd','sdi','government','fd')),
  secured INTEGER CHECK (secured IS NULL OR secured IN (0,1)),
  broker TEXT,
  purchase_date TEXT,
  source_note TEXT,
  FOREIGN KEY (goal_id) REFERENCES financial_goals(id) ON DELETE RESTRICT
);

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
  FOREIGN KEY (bond_id) REFERENCES bonds(id) ON DELETE CASCADE,
  UNIQUE (bond_id, month)
);

CREATE INDEX IF NOT EXISTS idx_ledger_bond ON payment_ledger (bond_id);
CREATE INDEX IF NOT EXISTS idx_ledger_month ON payment_ledger (month);
CREATE INDEX IF NOT EXISTS idx_ledger_paid_month ON payment_ledger (paid, month);

CREATE TABLE IF NOT EXISTS bond_master (
  isin TEXT PRIMARY KEY CHECK (length(isin)=12 AND isin = upper(isin)),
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
  created_at TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('Danger','Mismatch','Reminder')),
  message TEXT NOT NULL,
  read INTEGER NOT NULL DEFAULT 0 CHECK (read IN (0,1))
);

CREATE INDEX IF NOT EXISTS idx_alerts_sev_created ON notifications (severity, created_at);
CREATE INDEX IF NOT EXISTS idx_alerts_read_created ON notifications (read, created_at);

CREATE TABLE IF NOT EXISTS alert_prefs (
  id INTEGER PRIMARY KEY,
  key TEXT NOT NULL UNIQUE,
  value TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS feedback_outbox (
  id INTEGER PRIMARY KEY,
  payload TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','sent','failed')),
  created_at TEXT NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  last_error TEXT
);

CREATE INDEX IF NOT EXISTS idx_outbox_status_created ON feedback_outbox (status, created_at);

CREATE TABLE IF NOT EXISTS app_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

PRAGMA user_version = 1;
COMMIT;
