--liquibase formatted sql
-- The jobs that were given up, so that a fault is known after a new start and the next tap tries again.

--changeset db-claude:v007-010-001-failed_job labels:schema splitStatements:false
--comment: CR-049, FEAT-047
CREATE TABLE failed_job (
  job_key TEXT NOT NULL
    CONSTRAINT ck_failed_job_job_key CHECK (length(job_key) BETWEEN 10 AND 40),
  job_type TEXT NOT NULL
    CONSTRAINT ck_failed_job_job_type CHECK (job_type IN ('sync', 'readMarketDays')),
  attempt_number INTEGER NOT NULL
    CONSTRAINT ck_failed_job_attempt_number CHECK (attempt_number >= 1),
  error_code TEXT NOT NULL
    CONSTRAINT ck_failed_job_error_code CHECK (error_code IN ('noInternet', 'websites', 'blocked', 'changed', 'timeout', 'tookTooLong', 'internalError')),
  failed_at INTEGER NOT NULL
    CONSTRAINT ck_failed_job_failed_at CHECK (failed_at > 0),
  CONSTRAINT pk_failed_job PRIMARY KEY (job_key)
) STRICT;
