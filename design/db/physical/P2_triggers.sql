-- P2 triggers — DK Bond Tracker physical v0.2.0 (db-claude lane). Design source; moves into the Liquibase changelog at P6.
-- Every RAISE message starts with the rule id (L4 B-number / DBC) so the engine can map it to the friendly error.

-- 1. Technical columns: created_at never changes; every change raises row_version by 1 and refreshes updated_at (optimistic concurrency, ADR-0008)
CREATE TRIGGER tr_issuer_company_bu_created_at
BEFORE UPDATE OF created_at ON issuer_company FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_issuer_company_au_row_version
AFTER UPDATE ON issuer_company FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE issuer_company SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_data_source_bu_created_at
BEFORE UPDATE OF created_at ON data_source FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_data_source_au_row_version
AFTER UPDATE ON data_source FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE data_source SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_bond_instrument_bu_created_at
BEFORE UPDATE OF created_at ON bond_instrument FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_bond_instrument_au_row_version
AFTER UPDATE ON bond_instrument FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE bond_instrument SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_goal_bu_created_at
BEFORE UPDATE OF created_at ON goal FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_goal_au_row_version
AFTER UPDATE ON goal FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE goal SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_bond_position_bu_created_at
BEFORE UPDATE OF created_at ON bond_position FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_bond_position_au_row_version
AFTER UPDATE ON bond_position FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE bond_position SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_watchlist_entry_bu_created_at
BEFORE UPDATE OF created_at ON watchlist_entry FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_watchlist_entry_au_row_version
AFTER UPDATE ON watchlist_entry FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE watchlist_entry SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_holding_bu_created_at
BEFORE UPDATE OF created_at ON holding FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_holding_au_row_version
AFTER UPDATE ON holding FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE holding SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_monthly_payment_bu_created_at
BEFORE UPDATE OF created_at ON monthly_payment FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_monthly_payment_au_row_version
AFTER UPDATE ON monthly_payment FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE monthly_payment SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_alert_bu_created_at
BEFORE UPDATE OF created_at ON alert FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_alert_au_row_version
AFTER UPDATE ON alert FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE alert SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_fetch_run_bu_created_at
BEFORE UPDATE OF created_at ON fetch_run FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_fetch_run_au_row_version
AFTER UPDATE ON fetch_run FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE fetch_run SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_job_run_bu_created_at
BEFORE UPDATE OF created_at ON job_run FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_job_run_au_row_version
AFTER UPDATE ON job_run FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE job_run SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_app_settings_bu_created_at
BEFORE UPDATE OF created_at ON app_settings FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_app_settings_au_row_version
AFTER UPDATE ON app_settings FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE app_settings SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_feedback_outbox_bu_created_at
BEFORE UPDATE OF created_at ON feedback_outbox FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_feedback_outbox_au_row_version
AFTER UPDATE ON feedback_outbox FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE feedback_outbox SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

CREATE TRIGGER tr_update_check_bu_created_at
BEFORE UPDATE OF created_at ON update_check FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at
BEGIN
  SELECT RAISE(ABORT, 'TECH: created_at cannot change');
END;

CREATE TRIGGER tr_update_check_au_row_version
AFTER UPDATE ON update_check FOR EACH ROW WHEN NEW.row_version IS OLD.row_version
BEGIN
  UPDATE update_check SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) ELSE NEW.updated_at END WHERE rowid = NEW.rowid;
END;

-- 2. Reference data: ISIN / issuer code fixed; ISIN chars 4-7 = issuer code (L4 §4); a bond in use, its company, goals and websites are never deleted
CREATE TRIGGER tr_bond_instrument_bi_issuer_code
BEFORE INSERT ON bond_instrument FOR EACH ROW WHEN (SELECT issuer_code FROM issuer_company WHERE id = NEW.issuer_company_id) IS NOT substr(NEW.isin, 4, 4)
BEGIN
  SELECT RAISE(ABORT, 'L4-4: ISIN characters 4-7 must equal the issuer code of its company');
END;

