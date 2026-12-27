--liquibase formatted sql
-- The version this folder brings the file to.

--changeset db-claude:v003-090-001-stmt labels:version splitStatements:false
--comment: CR-030, ADR-0016, FEAT-237, FEAT-240
PRAGMA user_version = 3;
