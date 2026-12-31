--liquibase formatted sql
-- The version this folder brings the file to.

--changeset db-claude:v006-090-001-stmt labels:version splitStatements:false
--comment: CR-047, FEAT-118
PRAGMA user_version = 6;
