import json,sys
P=json.load(open(sys.argv[1]))
NOW="CAST((julianday('now') - 2440587.5) * 86400000 AS INTEGER)"
def R(code,msg): return f"SELECT RAISE(ABORT, '{code}: {msg}');"
out=["-- P2 triggers — DK Bond Tracker physical v0.2.0 (db-claude lane). Design source; moves into the Liquibase changelog at P6.",
     "-- Every RAISE message starts with the rule id (L4 B-number / DBC) so the engine can map it to the friendly error.",""]
def T(name,when,body):
    out.append(f"CREATE TRIGGER {name}\n{when}\nBEGIN\n  {body}\nEND;\n")
changeable=[t['name'] for t in P['tables'] if any(f['name']=='updated_at' for f in t['fields'])]
out.append("-- 1. Technical columns: created_at never changes; every change raises row_version by 1 and refreshes updated_at (optimistic concurrency, ADR-0008)")
for t in changeable:
    T(f"tr_{t}_bu_created_at", f"BEFORE UPDATE OF created_at ON {t} FOR EACH ROW WHEN NEW.created_at IS NOT OLD.created_at", R("TECH","created_at cannot change"))
    T(f"tr_{t}_au_row_version", f"AFTER UPDATE ON {t} FOR EACH ROW WHEN NEW.row_version IS OLD.row_version",
      f"UPDATE {t} SET row_version = OLD.row_version + 1, updated_at = CASE WHEN NEW.updated_at IS OLD.updated_at THEN {NOW} ELSE NEW.updated_at END WHERE rowid = NEW.rowid;")
out.append("-- 2. Reference data: ISIN / issuer code fixed; ISIN chars 4-7 = issuer code (L4 §4); a bond in use, its company, goals and websites are never deleted")
T("tr_bond_instrument_bi_issuer_code","BEFORE INSERT ON bond_instrument FOR EACH ROW WHEN (SELECT issuer_code FROM issuer_company WHERE id = NEW.issuer_company_id) IS NOT substr(NEW.isin, 4, 4)",R("L4-4","ISIN characters 4-7 must equal the issuer code of its company"))
T("tr_bond_instrument_bu_identity","BEFORE UPDATE OF isin, issuer_company_id ON bond_instrument FOR EACH ROW WHEN NEW.isin IS NOT OLD.isin OR NEW.issuer_company_id IS NOT OLD.issuer_company_id",R("B10","ISIN and issuer link never change"))
T("tr_issuer_company_bu_code","BEFORE UPDATE OF issuer_code ON issuer_company FOR EACH ROW WHEN NEW.issuer_code IS NOT OLD.issuer_code",R("B10","issuer code never changes"))
IN_USE=lambda bond: f"WHEN EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = OLD.{bond})"  # Watchlist or Portfolio (DBC-32, CR-041)
T("tr_issuer_company_bd_in_use","BEFORE DELETE ON issuer_company FOR EACH ROW WHEN EXISTS (SELECT 1 FROM bond_instrument b WHERE b.issuer_company_id = OLD.id)",R("CRUD","a company with a bond is not deleted"))
T("tr_bond_instrument_bd_in_use",f"BEFORE DELETE ON bond_instrument FOR EACH ROW {IN_USE('id')}",R("CRUD","a bond on the Watchlist or in the Portfolio is not deleted"))
for t,code in (("goal","CRUD"),("data_source","CRUD")):
    T(f"tr_{t}_bd_never",f"BEFORE DELETE ON {t} FOR EACH ROW",R(code,f"{t} rows are never deleted"))
out.append("-- 3. B1 + B15: one BOUGHT bond per company (issuer code OR normalised name); while nothing is bought, the Watchlist takes the same ISIN once per broker (CR-016); 'active' is defined ONCE in v_bond_position (P4_views.sql)")
BROKER=lambda a: f"{a}.broker_key"  # Zerodha, Kite and Zerodha-Kite are one broker (FE-D-19)
T("tr_bond_position_bi_b1_one_active",f"""BEFORE INSERT ON bond_position FOR EACH ROW WHEN EXISTS (
  SELECT 1
  FROM v_bond_position v,
       bond_instrument nb JOIN issuer_company nc ON nc.id = nb.issuer_company_id
  WHERE nb.id = NEW.bond_instrument_id
    AND v.is_active
    AND (v.issuer_company_id = nc.id OR (v.normalised_name <> '' AND v.normalised_name = nc.normalised_name))
    AND NOT (v.watch_state = 'watching' AND v.bond_instrument_id = NEW.bond_instrument_id
             AND {BROKER('v')} <> {BROKER('NEW')}))""",
  R("B1","DBC-01 this company already has a bought bond, another watched ISIN, or this ISIN at the same broker"))
