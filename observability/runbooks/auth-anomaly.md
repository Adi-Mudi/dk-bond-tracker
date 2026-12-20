# Runbook: Repeated failed engine authentication

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `AuthAnomaly` (alerts/engine.yaml) · Class: ticket (security) · Severity: Sev2 — security incident path

## Meaning
More than 20 auth_failed in 10 minutes, or ≥ 3 oauth_callback_rejected in 10 minutes (auth-detail S7-L5-7.10).

## User impact
Another app on the phone may be probing the engine on 127.0.0.1:5000, or the nonce may be exposed.

## Mitigate first
1. Preserve evidence first: pull the logs from the debug-capable build over USB (`adb exec-out run-as <applicationId> tar c files/logs`, errors-detail S9-L5-7.13) and record the file list with sha256 in the incident note before restarting anything (a restart rotates the nonce and the 7-day rotation deletes old lines).
2. Then force-stop the app: a new start makes a new nonce (loopback nonce case of the incident runbook).

## Confirm (checks)
1. `jq 'select(.event=="auth_failed" or .event=="auth_anomaly" or .event=="oauth_callback_rejected")' engine*.jsonl` — times and counts.
2. List apps installed or updated near the first failure (Settings → Apps).

## Fix
Follow `design/backend/auth-security/incident-runbook.json` (case "Loopback nonce suspected exposed" or "Google token suspected stolen").

## Escalate / declare
Security incident path: the Developer as security reviewer; evidence kept with sha256 and chain of custody (errors-detail S9-L5-7.13); if personal data of anyone other than the owner were involved, the breach decision rule applies (response_2026_12.decisions.regulatory).

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: see Confirm 1
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- design/backend/auth-security/incident-runbook.json; security design SEC-10
