--liquibase formatted sql
-- When the owner last opened the Details of a bond: a newer change of a website is still new.

--changeset db-claude:v005-010-001-bond_instrument labels:schema splitStatements:false
--comment: CR-046, FEAT-047
ALTER TABLE bond_instrument ADD COLUMN changes_seen_at INTEGER
    CONSTRAINT ck_bond_instrument_changes_seen_at CHECK (changes_seen_at > 0);
