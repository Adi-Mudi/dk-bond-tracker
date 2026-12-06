/* Linked to counterpart via isin (logical join R-02 / BR-S20; no SQL FK). */
CREATE TABLE IF NOT EXISTS "bonds" (
	"id" INTEGER NOT NULL,
	-- 12-char ISIN UNIQUE natural key | Q2: stored uppercase; normalize before insert (developer 2026-12-04)
	"isin" TEXT NOT NULL UNIQUE CHECK(length(isin)=12 AND isin = upper(isin)),
	"company" TEXT NOT NULL,
	-- bond.json required
	"name" TEXT NOT NULL,
	"watch_state" TEXT NOT NULL DEFAULT 'holding' CHECK(watch_state IN ('holding','watching')),
	-- BondStatus shared-conventions (F-B4-01)
	"status" TEXT NOT NULL DEFAULT 'On-going' CHECK(status IS NULL OR status IN ('Danger','Maturing','On-going','Matured','Delayed','Settled')),
	"credit_day" INTEGER NOT NULL CHECK(credit_day BETWEEN 1 AND 31),
	"listing_status" TEXT NOT NULL DEFAULT 'unknown' CHECK(listing_status IN ('listed','unlisted','unknown')),
	-- Money amountMinor — integer paise (BR-S01) | Q1: non-negative (developer 2026-12-04)
	"amount_minor" INTEGER NOT NULL CHECK(amount_minor >= 0),
	-- ON DELETE RESTRICT (R-03)
	"goal_id" INTEGER,
	-- DateTimeUtc ISO-8601
	"created_at" TEXT NOT NULL,
	-- added F-PDM sync
	"updated_at" TEXT,
	-- DateUtc
	"start_date" TEXT,
	-- DateUtc
	"end_date" TEXT,
	"tenure_months" INTEGER CHECK(tenure_months IS NULL OR tenure_months > 0),
	-- money | Q1: non-negative (developer 2026-12-04)
	"maturity_minor" INTEGER CHECK(maturity_minor >= 0),
	"maturity_date" TEXT,
	-- money | Q1: non-negative (developer 2026-12-04)
	"face_value_minor" INTEGER CHECK(face_value_minor >= 0),
	"rating" TEXT,
	"agency" TEXT,
	"coupon_percent" REAL CHECK(coupon_percent IS NULL OR (coupon_percent >= 0 AND coupon_percent <= 100)),
	"expected_yield_percent" REAL CHECK(expected_yield_percent IS NULL OR (expected_yield_percent >= 0 AND expected_yield_percent <= 100)),
	"payout_cycle" TEXT CHECK(payout_cycle IS NULL OR payout_cycle IN ('monthly','quarterly','annual')),
	-- IssuerType (F-B4-01)
	"issuer_type" TEXT CHECK(issuer_type IS NULL OR issuer_type IN ('corporate_bond','ncd','sdi','government','fd')),
	"secured" INTEGER CHECK(secured IS NULL OR secured IN (0,1)),
	"broker" TEXT,
	-- WL-E1 F-02
	"broker_ref" TEXT,
	-- WL-D4/E1 F-02
	"qty" REAL CHECK(qty IS NULL OR qty > 0),
	-- F-03 schedule basis
	"interest_payout_minor" INTEGER CHECK(interest_payout_minor IS NULL OR interest_payout_minor >= 0),
	"purchase_date" TEXT,
	"source_note" TEXT,
	PRIMARY KEY("id"),
	FOREIGN KEY ("goal_id") REFERENCES "financial_goals"("id")
	ON UPDATE NO ACTION ON DELETE RESTRICT,
	FOREIGN KEY ("isin") REFERENCES "bond_master"("isin")
	ON UPDATE NO ACTION ON DELETE RESTRICT
);

CREATE INDEX "idx_bonds_watch_status"
ON "bonds" ("watch_state", "status");

CREATE INDEX "idx_bonds_goal"
ON "bonds" ("goal_id");

CREATE INDEX "idx_bonds_created"
ON "bonds" ("created_at");
CREATE TABLE IF NOT EXISTS "payment_ledger" (
	"id" INTEGER NOT NULL,
	"bond_id" INTEGER NOT NULL,
	-- YYYY-MM | F-STD-02: real calendar month bounds
	"month" TEXT NOT NULL CHECK(month LIKE '____-__' AND substr(month,5,1)='-' AND length(month)=7 AND CAST(substr(month,6,2) AS INTEGER) BETWEEN 1 AND 12 AND CAST(substr(month,1,4) AS INTEGER) BETWEEN 2000 AND 2100),
	-- money | Q1: non-negative (developer 2026-12-04)
	"amount_minor" INTEGER NOT NULL CHECK(amount_minor >= 0),
	"paid" INTEGER NOT NULL DEFAULT 0 CHECK(paid IN (0,1)),
	"tds_applied" INTEGER NOT NULL DEFAULT 1 CHECK(tds_applied IN (0,1)),
	-- added F-PDM sync
	"created_at" TEXT NOT NULL,
	-- added F-PDM sync
	"updated_at" TEXT,
	-- PF-E4 F-01
	"payment_type" TEXT CHECK(payment_type IS NULL OR payment_type IN ('interest_after_tds','gross_interest','interest_plus_principal','principal_only','maturity_redemption','early_exit')),
	-- F-01
	"interest_minor" INTEGER CHECK(interest_minor IS NULL OR interest_minor >= 0),
	-- F-01
	"principal_minor" INTEGER CHECK(principal_minor IS NULL OR principal_minor >= 0),
	-- F-01
	"tds_minor" INTEGER CHECK(tds_minor IS NULL OR tds_minor >= 0),
	-- PF-E6 F-01
	"credit_date" TEXT CHECK(credit_date IS NULL OR length(credit_date)=10),
	-- PF-E7 F-01
	"remarks_chip" TEXT CHECK(remarks_chip IS NULL OR remarks_chip IN ('on_time','late_bank_holiday','late_other','tds_adjusted','other')),
	-- PF-E7 F-01
	"note" TEXT,
	-- PF-E9 F-01
	"exit_remark" TEXT,
	PRIMARY KEY("id"),
	FOREIGN KEY ("bond_id") REFERENCES "bonds"("id")
	ON UPDATE NO ACTION ON DELETE CASCADE
);