T("tr_bond_position_bu_b1_same_broker",f"""BEFORE UPDATE OF broker_name ON bond_position FOR EACH ROW WHEN NEW.broker_name IS NOT OLD.broker_name AND EXISTS (
  SELECT 1 FROM v_bond_position v
  WHERE v.bond_position_id <> NEW.id AND v.bond_instrument_id = NEW.bond_instrument_id AND v.is_active
    AND {BROKER('v')} = {BROKER('NEW')})""",
  R("B1","DBC-01 this ISIN is already on the Watchlist at the same broker"))
T("tr_issuer_company_au_b1_rename","""AFTER UPDATE OF company_name ON issuer_company FOR EACH ROW WHEN NEW.normalised_name <> ''
  AND NEW.normalised_name IS NOT OLD.normalised_name
  AND EXISTS (SELECT 1 FROM v_bond_position v WHERE v.is_active AND v.issuer_company_id = NEW.id)
  AND EXISTS (SELECT 1 FROM v_bond_position v WHERE v.is_active AND v.issuer_company_id <> NEW.id AND v.normalised_name = NEW.normalised_name)""",
  R("B1","DBC-03 this name belongs to another company that already has an active ISIN"))
out.append("-- 4. B7 on bond_position: identity never changes; goal and limit override are filled once; the rest can change until the Move (FEAT-242)")
once=lambda cols: [f"(OLD.{c} IS NOT NULL AND NEW.{c} IS NOT OLD.{c})" for c in cols]
held=" OR ".join(once(["planned_amount_minor","planned_quantity","broker_name","offered_yield_percent","source_note"])+["NEW.own_values IS NOT OLD.own_values"])
cond=" OR ".join([f"NEW.{c} IS NOT OLD.{c}" for c in ("id","bond_instrument_id","saved_at")]+once(["goal_id","limit_override_minor","limit_override_acknowledged_at"])
                 +[f"(EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = OLD.id) AND ({held}))"])
T("tr_bond_position_bu_b7_fill_once",f"BEFORE UPDATE ON bond_position FOR EACH ROW WHEN {cond}",R("B7","DBC-24 entered values can change while the bond is watched; from the Move on an empty field may be filled once"))
out.append("-- 5. B4: Move is one-way — holding only from an unmoved watchlist entry; moved_at set automatically, write-once")
T("tr_watchlist_entry_bi_b4_unmoved","BEFORE INSERT ON watchlist_entry FOR EACH ROW WHEN NEW.moved_at IS NOT NULL",R("B4","a new watchlist entry cannot start as moved"))
T("tr_watchlist_entry_bu_b4_moved_once","BEFORE UPDATE ON watchlist_entry FOR EACH ROW WHEN NEW.bond_position_id IS NOT OLD.bond_position_id OR (OLD.moved_at IS NOT NULL AND NEW.moved_at IS NOT OLD.moved_at) OR (NEW.moved_at IS NOT NULL AND NOT EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = NEW.bond_position_id))",R("B4","moved_at is set once, only by a Move"))
T("tr_holding_bi_b4_from_watchlist","BEFORE INSERT ON holding FOR EACH ROW WHEN NOT EXISTS (SELECT 1 FROM watchlist_entry w WHERE w.bond_position_id = NEW.bond_position_id AND w.moved_at IS NULL)",R("B4","only an unmoved watchlist entry can be moved to the portfolio"))
T("tr_holding_ai_b4_set_moved","AFTER INSERT ON holding FOR EACH ROW",f"UPDATE watchlist_entry SET moved_at = {NOW} WHERE bond_position_id = NEW.bond_position_id;")
OTHER="""SELECT v.bond_position_id FROM v_bond_position v
    WHERE v.bond_position_id <> NEW.bond_position_id AND v.watch_state = 'watching' AND v.is_active
      AND v.bond_instrument_id = (SELECT p.bond_instrument_id FROM bond_position p WHERE p.id = NEW.bond_position_id)"""
