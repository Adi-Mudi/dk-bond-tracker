--liquibase formatted sql
-- The answers of the last writes, so that a repeat of a request saves nothing twice, also after a new start.

--changeset db-claude:v006-010-001-saved_answer labels:schema splitStatements:false
--comment: CR-047, FEAT-118
CREATE TABLE saved_answer (
  idempotency_key TEXT NOT NULL
    CONSTRAINT ck_saved_answer_idempotency_key CHECK (length(idempotency_key) = 36),
  request_digest TEXT NOT NULL
    CONSTRAINT ck_saved_answer_request_digest CHECK (length(request_digest) = 64),
  answer_status INTEGER NOT NULL
    CONSTRAINT ck_saved_answer_answer_status CHECK (answer_status BETWEEN 200 AND 299),
  answer_body TEXT
    CONSTRAINT ck_saved_answer_answer_body CHECK (json_valid(answer_body)),
  version_tag TEXT
    CONSTRAINT ck_saved_answer_version_tag CHECK (length(version_tag) <= 80),
  location TEXT
    CONSTRAINT ck_saved_answer_location CHECK (length(location) <= 80),
  answered_at INTEGER NOT NULL
    CONSTRAINT ck_saved_answer_answered_at CHECK (answered_at > 0),
  CONSTRAINT pk_saved_answer PRIMARY KEY (idempotency_key)
) STRICT;
