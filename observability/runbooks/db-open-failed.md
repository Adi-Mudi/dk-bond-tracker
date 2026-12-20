# Runbook: The database could not be opened

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `DbOpenFailed` (alerts/engine.yaml) · Class: page (start-up error screen) · Severity: Sev1 (Sev0 if committed data is lost)

## Meaning
The engine could not open bonds.db at start (db_open_failed).

## User impact
No data can be read or saved. Committed data must not be touched.

## Mitigate first
1. Do not uninstall and do not clear app data (both delete bonds.db).
2. Free phone storage if it is full, then restart the app once.
3. If it still fails: stop using the app until the Developer has a copy of the files.

## Confirm (checks)
1. pull the logs from the debug-capable build over USB (`adb exec-out run-as <applicationId> tar c files/logs`, errors-detail S9-L5-7.13) and record the file list with sha256 in the incident note — here use `adb exec-out run-as <applicationId> tar c files/logs files/bonds.db files/bonds.db-wal files/bonds.db-shm` so the database files come too, each with sha256.
2. `jq 'select(.event=="db_open_failed")' engine*.jsonl` — excType (and the masked message) tells the cause: locked, corrupt, schema newer than the app, disk full.
3. On the copy: `sqlite3 bonds.db "PRAGMA integrity_check; PRAGMA user_version;"`.

## Fix
Schema newer than the app → install the release that matches it (roll forward). Corruption → restore from the pre-migration copy (HO-DEP-07) or the last backup (Drive backup: install again and restore, once the flag DRIVE_BACKUP is on) and write a postmortem (Sev0 if rows were lost).

## Escalate / declare
The Developer is the only responder and decides (errors-detail S9-L6-8.7). Declare an incident when the severity is Sev0–Sev2 (observability-design response_2026_12.decisions.severity); write the incident note (docs/operations/incidents/incident-note.md). Data loss is Sev0: same day.

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: `jq 'select(.event=="db_open_failed" or .event=="startup_failed" or .event=="migration_applied")' engine*.jsonl`
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- NFR-REL-001 / 006; database design (db/on-device)