T("tr_holding_ai_b18_drop_other_brokers","AFTER INSERT ON holding FOR EACH ROW",f"""DELETE FROM change_log WHERE bond_position_id IN (
    {OTHER});
  DELETE FROM watchlist_entry WHERE bond_position_id IN (
    {OTHER});
  DELETE FROM bond_position WHERE bond_instrument_id = (SELECT p.bond_instrument_id FROM bond_position p WHERE p.id = NEW.bond_position_id)
    AND id <> NEW.bond_position_id
    AND NOT EXISTS (SELECT 1 FROM watchlist_entry w WHERE w.bond_position_id = bond_position.id)
    AND NOT EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = bond_position.id);""")
out.append("-- 6. B2: company limit at Move (override for this position only, else default) + fixed buffer")
T("tr_holding_bi_b2_company_limit","""BEFORE INSERT ON holding FOR EACH ROW WHEN
  (SELECT count(*) FROM app_settings) = 0
  OR NEW.invested_minor > (SELECT COALESCE(p.limit_override_minor, s.company_limit_minor) + s.company_limit_buffer_minor
                           FROM bond_position p, app_settings s WHERE p.id = NEW.bond_position_id)""",
  R("B2","DBC-06 invested amount is above the company limit; acknowledge an override for this company first"))
out.append("-- 7. B5 holding permanent; B7 holding fill-once")
T("tr_holding_bd_b5_permanent","BEFORE DELETE ON holding FOR EACH ROW",R("B5","DBC-23 a holding can never be deleted"))
hc=" OR ".join(["NEW.bond_position_id IS NOT OLD.bond_position_id","NEW.purchase_on IS NOT OLD.purchase_on","NEW.quantity IS NOT OLD.quantity","NEW.invested_minor IS NOT OLD.invested_minor","(OLD.broker_ref IS NOT NULL AND NEW.broker_ref IS NOT OLD.broker_ref)","(OLD.credit_day IS NOT NULL AND NEW.credit_day IS NOT OLD.credit_day)"])
T("tr_holding_bu_b7_fill_once",f"BEFORE UPDATE ON holding FOR EACH ROW WHEN {hc}",R("B7","DBC-24 purchase details never change"))
out.append("-- 8. B6: Remove — a moved watchlist entry (and the log of a held position) can never be deleted")
T("tr_watchlist_entry_bd_b6","BEFORE DELETE ON watchlist_entry FOR EACH ROW WHEN OLD.moved_at IS NOT NULL",R("B6","a moved entry belongs to a holding and cannot be removed"))
out.append("-- 9. B11 history append-only; B12 raw snapshots never edited")
T("tr_instrument_change_bu_b11","BEFORE UPDATE ON instrument_change FOR EACH ROW",R("B11","history is append-only"))
T("tr_instrument_change_bd_b11",f"BEFORE DELETE ON instrument_change FOR EACH ROW {IN_USE('bond_instrument_id')}",R("B11","the history of a bond on the Watchlist or in the Portfolio is not deleted"))
SENTENCE=[f['name'] for t in P['tables'] if t['name']=='instrument_rating' for f in t['fields'] if f['name']!='last_seen_at']
same=lambda row: "("+", ".join(f"{row}.{c}" for c in SENTENCE)+")"
T("tr_instrument_rating_bu_b11",f"""BEFORE UPDATE ON instrument_rating FOR EACH ROW WHEN NEW.last_seen_at < OLD.last_seen_at
  OR {same('NEW')}
  IS NOT {same('OLD')}""",R("B11","only last_seen_at moves, and only upwards"))