CREATE TRIGGER tr_bond_instrument_bu_identity
BEFORE UPDATE OF isin, issuer_company_id ON bond_instrument FOR EACH ROW WHEN NEW.isin IS NOT OLD.isin OR NEW.issuer_company_id IS NOT OLD.issuer_company_id
BEGIN
  SELECT RAISE(ABORT, 'B10: ISIN and issuer link never change');
END;

CREATE TRIGGER tr_issuer_company_bu_code
BEFORE UPDATE OF issuer_code ON issuer_company FOR EACH ROW WHEN NEW.issuer_code IS NOT OLD.issuer_code
BEGIN
  SELECT RAISE(ABORT, 'B10: issuer code never changes');
END;

CREATE TRIGGER tr_issuer_company_bd_in_use
BEFORE DELETE ON issuer_company FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_instrument b WHERE b.issuer_company_id = OLD.id)
BEGIN
  SELECT RAISE(ABORT, 'CRUD: a company with a bond is not deleted');
END;

CREATE TRIGGER tr_bond_instrument_bd_in_use
BEFORE DELETE ON bond_instrument FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = OLD.id)
BEGIN
  SELECT RAISE(ABORT, 'CRUD: a bond on the Watchlist or in the Portfolio is not deleted');
END;

CREATE TRIGGER tr_goal_bd_never
BEFORE DELETE ON goal FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'CRUD: goal rows are never deleted');
END;

CREATE TRIGGER tr_data_source_bd_never
BEFORE DELETE ON data_source FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'CRUD: data_source rows are never deleted');
END;

-- 3. B1 + B15: one BOUGHT bond per company (issuer code OR normalised name); while nothing is bought, the Watchlist takes the same ISIN once per broker (CR-016); 'active' is defined ONCE in v_bond_position (P4_views.sql)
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

CREATE TRIGGER tr_bond_position_bu_b1_same_broker
BEFORE UPDATE OF broker_name ON bond_position FOR EACH ROW WHEN NEW.broker_name IS NOT OLD.broker_name AND EXISTS (
  SELECT 1 FROM v_bond_position v
  WHERE v.bond_position_id <> NEW.id AND v.bond_instrument_id = NEW.bond_instrument_id AND v.is_active
    AND v.broker_key = NEW.broker_key)
BEGIN
  SELECT RAISE(ABORT, 'B1: DBC-01 this ISIN is already on the Watchlist at the same broker');
END;

CREATE TRIGGER tr_issuer_company_au_b1_rename
AFTER UPDATE OF company_name ON issuer_company FOR EACH ROW WHEN NEW.normalised_name <> ''
  AND NEW.normalised_name IS NOT OLD.normalised_name
  AND EXISTS (SELECT 1 FROM v_bond_position v WHERE v.is_active AND v.issuer_company_id = NEW.id)
  AND EXISTS (SELECT 1 FROM v_bond_position v WHERE v.is_active AND v.issuer_company_id <> NEW.id AND v.normalised_name = NEW.normalised_name)
BEGIN
  SELECT RAISE(ABORT, 'B1: DBC-03 this name belongs to another company that already has an active ISIN');
END;

-- 4. B7 on bond_position: identity never changes; goal and limit override are filled once; the rest can change until the Move (FEAT-242)
CREATE TRIGGER tr_bond_position_bu_b7_fill_once
BEFORE UPDATE ON bond_position FOR EACH ROW WHEN NEW.id IS NOT OLD.id OR NEW.bond_instrument_id IS NOT OLD.bond_instrument_id OR NEW.saved_at IS NOT OLD.saved_at OR (OLD.goal_id IS NOT NULL AND NEW.goal_id IS NOT OLD.goal_id) OR (OLD.limit_override_minor IS NOT NULL AND NEW.limit_override_minor IS NOT OLD.limit_override_minor) OR (OLD.limit_override_acknowledged_at IS NOT NULL AND NEW.limit_override_acknowledged_at IS NOT OLD.limit_override_acknowledged_at) OR (EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = OLD.id) AND ((OLD.planned_amount_minor IS NOT NULL AND NEW.planned_amount_minor IS NOT OLD.planned_amount_minor) OR (OLD.planned_quantity IS NOT NULL AND NEW.planned_quantity IS NOT OLD.planned_quantity) OR (OLD.broker_name IS NOT NULL AND NEW.broker_name IS NOT OLD.broker_name) OR (OLD.offered_yield_percent IS NOT NULL AND NEW.offered_yield_percent IS NOT OLD.offered_yield_percent) OR (OLD.source_note IS NOT NULL AND NEW.source_note IS NOT OLD.source_note) OR NEW.own_values IS NOT OLD.own_values))
BEGIN
  SELECT RAISE(ABORT, 'B7: DBC-24 entered values can change while the bond is watched; from the Move on an empty field may be filled once');
