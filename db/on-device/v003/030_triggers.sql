--liquibase formatted sql
-- The rules of version 2, created again after the rebuild of 010; B1 compares broker_key, B7 locks from the Move on.

--changeset db-claude:v003-030-001-tr_issuer_company_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_issuer_company_bu_created_at
BEFORE UPDATE OF created_at ON issuer_company FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-002-tr_issuer_company_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_issuer_company_au_row_version
AFTER UPDATE ON issuer_company FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE issuer_company SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-003-tr_data_source_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_data_source_bu_created_at
BEFORE UPDATE OF created_at ON data_source FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-004-tr_data_source_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_data_source_au_row_version
AFTER UPDATE ON data_source FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE data_source SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-005-tr_bond_instrument_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_instrument_bu_created_at
BEFORE UPDATE OF created_at ON bond_instrument FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-006-tr_bond_instrument_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_instrument_au_row_version
AFTER UPDATE ON bond_instrument FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE bond_instrument SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-007-tr_goal_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_goal_bu_created_at
BEFORE UPDATE OF created_at ON goal FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-008-tr_goal_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_goal_au_row_version
AFTER UPDATE ON goal FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE goal SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-009-tr_bond_position_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_position_bu_created_at
BEFORE UPDATE OF created_at ON bond_position FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-010-tr_bond_position_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_position_au_row_version
AFTER UPDATE ON bond_position FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE bond_position SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-011-tr_watchlist_entry_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_watchlist_entry_bu_created_at
BEFORE UPDATE OF created_at ON watchlist_entry FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-012-tr_watchlist_entry_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_watchlist_entry_au_row_version
AFTER UPDATE ON watchlist_entry FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE watchlist_entry SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-013-tr_holding_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_holding_bu_created_at
BEFORE UPDATE OF created_at ON holding FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-014-tr_holding_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_holding_au_row_version
AFTER UPDATE ON holding FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE holding SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-015-tr_monthly_payment_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_monthly_payment_bu_created_at
BEFORE UPDATE OF created_at ON monthly_payment FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-016-tr_monthly_payment_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_monthly_payment_au_row_version
AFTER UPDATE ON monthly_payment FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE monthly_payment SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-017-tr_alert_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_alert_bu_created_at
BEFORE UPDATE OF created_at ON alert FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-018-tr_alert_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_alert_au_row_version
AFTER UPDATE ON alert FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE alert SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-019-tr_fetch_run_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_fetch_run_bu_created_at
BEFORE UPDATE OF created_at ON fetch_run FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-020-tr_fetch_run_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_fetch_run_au_row_version
AFTER UPDATE ON fetch_run FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE fetch_run SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-021-tr_job_run_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_job_run_bu_created_at
BEFORE UPDATE OF created_at ON job_run FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-022-tr_job_run_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_job_run_au_row_version
AFTER UPDATE ON job_run FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE job_run SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-023-tr_app_settings_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_app_settings_bu_created_at
BEFORE UPDATE OF created_at ON app_settings FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-024-tr_app_settings_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_app_settings_au_row_version
AFTER UPDATE ON app_settings FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE app_settings SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-025-tr_feedback_outbox_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_feedback_outbox_bu_created_at
BEFORE UPDATE OF created_at ON feedback_outbox FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-026-tr_feedback_outbox_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_feedback_outbox_au_row_version
AFTER UPDATE ON feedback_outbox FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE feedback_outbox SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-027-tr_update_check_bu_created_at labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_update_check_bu_created_at
BEFORE UPDATE OF created_at ON update_check FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

--changeset db-claude:v003-030-028-tr_update_check_au_row_version labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_update_check_au_row_version
AFTER UPDATE ON update_check FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE update_check SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

--changeset db-claude:v003-030-029-tr_bond_instrument_bi_issuer_code labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_instrument_bi_issuer_code
BEFORE INSERT ON bond_instrument FOR EACH ROW WHEN (SELECT issuer_code FROM issuer_company WHERE id = NEW.issuer_company_id) IS NOT substr(NEW.isin, 4, 4)
BEGIN
  SELECT RAISE(ABORT, 'L4-4: ISIN characters 4-7 must equal the issuer code of its company');