T("tr_instrument_rating_bd_b11",f"BEFORE DELETE ON instrument_rating FOR EACH ROW {IN_USE('bond_instrument_id')}",R("B11","a rating sentence of a bond on the Watchlist or in the Portfolio is not deleted"))
T("tr_change_log_bu_b11","BEFORE UPDATE ON change_log FOR EACH ROW",R("B11","history is append-only"))
T("tr_change_log_bd_b11","BEFORE DELETE ON change_log FOR EACH ROW WHEN EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = OLD.bond_position_id)",R("B11","the log of a held position is never deleted (only Remove of a watching entry, B6)"))
T("tr_source_snapshot_bu_b12","BEFORE UPDATE ON source_snapshot FOR EACH ROW",R("B12","raw scraped data is never edited"))
out.append("-- 10. B7/B8 payments: identity fixed; type and not-for-me change only until recorded; recorded fields fill-once")
rf=["received_minor","tds_minor","principal_minor","credit_on","remarks_chip","note","exit_on","liquidation_proceeds_minor","exit_reason_chip","exit_remark","recorded_at"]
pc=" OR ".join(["NEW.id IS NOT OLD.id","NEW.holding_id IS NOT OLD.holding_id","NEW.payout_month IS NOT OLD.payout_month","NEW.cycle_number IS NOT OLD.cycle_number","(OLD.recorded_at IS NOT NULL AND NEW.payment_type IS NOT OLD.payment_type)","(OLD.recorded_at IS NOT NULL AND NEW.is_not_for_me IS NOT OLD.is_not_for_me)"]+[f"(OLD.{c} IS NOT NULL AND NEW.{c} IS NOT OLD.{c})" for c in rf])
T("tr_monthly_payment_bu_b7_fill_once",f"BEFORE UPDATE ON monthly_payment FOR EACH ROW WHEN {pc}",R("B7","DBC-25 a recorded payment never changes"))
out.append("-- 11. B16: only unrecorded rows after a RECORDED early exit may be deleted")
T("tr_monthly_payment_bd_b16","""BEFORE DELETE ON monthly_payment FOR EACH ROW WHEN OLD.recorded_at IS NOT NULL
  OR NOT EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = OLD.holding_id AND e.payment_type = 'earlyExit'
                 AND e.recorded_at IS NOT NULL AND e.payout_month < OLD.payout_month)""",
  R("B16","DBC-38 only unpaid months after a recorded early exit can be removed"))
out.append("-- 11a. B17 (CR-011, CR-080): nothing is recorded for a month after a recorded final exit, and a holding has at most one recorded final exit; an early exit ends with the month of its exit day, whatever month it is stored in (the service checks the exact day)")
fx="('maturityRedemption', 'earlyExit')"
last="CASE e.payment_type WHEN 'earlyExit' THEN substr(e.exit_on, 1, 7) ELSE e.payout_month END"
b17=(f"EXISTS (SELECT 1 FROM monthly_payment e WHERE e.holding_id = NEW.holding_id AND e.id IS NOT NEW.id AND e.recorded_at IS NOT NULL "
     f"AND e.payment_type IN {fx} AND ({last} < NEW.payout_month OR NEW.payment_type IN {fx}))")
T("tr_monthly_payment_bi_b17",f"BEFORE INSERT ON monthly_payment FOR EACH ROW WHEN NEW.recorded_at IS NOT NULL AND {b17}",R("B17","DBC-37 nothing is recorded after a recorded final exit"))
T("tr_monthly_payment_bu_b17",f"BEFORE UPDATE OF recorded_at ON monthly_payment FOR EACH ROW WHEN OLD.recorded_at IS NULL AND NEW.recorded_at IS NOT NULL AND {b17}",R("B17","DBC-37 nothing is recorded after a recorded final exit"))
out.append("-- 11b. DBC-30: alert severity and raised time are a historical event, never rewritten")
T("tr_alert_bu_dbc30_history","BEFORE UPDATE OF severity, raised_at, alert_type ON alert FOR EACH ROW WHEN NEW.severity IS NOT OLD.severity OR NEW.raised_at IS NOT OLD.raised_at OR NEW.alert_type IS NOT OLD.alert_type",R("DBC-30","alert type, severity and raised time never change"))
out.append("-- 12. Single-row tables")
for t in ("app_settings","update_check"):
    T(f"tr_{t}_bi_single_row",f"BEFORE INSERT ON {t} FOR EACH ROW WHEN (SELECT count(*) FROM {t}) > 0",R("ONE",f"{t} holds exactly one row"))
    T(f"tr_{t}_bd_single_row",f"BEFORE DELETE ON {t} FOR EACH ROW",R("ONE",f"{t} row is never deleted"))
open(sys.argv[2],'w').write("\n".join(out))
print('triggers:',sum(1 for l in out if l.startswith('CREATE TRIGGER')))
