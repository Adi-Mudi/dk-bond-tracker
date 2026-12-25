--liquibase formatted sql
-- NSDL India Bond Info is the twelfth website and the first choice, Bond Central the thirteenth and its backup (DS-03).

--changeset db-claude:v002-040-001-indiabondinfo labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
INSERT INTO data_source (id, source_code, source_name, website_url, priority_rank) VALUES ('01JFDKBTSRC000000000000012', 'indiabondinfo', 'NSDL India Bond Info', 'https://www.indiabondinfo.nsdl.com', 1);

--changeset db-claude:v002-040-002-nsdl labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 3 WHERE source_code = 'nsdl';

--changeset db-claude:v002-040-003-rbi labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 12 WHERE source_code = 'rbi';

--changeset db-claude:v002-040-004-nse labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 5 WHERE source_code = 'nse';

--changeset db-claude:v002-040-005-bse labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 6 WHERE source_code = 'bse';

--changeset db-claude:v002-040-006-cdsl labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 4 WHERE source_code = 'cdsl';

--changeset db-claude:v002-040-007-crisil labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 7 WHERE source_code = 'crisil';

--changeset db-claude:v002-040-008-icra labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 9 WHERE source_code = 'icra';

--changeset db-claude:v002-040-009-care labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 10 WHERE source_code = 'care';

--changeset db-claude:v002-040-010-indiaRatings labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 11 WHERE source_code = 'indiaRatings';

--changeset db-claude:v002-040-011-acuite labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 8 WHERE source_code = 'acuite';

--changeset db-claude:v002-040-012-sebi labels:seed splitStatements:false
--comment: CR-024, ADR-0013, FEAT-009
UPDATE data_source SET priority_rank = 13 WHERE source_code = 'sebi';

--changeset db-claude:v002-040-013-bondcentral labels:seed splitStatements:false
--comment: CR-025, ADR-0013, FEAT-009
INSERT INTO data_source (id, source_code, source_name, website_url, priority_rank) VALUES ('01JFDKBTSRC000000000000013', 'bondcentral', 'Bond Central', 'https://bondcentral.in', 2);
