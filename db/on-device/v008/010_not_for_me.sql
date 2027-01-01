--liquibase formatted sql
-- The first payout after the purchase can belong to the seller: it is saved as "not for me", with all amounts 0.

--changeset db-claude:v008-010-001-monthly_payment labels:schema splitStatements:false
--comment: CR-080, ADR-0021, FEAT-033
ALTER TABLE monthly_payment ADD COLUMN is_not_for_me INTEGER NOT NULL DEFAULT 0
    CONSTRAINT ck_monthly_payment_is_not_for_me CHECK (is_not_for_me IN (0, 1) AND (is_not_for_me = 0 OR (cycle_number = 1 AND recorded_at IS NOT NULL AND payment_type NOT IN ('maturityRedemption', 'earlyExit') AND received_minor = 0 AND tds_minor = 0 AND principal_minor = 0)));
