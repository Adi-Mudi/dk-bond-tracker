--liquibase formatted sql
-- The version this folder brings the file to.

--changeset db-claude:v002-090-001-stmt labels:version splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
PRAGMA user_version = 2;
