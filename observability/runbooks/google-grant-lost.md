# Runbook: Google access was lost

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `GoogleGrantLost` (alerts/sources.yaml) · Class: state (Settings shows not connected) · Severity: Sev3

## Meaning
Google answered invalid_grant; the grant is lost and app_settings.is_drive_connected = 0 (auth-detail S7-L2-4.2).

## User impact
Feedback mail (and backup, when enabled) waits until the owner reconnects.

## Mitigate first
1. Settings → connect Google again.

## Confirm (checks)
1. Pull the logs from the debug-capable build over USB (`adb exec-out run-as <applicationId> tar c files/logs`, errors-detail S9-L5-7.13) and record the file list with sha256 in the incident note.
2. `jq 'select(.event=="oauth_grant_lost" or .event=="outbox_stale")' engine*.jsonl` — when; how much feedback is waiting.
3. myaccount.google.com → Security → third-party access: was the app revoked on purpose?

## Fix
Nothing to fix if the owner revoked it; if not, follow `design/backend/integrations/integration-runbook.json` case 3 (Google outage or lost grant), and the incident runbook if theft is suspected.

## Escalate / declare
The Developer is the only responder and decides (errors-detail S9-L6-8.7). Declare an incident when the severity is Sev0–Sev2 (observability-design response_2026_12.decisions.severity); write the incident note (docs/operations/incidents/incident-note.md).

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: see Confirm 1
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- design/backend/auth-security/incident-runbook.json; integration-runbook case 3