END;

--changeset db-claude:v003-030-030-tr_bond_instrument_bu_identity labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_instrument_bu_identity
BEFORE UPDATE OF isin, issuer_company_id ON bond_instrument FOR EACH ROW WHEN NEW.isin IS NOT OLD.isin OR NEW.issuer_company_id IS NOT OLD.issuer_company_id
BEGIN
  SELECT RAISE(ABORT, 'B10: ISIN and issuer link never change');
END;

--changeset db-claude:v003-030-031-tr_issuer_company_bu_code labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_issuer_company_bu_code
BEFORE UPDATE OF issuer_code ON issuer_company FOR EACH ROW WHEN NEW.issuer_code IS NOT OLD.issuer_code
BEGIN
  SELECT RAISE(ABORT, 'B10: issuer code never changes');
END;

--changeset db-claude:v003-030-032-tr_issuer_company_bd_in_use labels:schema,rule splitStatements:false
--comment: CR-030, CR-041, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_issuer_company_bd_in_use
BEFORE DELETE ON issuer_company FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_instrument b WHERE b.issuer_company_id = OLD.id)
BEGIN
  SELECT RAISE(ABORT, 'CRUD: a company with a bond is not deleted');
END;

--changeset db-claude:v003-030-033-tr_bond_instrument_bd_in_use labels:schema,rule splitStatements:false
--comment: CR-030, CR-041, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_instrument_bd_in_use
BEFORE DELETE ON bond_instrument FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = OLD.id)
BEGIN
  SELECT RAISE(ABORT, 'CRUD: a bond on the Watchlist or in the Portfolio is not deleted');
END;

--changeset db-claude:v003-030-034-tr_goal_bd_never labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_goal_bd_never
BEFORE DELETE ON goal FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'CRUD: goal rows are never deleted');
END;

--changeset db-claude:v003-030-035-tr_data_source_bd_never labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_data_source_bd_never
BEFORE DELETE ON data_source FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'CRUD: data_source rows are never deleted');
END;

--changeset db-claude:v003-030-036-tr_bond_position_bi_b1_one_active labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_position_bi_b1_one_active
BEFORE INSERT ON bond_position FOR EACH ROW WHEN EXISTS (
  SELECT 1
  FROM v_bond_position v,
       bond_instrument nb JOIN issuer_company nc ON nc.id = nb.issuer_company_id
  WHERE nb.id = NEW.bond_instrument_id
    AND v.is_active
    AND (v.issuer_company_id = nc.id OR (v.normalised_name <> '' AND v.normalised_name = nc.normalised_name))
    AND NOT (v.watch_state = 'watching' AND v.bond_instrument_id = NEW.bond_instrument_id
             AND v.broker_key <> NEW.broker_key))
BEGIN
  SELECT RAISE(ABORT, 'B1: DBC-01 this company already has a bought bond, another watched ISIN, or this ISIN at the same broker');
END;

--changeset db-claude:v003-030-037-tr_bond_position_bu_b1_same_broker labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_position_bu_b1_same_broker
BEFORE UPDATE OF broker_name ON bond_position FOR EACH ROW WHEN NEW.broker_name IS NOT OLD.broker_name AND EXISTS (
  SELECT 1 FROM v_bond_position v
  WHERE v.bond_position_id <> NEW.id AND v.bond_instrument_id = NEW.bond_instrument_id AND v.is_active
    AND v.broker_key = NEW.broker_key)
BEGIN
  SELECT RAISE(ABORT, 'B1: DBC-01 this ISIN is already on the Watchlist at the same broker');
END;