END;

-- 5. B4: Move is one-way — holding only from an unmoved watchlist entry; moved_at set automatically, write-once
CREATE TRIGGER tr_watchlist_entry_bi_b4_unmoved
BEFORE INSERT ON watchlist_entry FOR EACH ROW WHEN NEW.moved_at IS NOT NULL
BEGIN
  SELECT RAISE(ABORT, 'B4: a new watchlist entry cannot start as moved');
END;

CREATE TRIGGER tr_watchlist_entry_bu_b4_moved_once
BEFORE UPDATE ON watchlist_entry FOR EACH ROW WHEN NEW.bond_position_id IS NOT OLD.bond_position_id OR (OLD.moved_at IS NOT NULL AND NEW.moved_at IS NOT OLD.moved_at) OR (NEW.moved_at IS NOT NULL AND NOT EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = NEW.bond_position_id))
BEGIN
  SELECT RAISE(ABORT, 'B4: moved_at is set once, only by a Move');
END;

CREATE TRIGGER tr_holding_bi_b4_from_watchlist
BEFORE INSERT ON holding FOR EACH ROW WHEN NOT EXISTS (SELECT 1 FROM watchlist_entry w WHERE w.bond_position_id = NEW.bond_position_id AND w.moved_at IS NULL)
BEGIN
  SELECT RAISE(ABORT, 'B4: only an unmoved watchlist entry can be moved to the portfolio');
END;

CREATE TRIGGER tr_holding_ai_b4_set_moved
AFTER INSERT ON holding FOR EACH ROW
BEGIN
  UPDATE watchlist_entry SET moved_at = CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER) WHERE bond_position_id = NEW.bond_position_id;
END;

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

-- 6. B2: company limit at Move (override for this position only, else default) + fixed buffer
CREATE TRIGGER tr_holding_bi_b2_company_limit
BEFORE INSERT ON holding FOR EACH ROW WHEN
  (SELECT count(*) FROM app_settings) = 0
  OR NEW.invested_minor > (SELECT COALESCE(p.limit_override_minor, s.company_limit_minor) + s.company_limit_buffer_minor
                           FROM bond_position p, app_settings s WHERE p.id = NEW.bond_position_id)
BEGIN
  SELECT RAISE(ABORT, 'B2: DBC-06 invested amount is above the company limit; acknowledge an override for this company first');
END;

-- 7. B5 holding permanent; B7 holding fill-once
CREATE TRIGGER tr_holding_bd_b5_permanent
BEFORE DELETE ON holding FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'B5: DBC-23 a holding can never be deleted');
END;

CREATE TRIGGER tr_holding_bu_b7_fill_once
BEFORE UPDATE ON holding FOR EACH ROW WHEN NEW.bond_position_id IS NOT OLD.bond_position_id OR NEW.purchase_on IS NOT OLD.purchase_on OR NEW.quantity IS NOT OLD.quantity OR NEW.invested_minor IS NOT OLD.invested_minor OR (OLD.broker_ref IS NOT NULL AND NEW.broker_ref IS NOT OLD.broker_ref) OR (OLD.credit_day IS NOT NULL AND NEW.credit_day IS NOT OLD.credit_day)
BEGIN
  SELECT RAISE(ABORT, 'B7: DBC-24 purchase details never change');
END;

-- 8. B6: Remove — a moved watchlist entry (and the log of a held position) can never be deleted
CREATE TRIGGER tr_watchlist_entry_bd_b6
BEFORE DELETE ON watchlist_entry FOR EACH ROW WHEN OLD.moved_at IS NOT NULL
BEGIN
  SELECT RAISE(ABORT, 'B6: a moved entry belongs to a holding and cannot be removed');
END;

