-- 0001_init: create full v1 schema
-- Idempotent CREATE IF NOT EXISTS. One transaction. Bump user_version after success.
PRAGMA foreign_keys = ON;
BEGIN;
-- DK Bond Tracker physical schema v1 (DBD-PHYSICAL-DESIGN)
-- Generated from logical_schema.json · SQLite · money = INTEGER minor units
-- Provisional: payment_ledger ON DELETE CASCADE (Q-DELETE-LEDGER); money INTEGER (Q-MONEY)

CREATE TABLE IF NOT EXISTS financial_goals (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  monthly_amount_minor INTEGER NOT NULL,
  start_date TEXT NOT NULL,
  end_date TEXT NOT NULL,
  total_months INTEGER NOT NULL CHECK (total_months > 0),
  target_amount_minor INTEGER NOT NULL,
  saved_amount_minor INTEGER DEFAULT 0,
  note TEXT,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','achieved','archived'))
);

CREATE INDEX IF NOT EXISTS idx_goals_status ON financial_goals (status);

CREATE TABLE IF NOT EXISTS bonds (
  id INTEGER PRIMARY KEY,
  isin TEXT NOT NULL UNIQUE CHECK (length(isin)=12),
  company TEXT NOT NULL,
  name TEXT NOT NULL,
  watch_state TEXT NOT NULL DEFAULT 'holding' CHECK (watch_state IN ('holding','watching')),
  status TEXT NOT NULL DEFAULT 'On-going' CHECK (status IS NULL OR status IN ('Danger','Maturing','On-going','Matured','Delayed','Settled')),
  credit_day INTEGER NOT NULL CHECK (credit_day BETWEEN 1 AND 31),
  listing_status TEXT NOT NULL DEFAULT 'unknown' CHECK (listing_status IN ('listed','unlisted','unknown')),
  amount_minor INTEGER NOT NULL,
  goal_id INTEGER,
  created_at TEXT NOT NULL,
  start_date TEXT,
  end_date TEXT,
  tenure_months INTEGER,
  maturity_minor INTEGER,
  maturity_date TEXT,
  face_value_minor INTEGER,
  rating TEXT,
  agency TEXT,
  coupon_percent REAL,
  expected_yield_percent REAL,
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
  month TEXT NOT NULL CHECK (month LIKE '____-__'),
  amount_minor INTEGER NOT NULL,
  paid INTEGER NOT NULL DEFAULT 0 CHECK (paid IN (0,1)),
  tds_applied INTEGER NOT NULL DEFAULT 1 CHECK (tds_applied IN (0,1)),
  FOREIGN KEY (bond_id) REFERENCES bonds(id) ON DELETE CASCADE,
  UNIQUE (bond_id, month)
);

CREATE INDEX IF NOT EXISTS idx_ledger_bond ON payment_ledger (bond_id);
CREATE INDEX IF NOT EXISTS idx_ledger_month ON payment_ledger (month);
CREATE INDEX IF NOT EXISTS idx_ledger_paid_month ON payment_ledger (paid, month);

CREATE TABLE IF NOT EXISTS bond_master (
  isin TEXT PRIMARY KEY,
  company TEXT,
  coupon_percent REAL,
  payout_cycle TEXT CHECK (payout_cycle IS NULL OR payout_cycle IN ('monthly','quarterly','annual')),
  face_value_minor INTEGER,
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
  attempts INTEGER NOT NULL DEFAULT 0,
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
