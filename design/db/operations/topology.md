# Topology — bonds.db

```
Flutter UI ──HTTP 127.0.0.1:5000──► Python engine (repository layer) ──sqlite3──► bonds.db (+ -wal, -shm)
                                                                    │                 app-private internal storage
                                                                    └──► Google Drive (owner's account): encrypted backup file
```
- One device, one process writer (NFR-CAP-002), WAL readers.
- No replica, no server, no failover: the database is available whenever the app runs. RPO, RTO and SLO are in `design/db/inputs/inputs_baseline.md` §14.