--changeset db-claude:v003-030-038-tr_issuer_company_au_b1_rename labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_issuer_company_au_b1_rename
AFTER UPDATE OF company_name ON issuer_company FOR EACH ROW WHEN NEW.normalised_name <> ''
  AND NEW.normalised_name IS NOT OLD.normalised_name
  AND EXISTS (SELECT 1 FROM v_bond_position v WHERE v.is_active AND v.issuer_company_id = NEW.id)
  AND EXISTS (SELECT 1 FROM v_bond_position v WHERE v.is_active AND v.issuer_company_id <> NEW.id AND v.normalised_name = NEW.normalised_name)
BEGIN
  SELECT RAISE(ABORT, 'B1: DBC-03 this name belongs to another company that already has an active ISIN');
END;

--changeset db-claude:v003-030-039-tr_bond_position_bu_b7_fill_once labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_bond_position_bu_b7_fill_once
BEFORE UPDATE ON bond_position FOR EACH ROW WHEN NEW.id IS NOT OLD.id OR NEW.bond_instrument_id IS NOT OLD.bond_instrument_id OR NEW.saved_at IS NOT OLD.saved_at OR (OLD.goal_id IS NOT NULL AND NEW.goal_id IS NOT OLD.goal_id) OR (OLD.limit_override_minor IS NOT NULL AND NEW.limit_override_minor IS NOT OLD.limit_override_minor) OR (OLD.limit_override_acknowledged_at IS NOT NULL AND NEW.limit_override_acknowledged_at IS NOT OLD.limit_override_acknowledged_at) OR (EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = OLD.id) AND ((OLD.planned_amount_minor IS NOT NULL AND NEW.planned_amount_minor IS NOT OLD.planned_amount_minor) OR (OLD.planned_quantity IS NOT NULL AND NEW.planned_quantity IS NOT OLD.planned_quantity) OR (OLD.broker_name IS NOT NULL AND NEW.broker_name IS NOT OLD.broker_name) OR (OLD.offered_yield_percent IS NOT NULL AND NEW.offered_yield_percent IS NOT OLD.offered_yield_percent) OR (OLD.source_note IS NOT NULL AND NEW.source_note IS NOT OLD.source_note) OR NEW.own_values IS NOT OLD.own_values))
BEGIN
  SELECT RAISE(ABORT, 'B7: DBC-24 entered values can change while the bond is watched; from the Move on an empty field may be filled once');
END;

--changeset db-claude:v003-030-040-tr_watchlist_entry_bi_b4_unmoved labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_watchlist_entry_bi_b4_unmoved
BEFORE INSERT ON watchlist_entry FOR EACH ROW WHEN NEW.moved_at IS NOT NULL
BEGIN
  SELECT RAISE(ABORT, 'B4: a new watchlist entry cannot start as moved');
END;

--changeset db-claude:v003-030-041-tr_watchlist_entry_bu_b4_moved_once labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_watchlist_entry_bu_b4_moved_once
BEFORE UPDATE ON watchlist_entry FOR EACH ROW WHEN NEW.bond_position_id IS NOT OLD.bond_position_id OR (OLD.moved_at IS NOT NULL AND NEW.moved_at IS NOT OLD.moved_at) OR (NEW.moved_at IS NOT NULL AND NOT EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = NEW.bond_position_id))
BEGIN
  SELECT RAISE(ABORT, 'B4: moved_at is set once, only by a Move');
END;

--changeset db-claude:v003-030-042-tr_holding_bi_b4_from_watchlist labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_holding_bi_b4_from_watchlist
BEFORE INSERT ON holding FOR EACH ROW WHEN NOT EXISTS (SELECT 1 FROM watchlist_entry w WHERE w.bond_position_id = NEW.bond_position_id AND w.moved_at IS NULL)
BEGIN
  SELECT RAISE(ABORT, 'B4: only an unmoved watchlist entry can be moved to the portfolio');
END;

--changeset db-claude:v003-030-043-tr_holding_ai_b4_set_moved labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_holding_ai_b4_set_moved
AFTER INSERT ON holding FOR EACH ROW
BEGIN
  UPDATE watchlist_entry SET moved_at = CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) WHERE bond_position_id = NEW.bond_position_id;
END;

