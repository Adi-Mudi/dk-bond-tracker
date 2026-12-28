--liquibase formatted sql
-- The order the owner chose for the Watchlist, and whether a website calls the bond a deep discount bond.

--changeset db-claude:v004-010-001-app_settings labels:schema splitStatements:false
--comment: CR-045, FEAT-242
ALTER TABLE app_settings ADD COLUMN watchlist_sort TEXT NOT NULL DEFAULT 'monthsLeft'
    CONSTRAINT ck_app_settings_watchlist_sort CHECK (watchlist_sort IN ('monthsLeft', 'expectedYield', 'company'));

--changeset db-claude:v004-010-002-bond_instrument labels:schema splitStatements:false
--comment: CR-045, FEAT-242
ALTER TABLE bond_instrument ADD COLUMN is_deep_discount INTEGER
    CONSTRAINT ck_bond_instrument_is_deep_discount CHECK (is_deep_discount IN (0, 1));

--changeset db-claude:v004-010-003-source_snapshot labels:schema splitStatements:false
--comment: CR-045, FEAT-242
ALTER TABLE source_snapshot ADD COLUMN is_deep_discount INTEGER
    CONSTRAINT ck_source_snapshot_is_deep_discount CHECK (is_deep_discount IN (0, 1));