-- 9. B11 history append-only; B12 raw snapshots never edited
CREATE TRIGGER tr_instrument_change_bu_b11
BEFORE UPDATE ON instrument_change FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'B11: history is append-only');
END;

CREATE TRIGGER tr_instrument_change_bd_b11
BEFORE DELETE ON instrument_change FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = OLD.bond_instrument_id)
BEGIN
  SELECT RAISE(ABORT, 'B11: the history of a bond on the Watchlist or in the Portfolio is not deleted');
END;

CREATE TRIGGER tr_instrument_rating_bu_b11
BEFORE UPDATE ON instrument_rating FOR EACH ROW WHEN NEW.last_seen_at < OLD.last_seen_at
  OR (NEW.id, NEW.bond_instrument_id, NEW.data_source_id, NEW.rating_agency, NEW.agency_name, NEW.statement_kind, NEW.grade, NEW.sent_grade, NEW.outlook, NEW.rating_action, NEW.rating_watch, NEW.rated_on, NEW.first_seen_at)
  IS NOT (OLD.id, OLD.bond_instrument_id, OLD.data_source_id, OLD.rating_agency, OLD.agency_name, OLD.statement_kind, OLD.grade, OLD.sent_grade, OLD.outlook, OLD.rating_action, OLD.rating_watch, OLD.rated_on, OLD.first_seen_at)
BEGIN
  SELECT RAISE(ABORT, 'B11: only last_seen_at moves, and only upwards');
END;

CREATE TRIGGER tr_instrument_rating_bd_b11
BEFORE DELETE ON instrument_rating FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = OLD.bond_instrument_id)
BEGIN
  SELECT RAISE(ABORT, 'B11: a rating sentence of a bond on the Watchlist or in the Portfolio is not deleted');
END;

CREATE TRIGGER tr_change_log_bu_b11
BEFORE UPDATE ON change_log FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'B11: history is append-only');
END;

CREATE TRIGGER tr_change_log_bd_b11
BEFORE DELETE ON change_log FOR EACH ROW WHEN EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = OLD.bond_position_id)
BEGIN
  SELECT RAISE(ABORT, 'B11: the log of a held position is never deleted (only Remove of a watching entry, B6)');
END;

CREATE TRIGGER tr_source_snapshot_bu_b12
BEFORE UPDATE ON source_snapshot FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'B12: raw scraped data is never edited');
END;

-- 10. B7/B8 payments: identity fixed; type and not-for-me change only until recorded; recorded fields fill-once
CREATE TRIGGER tr_monthly_payment_bu_b7_fill_once
BEFORE UPDATE ON monthly_payment FOR EACH ROW WHEN NEW.id IS NOT OLD.id OR NEW.holding_id IS NOT OLD.holding_id OR NEW.payout_month IS NOT OLD.payout_month OR NEW.cycle_number IS NOT OLD.cycle_number OR (OLD.recorded_at IS NOT NULL AND NEW.payment_type IS NOT OLD.payment_type) OR (OLD.recorded_at IS NOT NULL AND NEW.is_not_for_me IS NOT OLD.is_not_for_me) OR (OLD.received_minor IS NOT NULL AND NEW.received_minor IS NOT OLD.received_minor) OR (OLD.tds_minor IS NOT NULL AND NEW.tds_minor IS NOT OLD.tds_minor) OR (OLD.principal_minor IS NOT NULL AND NEW.principal_minor IS NOT OLD.principal_minor) OR (OLD.credit_on IS NOT NULL AND NEW.credit_on IS NOT OLD.credit_on) OR (OLD.remarks_chip IS NOT NULL AND NEW.remarks_chip IS NOT OLD.remarks_chip) OR (OLD.note IS NOT NULL AND NEW.note IS NOT OLD.note) OR (OLD.exit_on IS NOT NULL AND NEW.exit_on IS NOT OLD.exit_on) OR (OLD.liquidation_proceeds_minor IS NOT NULL AND NEW.liquidation_proceeds_minor IS NOT OLD.liquidation_proceeds_minor) OR (OLD.exit_reason_chip IS NOT NULL AND NEW.exit_reason_chip IS NOT OLD.exit_reason_chip) OR (OLD.exit_remark IS NOT NULL AND NEW.exit_remark IS NOT OLD.exit_remark) OR (OLD.recorded_at IS NOT NULL AND NEW.recorded_at IS NOT OLD.recorded_at)
BEGIN
  SELECT RAISE(ABORT, 'B7: DBC-25 a recorded payment never changes');