--changeset db-claude:v003-030-044-tr_holding_ai_b18_drop_other_brokers labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_holding_ai_b18_drop_other_brokers
AFTER INSERT ON holding FOR EACH ROW
BEGIN
  DELETE FROM change_log WHERE bond_position_id IN (
    SELECT v.bond_position_id FROM v_bond_position v
    WHERE v.bond_position_id <> NEW.bond_position_id AND v.watch_state = 'watching' AND v.is_active
      AND v.bond_instrument_id = (SELECT p.bond_instrument_id FROM bond_position p WHERE p.id = NEW.bond_position_id));
  DELETE FROM watchlist_entry WHERE bond_position_id IN (
    SELECT v.bond_position_id FROM v_bond_position v
    WHERE v.bond_position_id <> NEW.bond_position_id AND v.watch_state = 'watching' AND v.is_active
      AND v.bond_instrument_id = (SELECT p.bond_instrument_id FROM bond_position p WHERE p.id = NEW.bond_position_id));
  DELETE FROM bond_position WHERE bond_instrument_id = (SELECT p.bond_instrument_id FROM bond_position p WHERE p.id = NEW.bond_position_id)
    AND id <> NEW.bond_position_id
    AND NOT EXISTS (SELECT 1 FROM watchlist_entry w WHERE w.bond_position_id = bond_position.id)
    AND NOT EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = bond_position.id);
END;

--changeset db-claude:v003-030-045-tr_holding_bi_b2_company_limit labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_holding_bi_b2_company_limit
BEFORE INSERT ON holding FOR EACH ROW WHEN
  (SELECT count(*) FROM app_settings) = 0
  OR NEW.invested_minor > (SELECT COALESCE(p.limit_override_minor, s.company_limit_minor) + s.company_limit_buffer_minor
                           FROM bond_position p, app_settings s WHERE p.id = NEW.bond_position_id)
BEGIN
  SELECT RAISE(ABORT, 'B2: DBC-06 invested amount is above the company limit; acknowledge an override for this company first');
END;

--changeset db-claude:v003-030-046-tr_holding_bd_b5_permanent labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_holding_bd_b5_permanent
BEFORE DELETE ON holding FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'B5: DBC-23 a holding can never be deleted');
END;

--changeset db-claude:v003-030-047-tr_holding_bu_b7_fill_once labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_holding_bu_b7_fill_once
BEFORE UPDATE ON holding FOR EACH ROW WHEN NEW.bond_position_id IS NOT OLD.bond_position_id OR NEW.purchase_on IS NOT OLD.purchase_on OR NEW.quantity IS NOT OLD.quantity OR NEW.invested_minor IS NOT OLD.invested_minor OR (OLD.broker_ref IS NOT NULL AND NEW.broker_ref IS NOT OLD.broker_ref) OR (OLD.credit_day IS NOT NULL AND NEW.credit_day IS NOT OLD.credit_day)
BEGIN
  SELECT RAISE(ABORT, 'B7: DBC-24 purchase details never change');
END;

--changeset db-claude:v003-030-048-tr_watchlist_entry_bd_b6 labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_watchlist_entry_bd_b6
BEFORE DELETE ON watchlist_entry FOR EACH ROW WHEN OLD.moved_at IS NOT NULL
BEGIN
  SELECT RAISE(ABORT, 'B6: a moved entry belongs to a holding and cannot be removed');
END;

--changeset db-claude:v003-030-049-tr_instrument_change_bu_b11 labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_instrument_change_bu_b11
BEFORE UPDATE ON instrument_change FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'B11: history is append-only');
END;

--changeset db-claude:v003-030-050-tr_instrument_change_bd_b11 labels:schema,rule splitStatements:false
--comment: CR-030, CR-041, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_instrument_change_bd_b11
BEFORE DELETE ON instrument_change FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = OLD.bond_instrument_id)
BEGIN
  SELECT RAISE(ABORT, 'B11: the history of a bond on the Watchlist or in the Portfolio is not deleted');
END;

