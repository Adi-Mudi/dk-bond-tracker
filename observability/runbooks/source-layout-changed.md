# Runbook: A source page may have changed

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `SourceDrift` (alerts/sources.yaml) · Class: page (notifications feed, in the midnight alert) · Severity: Sev3

## Meaning
A source's fills or items fell below its 7-day baseline, or 404 / layout_changed > 3 in a day on a stable path.

## User impact
Some facts may be missing or wrong.

## Mitigate first
1. Facts from that source keep their last good value; no action needed on the phone.

## Confirm (checks)
1. pull the logs from the debug-capable build over USB (`adb exec-out run-as <applicationId> tar c files/logs`, errors-detail S9-L5-7.13) and record the file list with sha256 in the incident note — include the failed source pages folder (debug, ≤ 10 files, ≤ 512 KB each).
2. `jq 'select(.event=="source_drift" or (.event=="fetch_summary" and .itemsRejected > 0))' engine*.jsonl`.

## Fix
Follow `design/backend/integrations/integration-runbook.json` case 2 (layout changed): update the parser with a fixture test, ship the fix (roll forward).

## Escalate / declare
The Developer is the only responder and decides (errors-detail S9-L6-8.7). Declare an incident when the severity is Sev0–Sev2 (observability-design response_2026_12.decisions.severity); write the incident note (docs/operations/incidents/incident-note.md).

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: see Confirm 2
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- design/backend/integrations/integration-runbook.json
