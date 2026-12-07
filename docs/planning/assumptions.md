# Assumptions

Status: living · Owner: PM · 2026-12-07

1. Single-user local-first app; no multi-tenant cloud.
2. HTTP loopback `127.0.0.1:5000` is the Flutter↔Python bridge (IF-P1).
3. SQLite `bonds.db` is the only app database; schema LOCKED (db-schema-v1.0.0 + CHG-0002).
4. Watchlist temporary (N-day midnight purge); portfolio never auto-deleted.
5. Scrape only for ISINs on user list or just searched; TEMP is RAM-only.
6. Auto-fetch Settings UI COMING SOON (not MVP).
7. Born-JSON is SSOT (Rule 17); `.md` here are loaders/summaries unless stated otherwise.