--changeset db-claude:v003-030-051-tr_change_log_bu_b11 labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_change_log_bu_b11
BEFORE UPDATE ON change_log FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'B11: history is append-only');
END;

--changeset db-claude:v003-030-052-tr_change_log_bd_b11 labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_change_log_bd_b11
BEFORE DELETE ON change_log FOR EACH ROW WHEN EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = OLD.bond_position_id)
BEGIN
  SELECT RAISE(ABORT, 'B11: the log of a held position is never deleted (only Remove of a watching entry, B6)');
END;

--changeset db-claude:v003-030-053-tr_source_snapshot_bu_b12 labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_source_snapshot_bu_b12
BEFORE UPDATE ON source_snapshot FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'B12: raw scraped data is never edited');
END;

--changeset db-claude:v003-030-054-tr_monthly_payment_bu_b7_fill_once labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_monthly_payment_bu_b7_fill_once
BEFORE UPDATE ON monthly_payment FOR EACH ROW WHEN NEW.id IS NOT OLD.id OR NEW.holding_id IS NOT OLD.holding_id OR NEW.payout_month IS NOT OLD.payout_month OR NEW.cycle_number IS NOT OLD.cycle_number OR (OLD.recorded_at IS NOT NULL AND NEW.payment_type IS NOT OLD.payment_type) OR (OLD.received_minor IS NOT NULL AND NEW.received_minor IS NOT OLD.received_minor) OR (OLD.tds_minor IS NOT NULL AND NEW.tds_minor IS NOT OLD.tds_minor) OR (OLD.principal_minor IS NOT NULL AND NEW.principal_minor IS NOT OLD.principal_minor) OR (OLD.credit_on IS NOT NULL AND NEW.credit_on IS NOT OLD.credit_on) OR (OLD.remarks_chip IS NOT NULL AND NEW.remarks_chip IS NOT OLD.remarks_chip) OR (OLD.note IS NOT NULL AND NEW.note IS NOT OLD.note) OR (OLD.exit_on IS NOT NULL AND NEW.exit_on IS NOT OLD.exit_on) OR (OLD.liquidation_proceeds_minor IS NOT NULL AND NEW.liquidation_proceeds_minor IS NOT OLD.liquidation_proceeds_minor) OR (OLD.exit_reason_chip IS NOT NULL AND NEW.exit_reason_chip IS NOT OLD.exit_reason_chip) OR (OLD.exit_remark IS NOT NULL AND NEW.exit_remark IS NOT OLD.exit_remark) OR (OLD.recorded_at IS NOT NULL AND NEW.recorded_at IS NOT OLD.recorded_at)
BEGIN
  SELECT RAISE(ABORT, 'B7: DBC-25 a recorded payment never changes');
END;

--changeset db-claude:v003-030-055-tr_monthly_payment_bd_b16 labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_monthly_payment_bd_b16
BEFORE DELETE ON monthly_payment FOR EACH ROW WHEN OLD.recorded_at IS NOT NULL
  OR NOT EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = OLD.holding_id AND e.payment_type = 'earlyExit'
                 AND e.recorded_at IS NOT NULL AND e.payout_month < OLD.payout_month)
BEGIN
  SELECT RAISE(ABORT, 'B16: DBC-38 only unpaid months after a recorded early exit can be removed');
END;

--changeset db-claude:v003-030-056-tr_monthly_payment_bi_b17 labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_monthly_payment_bi_b17
BEFORE INSERT ON monthly_payment FOR EACH ROW WHEN NEW.recorded_at IS NOT NULL AND EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = NEW.holding_id AND e.id IS NOT NEW.id AND e.recorded_at IS NOT NULL AND e.payment_type IN ('maturityRedemption', 'earlyExit') AND (e.payout_month < NEW.payout_month OR NEW.payment_type IN ('maturityRedemption', 'earlyExit')))
BEGIN
  SELECT RAISE(ABORT, 'B17: DBC-37 nothing is recorded after a recorded final exit');
END;