END;

-- 11. B16: only unrecorded rows after a RECORDED early exit may be deleted
CREATE TRIGGER tr_monthly_payment_bd_b16
BEFORE DELETE ON monthly_payment FOR EACH ROW WHEN OLD.recorded_at IS NOT NULL
  OR NOT EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = OLD.holding_id AND e.payment_type = 'earlyExit'
                 AND e.recorded_at IS NOT NULL AND e.payout_month < OLD.payout_month)
BEGIN
  SELECT RAISE(ABORT, 'B16: DBC-38 only unpaid months after a recorded early exit can be removed');
END;

-- 11a. B17 (CR-011, CR-080): nothing is recorded for a month after a recorded final exit, and a holding has at most one recorded final exit; an early exit ends with the month of its exit day, whatever month it is stored in (the service checks the exact day)
CREATE TRIGGER tr_monthly_payment_bi_b17
BEFORE INSERT ON monthly_payment FOR EACH ROW WHEN NEW.recorded_at IS NOT NULL AND EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = NEW.holding_id AND e.id IS NOT NEW.id AND e.recorded_at IS NOT NULL AND e.payment_type IN ('maturityRedemption', 'earlyExit') AND (CASE e.payment_type WHEN 'earlyExit' THEN substr(e.exit_on, 1, 7) ELSE e.payout_month END < NEW.payout_month OR NEW.payment_type IN ('maturityRedemption', 'earlyExit')))
BEGIN
  SELECT RAISE(ABORT, 'B17: DBC-37 nothing is recorded after a recorded final exit');
END;

CREATE TRIGGER tr_monthly_payment_bu_b17
BEFORE UPDATE OF recorded_at ON monthly_payment FOR EACH ROW WHEN OLD.recorded_at IS NULL AND NEW.recorded_at IS NOT NULL AND EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = NEW.holding_id AND e.id IS NOT NEW.id AND e.recorded_at IS NOT NULL AND e.payment_type IN ('maturityRedemption', 'earlyExit') AND (CASE e.payment_type WHEN 'earlyExit' THEN substr(e.exit_on, 1, 7) ELSE e.payout_month END < NEW.payout_month OR NEW.payment_type IN ('maturityRedemption', 'earlyExit')))
BEGIN
  SELECT RAISE(ABORT, 'B17: DBC-37 nothing is recorded after a recorded final exit');
END;

-- 11b. DBC-30: alert severity and raised time are a historical event, never rewritten
CREATE TRIGGER tr_alert_bu_dbc30_history
BEFORE UPDATE OF severity, raised_at, alert_type ON alert FOR EACH ROW WHEN NEW.severity IS NOT OLD.severity OR NEW.raised_at IS NOT OLD.raised_at OR NEW.alert_type IS NOT OLD.alert_type
BEGIN
  SELECT RAISE(ABORT, 'DBC-30: alert type, severity and raised time never change');
END;

-- 12. Single-row tables
CREATE TRIGGER tr_app_settings_bi_single_row
BEFORE INSERT ON app_settings FOR EACH ROW WHEN (SELECT count(*) FROM app_settings) > 0
BEGIN
  SELECT RAISE(ABORT, 'ONE: app_settings holds exactly one row');
END;

CREATE TRIGGER tr_app_settings_bd_single_row
BEFORE DELETE ON app_settings FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'ONE: app_settings row is never deleted');
END;

CREATE TRIGGER tr_update_check_bi_single_row
BEFORE INSERT ON update_check FOR EACH ROW WHEN (SELECT count(*) FROM update_check) > 0
BEGIN
  SELECT RAISE(ABORT, 'ONE: update_check holds exactly one row');
END;

CREATE TRIGGER tr_update_check_bd_single_row
BEFORE DELETE ON update_check FOR EACH ROW
BEGIN
  SELECT RAISE(ABORT, 'ONE: update_check row is never deleted');
END;
