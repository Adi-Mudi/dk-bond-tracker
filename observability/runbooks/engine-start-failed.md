# Runbook: The engine did not start

Owner: the Developer · Version: 0.1.0-dev.2+drill-with-a-taken-port · Last tested: 2026-12-24 on the RMX1801 (port 5000 taken by another program: the error screen after 3 s, "Try again" recovered in 1.2 s; the drill found that the engine did not log the reason, repaired the same day)
Alert: `EngineStartFailed` (alerts/engine.yaml) · Class: page (start-up error screen) · Severity: Sev1

## Meaning
The shell restarted the engine once and it still did not answer getHealth (runtime-detail S10-L3-5.10).

## User impact
The app cannot show or save anything.

## Mitigate first
1. On the phone: tap "Try again" on the start-up error screen once.
2. Force-stop the app and open it again.
3. If it still fails and a release was installed today, the fix is a new release (roll forward) — do not uninstall: uninstalling deletes bonds.db.

## Confirm (checks)
1. pull the logs from the debug-capable build over USB (`adb exec-out run-as <applicationId> tar c files/logs`, errors-detail S9-L5-7.13) and record the file list with sha256 in the incident note.
2. `jq 'select(.event=="startup_failed" or .event=="engine_start_failed" or .event=="db_open_failed")' engine*.jsonl shell*.jsonl` — the reason and the config key named. `startup_failed` with the key `DKBT_PORT` means another program on the phone uses port 5000: restart the phone. `db_open_failed`: go on with `db-open-failed.md`.
3. `jq 'select(.event=="previous_exit")' shell*.jsonl` — did the process crash (native crash, low memory)?

## Fix
Fix the cause in code or config; ship a fixed release through staging (deployment ADR-0001). If a migration failed, the pre-migration copy (HO-DEP-07) is the restore point.

## Escalate / declare
The Developer is the only responder and decides (errors-detail S9-L6-8.7). Declare an incident when the severity is Sev0–Sev2 (observability-design response_2026_12.decisions.severity); write the incident note (docs/operations/incidents/incident-note.md).

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: `jq 'select(.level=="ERROR" or .level=="CRITICAL")' engine*.jsonl shell*.jsonl`
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- runtime-detail S10-L3-5.x (start-up, readiness); errors-detail startup_failed