CREATE INDEX "idx_ledger_month"
ON "payment_ledger" ("month");

CREATE INDEX "idx_ledger_paid_month"
ON "payment_ledger" ("paid", "month");
/* Linked to counterpart via isin (logical join R-02 / BR-S20; no SQL FK). */
CREATE TABLE IF NOT EXISTS "bond_master" (
	-- Q2: stored uppercase; normalize before insert (developer 2026-12-04)
	"isin" TEXT NOT NULL CHECK(length(isin)=12 AND isin = upper(isin)),
	"company" TEXT,
	"coupon_percent" REAL CHECK(coupon_percent IS NULL OR (coupon_percent >= 0 AND coupon_percent <= 100)),
	"payout_cycle" TEXT CHECK(payout_cycle IS NULL OR payout_cycle IN ('monthly','quarterly','annual')),
	-- money | Q1: non-negative (developer 2026-12-04)
	"face_value_minor" INTEGER CHECK(face_value_minor >= 0),
	"rating" TEXT,
	"rating_agency" TEXT,
	-- IssuerType (F-B4-01)
	"issuer_type" TEXT CHECK(issuer_type IS NULL OR issuer_type IN ('corporate_bond','ncd','sdi','government','fd')),
	"secured" INTEGER CHECK(secured IS NULL OR secured IN (0,1)),
	"listing_status" TEXT CHECK(listing_status IS NULL OR listing_status IN ('listed','unlisted','unknown')),
	"maturity_date" TEXT,
	-- BR-S18 provenance
	"source" TEXT NOT NULL,
	-- BR-S18 provenance
	"fetched_at" TEXT NOT NULL,
	PRIMARY KEY("isin")
);

CREATE TABLE IF NOT EXISTS "financial_goals" (
	"id" INTEGER NOT NULL,
	"name" TEXT NOT NULL,
	-- money | Q1: non-negative (developer 2026-12-04)
	"monthly_amount_minor" INTEGER NOT NULL CHECK(monthly_amount_minor >= 0),
	"start_date" TEXT NOT NULL,
	"end_date" TEXT NOT NULL,
	"total_months" INTEGER NOT NULL CHECK(total_months > 0),
	-- money | Q1: non-negative (developer 2026-12-04)
	"target_amount_minor" INTEGER NOT NULL CHECK(target_amount_minor >= 0),
	-- money | Q1: non-negative (developer 2026-12-04)
	"saved_amount_minor" INTEGER DEFAULT 0 CHECK(saved_amount_minor >= 0),
	"note" TEXT,
	-- GL-23 archive; F-B2-02
	"status" TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','achieved','archived')),
	-- added F-PDM sync
	"created_at" TEXT NOT NULL,
	-- added F-PDM sync
	"updated_at" TEXT,
	PRIMARY KEY("id")
);

CREATE INDEX "idx_goals_status"
ON "financial_goals" ("status");
CREATE TABLE IF NOT EXISTS "notifications" (
	"id" INTEGER NOT NULL,
	"created_at" TEXT NOT NULL,
	"severity" TEXT NOT NULL CHECK(severity IN ('Danger','Mismatch','Reminder')),
	"message" TEXT NOT NULL,
	"read" INTEGER NOT NULL DEFAULT 0 CHECK(read IN (0,1)),
	-- added F-PDM sync
	"updated_at" TEXT,
	PRIMARY KEY("id")
);

CREATE INDEX "idx_alerts_sev_created"
ON "notifications" ("severity", "created_at");

CREATE INDEX "idx_alerts_read_created"
ON "notifications" ("read", "created_at");
CREATE TABLE IF NOT EXISTS "alert_prefs" (
	"id" INTEGER NOT NULL,
	"key" TEXT NOT NULL UNIQUE,
	-- JSON-encoded value
	"value" TEXT NOT NULL,
	-- added F-PDM sync
	"created_at" TEXT NOT NULL,
	-- added F-PDM sync
	"updated_at" TEXT,
	PRIMARY KEY("id")
);

CREATE TABLE IF NOT EXISTS "feedback_outbox" (
	"id" INTEGER NOT NULL,
	-- JSON body
	"payload" TEXT NOT NULL,
	"status" TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','sent','failed')),
	"created_at" TEXT NOT NULL,
	"attempts" INTEGER NOT NULL DEFAULT 0 CHECK(attempts >= 0),
	"last_error" TEXT,
	-- added F-PDM sync
	"updated_at" TEXT,
	PRIMARY KEY("id")
);

CREATE INDEX "idx_outbox_status_created"
ON "feedback_outbox" ("status", "created_at");
CREATE TABLE IF NOT EXISTS "app_meta" (
	"key" TEXT NOT NULL,
	"value" TEXT NOT NULL,
	"updated_at" TEXT NOT NULL,
	PRIMARY KEY("key")
);

CREATE UNIQUE INDEX idx_bonds_isin_holding ON bonds (isin) WHERE watch_state = 'holding';
CREATE UNIQUE INDEX idx_bonds_isin_broker_watch ON bonds (isin, COALESCE(broker, '')) WHERE watch_state = 'watching';
