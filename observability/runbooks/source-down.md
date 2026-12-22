# Runbook: A data source is down, blocked or stale

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `FetchRunFailed, SourceBlocked, BreakerOpenIdentity, SourceStale` (alerts/sources.yaml) · Class: page (notifications feed) · Severity: Sev3 (Sev2 if down > 3 days)

## Meaning
A refresh failed, a source blocked the app for 24 h, an identity source breaker stayed open 24 h, or a held bond's facts are older than twice their cache time (integration-detail S8-L6-14.2).

## User impact
Bond facts are getting old; new bonds may not be identified.

## Mitigate first
1. Nothing to undo: the app keeps showing the last good facts with their age.
2. Do not hammer the source: no manual refresh loop (the breaker protects the source).

## Confirm (checks)
1. pull the logs from the debug-capable build over USB (`adb exec-out run-as <applicationId> tar c files/logs`, errors-detail S9-L5-7.13) and record the file list with sha256 in the incident note.
2. `jq 'select(.event=="outbound_call" and (.status == null or .status == 0 or .status >= 400)) | [.source, .host, .status, .attempt, .breaker] | @tsv' engine*.jsonl | sort | uniq -c` — which source, which status (null / 0 = timeout or no connection).
3. Open the source in a browser on the phone: is it down for everyone?

## Fix
Follow `design/backend/integrations/integration-runbook.json` case 1 (a source down or blocked).

## Escalate / declare
The Developer is the only responder and decides (errors-detail S9-L6-8.7). Declare an incident when the severity is Sev0–Sev2 (observability-design response_2026_12.decisions.severity); write the incident note (docs/operations/incidents/incident-note.md). Vendors offer no support contract (integration outline 1.3).

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: see Confirm 2
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- design/backend/integrations/integration-runbook.json
