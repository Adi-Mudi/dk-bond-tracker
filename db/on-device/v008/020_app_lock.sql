--liquibase formatted sql
-- A pause of the app lock: when it ends, when the phone was started and how often, so that a changed clock or a restart ends it.

--changeset db-claude:v008-020-001-app_settings labels:schema splitStatements:false
--comment: CR-081, ADR-0022, FEAT-157
ALTER TABLE app_settings ADD COLUMN lock_pause_ends_at INTEGER
    CONSTRAINT ck_app_settings_lock_pause_ends_at CHECK (lock_pause_ends_at > 0);

--changeset db-claude:v008-020-002-app_settings labels:schema splitStatements:false
--comment: CR-081, ADR-0022, FEAT-157
ALTER TABLE app_settings ADD COLUMN lock_pause_boot_at INTEGER
    CONSTRAINT ck_app_settings_lock_pause_boot_at CHECK (lock_pause_boot_at > 0 AND (lock_pause_boot_at IS NULL) = (lock_pause_ends_at IS NULL) AND (lock_pause_ends_at IS NULL OR is_biometric_lock_on = 1));

--changeset db-claude:v008-020-003-app_settings labels:schema splitStatements:false
--comment: CR-081, ADR-0022, FEAT-157
ALTER TABLE app_settings ADD COLUMN lock_pause_boot_number INTEGER
    CONSTRAINT ck_app_settings_lock_pause_boot_number CHECK (lock_pause_boot_number >= 0 AND (lock_pause_boot_number IS NULL) = (lock_pause_ends_at IS NULL));
