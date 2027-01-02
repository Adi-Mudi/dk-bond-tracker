--liquibase formatted sql
-- Rules of the payments, made new. B7: a saved payment never changes to or from "not for me".
-- B17: after an early exit the month of the exit day is the border, whatever month the exit is stored in.

--changeset db-claude:v008-030-001-tr_monthly_payment_bu_b7_fill_once labels:schema,rule splitStatements:false
--comment: CR-080, ADR-0021, FEAT-033
DROP TRIGGER tr_monthly_payment_bu_b7_fill_once;

--changeset db-claude:v008-030-002-tr_monthly_payment_bu_b7_fill_once labels:schema,rule splitStatements:false
--comment: CR-080, ADR-0021, FEAT-033
CREATE TRIGGER tr_monthly_payment_bu_b7_fill_once
BEFORE UPDATE ON monthly_payment FOR EACH ROW WHEN NEW.id IS NOT OLD.id OR NEW.holding_id IS NOT OLD.holding_id OR NEW.payout_month IS NOT OLD.payout_month OR NEW.cycle_number IS NOT OLD.cycle_number OR (OLD.recorded_at IS NOT NULL AND NEW.payment_type IS NOT OLD.payment_type) OR (OLD.recorded_at IS NOT NULL AND NEW.is_not_for_me IS NOT OLD.is_not_for_me) OR (OLD.received_minor IS NOT NULL AND NEW.received_minor IS NOT OLD.received_minor) OR (OLD.tds_minor IS NOT NULL AND NEW.tds_minor IS NOT OLD.tds_minor) OR (OLD.principal_minor IS NOT NULL AND NEW.principal_minor IS NOT OLD.principal_minor) OR (OLD.credit_on IS NOT NULL AND NEW.credit_on IS NOT OLD.credit_on) OR (OLD.remarks_chip IS NOT NULL AND NEW.remarks_chip IS NOT OLD.remarks_chip) OR (OLD.note IS NOT NULL AND NEW.note IS NOT OLD.note) OR (OLD.exit_on IS NOT NULL AND NEW.exit_on IS NOT OLD.exit_on) OR (OLD.liquidation_proceeds_minor IS NOT NULL AND NEW.liquidation_proceeds_minor IS NOT OLD.liquidation_proceeds_minor) OR (OLD.exit_reason_chip IS NOT NULL AND NEW.exit_reason_chip IS NOT OLD.exit_reason_chip) OR (OLD.exit_remark IS NOT NULL AND NEW.exit_remark IS NOT OLD.exit_remark) OR (OLD.recorded_at IS NOT NULL AND NEW.recorded_at IS NOT OLD.recorded_at)
BEGIN
  SELECT RAISE(ABORT, 'B7: DBC-25 a recorded payment never changes');
END;

--changeset db-claude:v008-030-003-tr_monthly_payment_bi_b17 labels:schema,rule splitStatements:false
--comment: CR-080, ADR-0021, FEAT-033
DROP TRIGGER tr_monthly_payment_bi_b17;

--changeset db-claude:v008-030-004-tr_monthly_payment_bi_b17 labels:schema,rule splitStatements:false
--comment: CR-080, ADR-0021, FEAT-033
CREATE TRIGGER tr_monthly_payment_bi_b17
BEFORE INSERT ON monthly_payment FOR EACH ROW WHEN NEW.recorded_at IS NOT NULL AND EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = NEW.holding_id AND e.id IS NOT NEW.id AND e.recorded_at IS NOT NULL AND e.payment_type IN ('maturityRedemption', 'earlyExit') AND (CASE e.payment_type WHEN 'earlyExit' THEN substr(e.exit_on, 1, 7) ELSE e.payout_month END < NEW.payout_month OR NEW.payment_type IN ('maturityRedemption', 'earlyExit')))
BEGIN
  SELECT RAISE(ABORT, 'B17: DBC-37 nothing is recorded after a recorded final exit');
END;

--changeset db-claude:v008-030-005-tr_monthly_payment_bu_b17 labels:schema,rule splitStatements:false
--comment: CR-080, ADR-0021, FEAT-033
DROP TRIGGER tr_monthly_payment_bu_b17;

--changeset db-claude:v008-030-006-tr_monthly_payment_bu_b17 labels:schema,rule splitStatements:false
--comment: CR-080, ADR-0021, FEAT-033
CREATE TRIGGER tr_monthly_payment_bu_b17
BEFORE UPDATE OF recorded_at ON monthly_payment FOR EACH ROW WHEN OLD.recorded_at IS NULL AND NEW.recorded_at IS NOT NULL AND EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = NEW.holding_id AND e.id IS NOT NEW.id AND e.recorded_at IS NOT NULL AND e.payment_type IN ('maturityRedemption', 'earlyExit') AND (CASE e.payment_type WHEN 'earlyExit' THEN substr(e.exit_on, 1, 7) ELSE e.payout_month END < NEW.payout_month OR NEW.payment_type IN ('maturityRedemption', 'earlyExit')))
BEGIN
  SELECT RAISE(ABORT, 'B17: DBC-37 nothing is recorded after a recorded final exit');
END;
