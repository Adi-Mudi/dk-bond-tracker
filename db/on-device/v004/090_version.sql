--liquibase formatted sql
-- The version this folder brings the file to.

--changeset db-claude:v004-090-001-stmt labels:version splitStatements:false
--comment: CR-045, FEAT-242
PRAGMA user_version = 4;
