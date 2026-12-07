-- 0002_alert_bond_id.sql — F-FEATDB-01 / AL-D3 (template — run after developer GO / step 8+)
-- Adds optional bond target to notifications for Advisory Detail "Open bond".
-- NEVER edit 0001_init.sql. This is a NEW changeset.

ALTER TABLE notifications ADD COLUMN bond_id INTEGER REFERENCES bonds(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_notifications_bond ON notifications(bond_id) WHERE bond_id IS NOT NULL;

-- F-FEATDB-05: align bonds.agency -> rating_agency (canonical with bond_master)
-- SQLite 3.25+ supports RENAME COLUMN; if older, recreate table in expand-contract.
ALTER TABLE bonds RENAME COLUMN agency TO rating_agency;
