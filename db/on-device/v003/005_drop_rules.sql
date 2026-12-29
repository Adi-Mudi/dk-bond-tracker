--liquibase formatted sql
-- The table rebuild of 010 needs every trigger and view out of the way; 020 and 030 create them again.

--changeset db-claude:v003-005-001-tr_issuer_company_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_issuer_company_bu_created_at;

--changeset db-claude:v003-005-002-tr_issuer_company_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_issuer_company_au_row_version;

--changeset db-claude:v003-005-003-tr_data_source_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_data_source_bu_created_at;

--changeset db-claude:v003-005-004-tr_data_source_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_data_source_au_row_version;

--changeset db-claude:v003-005-005-tr_bond_instrument_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_instrument_bu_created_at;

--changeset db-claude:v003-005-006-tr_bond_instrument_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_instrument_au_row_version;

--changeset db-claude:v003-005-007-tr_goal_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_goal_bu_created_at;

--changeset db-claude:v003-005-008-tr_goal_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_goal_au_row_version;

--changeset db-claude:v003-005-009-tr_bond_position_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_position_bu_created_at;

--changeset db-claude:v003-005-010-tr_bond_position_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_position_au_row_version;

--changeset db-claude:v003-005-011-tr_watchlist_entry_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_watchlist_entry_bu_created_at;

--changeset db-claude:v003-005-012-tr_watchlist_entry_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_watchlist_entry_au_row_version;

--changeset db-claude:v003-005-013-tr_holding_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_holding_bu_created_at;

--changeset db-claude:v003-005-014-tr_holding_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_holding_au_row_version;

--changeset db-claude:v003-005-015-tr_monthly_payment_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_monthly_payment_bu_created_at;

--changeset db-claude:v003-005-016-tr_monthly_payment_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_monthly_payment_au_row_version;

--changeset db-claude:v003-005-017-tr_alert_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_alert_bu_created_at;

--changeset db-claude:v003-005-018-tr_alert_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_alert_au_row_version;

--changeset db-claude:v003-005-019-tr_fetch_run_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_fetch_run_bu_created_at;

--changeset db-claude:v003-005-020-tr_fetch_run_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_fetch_run_au_row_version;

--changeset db-claude:v003-005-021-tr_job_run_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_job_run_bu_created_at;

--changeset db-claude:v003-005-022-tr_job_run_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_job_run_au_row_version;

--changeset db-claude:v003-005-023-tr_app_settings_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_app_settings_bu_created_at;

--changeset db-claude:v003-005-024-tr_app_settings_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_app_settings_au_row_version;

--changeset db-claude:v003-005-025-tr_feedback_outbox_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_feedback_outbox_bu_created_at;

--changeset db-claude:v003-005-026-tr_feedback_outbox_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_feedback_outbox_au_row_version;

--changeset db-claude:v003-005-027-tr_update_check_bu_created_at labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_update_check_bu_created_at;

--changeset db-claude:v003-005-028-tr_update_check_au_row_version labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_update_check_au_row_version;

--changeset db-claude:v003-005-029-tr_bond_instrument_bi_issuer_code labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_instrument_bi_issuer_code;

--changeset db-claude:v003-005-030-tr_bond_instrument_bu_identity labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_instrument_bu_identity;

--changeset db-claude:v003-005-031-tr_issuer_company_bu_code labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_issuer_company_bu_code;

--changeset db-claude:v003-005-032-tr_issuer_company_bd_never labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_issuer_company_bd_never;

--changeset db-claude:v003-005-033-tr_bond_instrument_bd_never labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_instrument_bd_never;

--changeset db-claude:v003-005-034-tr_goal_bd_never labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_goal_bd_never;

--changeset db-claude:v003-005-035-tr_data_source_bd_never labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_data_source_bd_never;

--changeset db-claude:v003-005-036-tr_bond_position_bi_b1_one_active labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_position_bi_b1_one_active;

--changeset db-claude:v003-005-037-tr_bond_position_bu_b1_same_broker labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_position_bu_b1_same_broker;

--changeset db-claude:v003-005-038-tr_issuer_company_au_b1_rename labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_issuer_company_au_b1_rename;

--changeset db-claude:v003-005-039-tr_bond_position_bu_b7_fill_once labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_bond_position_bu_b7_fill_once;

--changeset db-claude:v003-005-040-tr_watchlist_entry_bi_b4_unmoved labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_watchlist_entry_bi_b4_unmoved;

--changeset db-claude:v003-005-041-tr_watchlist_entry_bu_b4_moved_once labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_watchlist_entry_bu_b4_moved_once;

--changeset db-claude:v003-005-042-tr_holding_bi_b4_from_watchlist labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_holding_bi_b4_from_watchlist;

--changeset db-claude:v003-005-043-tr_holding_ai_b4_set_moved labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_holding_ai_b4_set_moved;

--changeset db-claude:v003-005-044-tr_holding_ai_b18_drop_other_brokers labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_holding_ai_b18_drop_other_brokers;

--changeset db-claude:v003-005-045-tr_holding_bi_b2_company_limit labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_holding_bi_b2_company_limit;

--changeset db-claude:v003-005-046-tr_holding_bd_b5_permanent labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_holding_bd_b5_permanent;

--changeset db-claude:v003-005-047-tr_holding_bu_b7_fill_once labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_holding_bu_b7_fill_once;

--changeset db-claude:v003-005-048-tr_watchlist_entry_bd_b6 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_watchlist_entry_bd_b6;

--changeset db-claude:v003-005-049-tr_instrument_change_bu_b11 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_instrument_change_bu_b11;

--changeset db-claude:v003-005-050-tr_instrument_change_bd_b11 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_instrument_change_bd_b11;

--changeset db-claude:v003-005-051-tr_change_log_bu_b11 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_change_log_bu_b11;

--changeset db-claude:v003-005-052-tr_change_log_bd_b11 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_change_log_bd_b11;

--changeset db-claude:v003-005-053-tr_source_snapshot_bu_b12 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_source_snapshot_bu_b12;

--changeset db-claude:v003-005-054-tr_monthly_payment_bu_b7_fill_once labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_monthly_payment_bu_b7_fill_once;

--changeset db-claude:v003-005-055-tr_monthly_payment_bd_b16 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_monthly_payment_bd_b16;

--changeset db-claude:v003-005-056-tr_monthly_payment_bi_b17 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_monthly_payment_bi_b17;

--changeset db-claude:v003-005-057-tr_monthly_payment_bu_b17 labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_monthly_payment_bu_b17;

--changeset db-claude:v003-005-058-tr_alert_bu_dbc30_history labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_alert_bu_dbc30_history;

--changeset db-claude:v003-005-059-tr_app_settings_bi_single_row labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_app_settings_bi_single_row;

--changeset db-claude:v003-005-060-tr_app_settings_bd_single_row labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_app_settings_bd_single_row;

--changeset db-claude:v003-005-061-tr_update_check_bi_single_row labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_update_check_bi_single_row;

--changeset db-claude:v003-005-062-tr_update_check_bd_single_row labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP TRIGGER tr_update_check_bd_single_row;

--changeset db-claude:v003-005-063-v_payment labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP VIEW v_payment;

--changeset db-claude:v003-005-064-v_bond_position labels:schema splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
DROP VIEW v_bond_position;