--changeset db-claude:v003-030-057-tr_monthly_payment_bu_b17 labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_monthly_payment_bu_b17
BEFORE UPDATE OF recorded_at ON monthly_payment FOR EACH ROW WHEN OLD.recorded_at IS NULL AND NEW.recorded_at IS NOT NULL AND EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = NEW.holding_id AND e.id IS NOT NEW.id AND e.recorded_at IS NOT NULL AND e.payment_type IN ('maturityRedemption', 'earlyExit') AND (e.payout_month < NEW.payout_month OR NEW.payment_type IN ('maturityRedemption', 'earlyExit')))
BEGIN
  SELECT RAISE(ABORT, 'B17: DBC-37 nothing is recorded after a recorded final exit');
END;

--changeset db-claude:v003-030-058-tr_alert_bu_dbc30_history labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_alert_bu_dbc30_history
BEFORE UPDATE OF severity, raised_at, alert_type ON alert FOR EACH ROW WHEN NEW.severity IS NOT OLD.severity OR NEW.raised_at IS NOT OLD.raised_at OR NEW.alert_type IS NOT OLD.alert_type
BEGIN
  SELECT RAISE(ABORT, 'DBC-30: alert type, severity and raised time never change');
END;

--changeset db-claude:v003-030-059-tr_app_settings_bi_single_row labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_app_settings_bi_single_row
BEFORE INSERT ON app_settings FOR EACH ROW WHEN (SELECT count(*) FROM app_settings) > 0
BEGIN
  SELECT RAISE(ABORT, 'ONE: app_settings holds exactly one row');
END;

--changeset db-claude:v003-030-060-tr_app_settings_bd_single_row labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_app_settings_bd_single_row
BEFORE DELETE ON app_settings FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'ONE: app_settings row is never deleted');
END;

--changeset db-claude:v003-030-061-tr_update_check_bi_single_row labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_update_check_bi_single_row
BEFORE INSERT ON update_check FOR EACH ROW WHEN (SELECT count(*) FROM update_check) > 0
BEGIN
  SELECT RAISE(ABORT, 'ONE: update_check holds exactly one row');
END;

--changeset db-claude:v003-030-062-tr_update_check_bd_single_row labels:schema,rule splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
CREATE TRIGGER tr_update_check_bd_single_row
BEFORE DELETE ON update_check FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'ONE: update_check row is never deleted');
END;

--changeset db-claude:v003-030-063-tr_instrument_rating_bu_b11 labels:schema,rule splitStatements:false
--comment: CR-031, ADR-0016, FEAT-237
CREATE TRIGGER tr_instrument_rating_bu_b11
BEFORE UPDATE ON instrument_rating FOR EACH ROW WHEN NEW.last_seen_at < OLD.last_seen_at
  OR (NEW.id, NEW.bond_instrument_id, NEW.data_source_id, NEW.rating_agency, NEW.agency_name, NEW.statement_kind, NEW.grade, NEW.sent_grade, NEW.outlook, NEW.rating_action, NEW.rating_watch, NEW.rated_on, NEW.first_seen_at)
  IS NOT (OLD.id, OLD.bond_instrument_id, OLD.data_source_id, OLD.rating_agency, OLD.agency_name, OLD.statement_kind, OLD.grade, OLD.sent_grade, OLD.outlook, OLD.rating_action, OLD.rating_watch, OLD.rated_on, OLD.first_seen_at)
BEGIN
  SELECT RAISE(ABORT, 'B11: only last_seen_at moves, and only upwards');
END;

--changeset db-claude:v003-030-064-tr_instrument_rating_bd_b11 labels:schema,rule splitStatements:false
--comment: CR-031, CR-041, ADR-0016, FEAT-237
CREATE TRIGGER tr_instrument_rating_bd_b11
BEFORE DELETE ON instrument_rating FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = OLD.bond_instrument_id)
BEGIN
  SELECT RAISE(ABORT, 'B11: a rating sentence of a bond on the Watchlist or in the Portfolio is not deleted');
END;
