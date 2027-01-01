--liquibase formatted sql
-- The version this folder brings the file to.

--changeset db-claude:v008-090-001-stmt labels:version splitStatements:false
--comment: CR-080, ADR-0021, FEAT-033
PRAGMA user_version = 8;
