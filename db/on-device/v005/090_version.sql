--liquibase formatted sql
-- The version this folder brings the file to.

--changeset db-claude:v005-090-001-stmt labels:version splitStatements:false
--comment: CR-046, FEAT-047
PRAGMA user_version = 5;
