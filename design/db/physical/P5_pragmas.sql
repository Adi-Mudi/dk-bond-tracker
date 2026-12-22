-- P5 connection settings — DK Bond Tracker physical (db-claude lane). Design source; the engine and the P6 migration runner use it.
-- Two blocks. The engine runs the ON-CREATE block once, on a brand-new empty bonds.db, BEFORE the first table.
-- It runs the EVERY-CONNECTION block each time it opens the database.

-- @block ON-CREATE
PRAGMA auto_vacuum = INCREMENTAL;     -- must precede the first table; lets the midnight job return freed pages (P5 §5)
PRAGMA application_id = 1145848404;   -- 0x444B4254 = 'DKBT': marks the file as ours; a restore of any other file is refused (P5 §6)

-- @block EVERY-CONNECTION
PRAGMA busy_timeout = 5000;           -- wait up to 5 s instead of failing when the file is briefly locked; FIRST, before anything that needs a lock (P7)
PRAGMA foreign_keys = ON;             -- SQLite default is OFF; every link rule (P1) depends on it
PRAGMA journal_mode = WAL;            -- crash-safe; readers never block the writer
PRAGMA synchronous = NORMAL;          -- safe with WAL (no corruption on power loss; at most the last commit is lost)
PRAGMA secure_delete = ON;            -- deleted content is overwritten, so Remove really leaves no trace (DBC-22, DBC-43)
PRAGMA trusted_schema = OFF;          -- SQLite hardening: schema code may only call harmless built-in functions
