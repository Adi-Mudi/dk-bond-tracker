# Runbook: Log lines dropped or the daily summary missing

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `LogDrops, MetricsSummaryMissing` (alerts/engine.yaml) · Class: ticket · Severity: Sev3

## Meaning
The log pipeline dropped lines or could not write them (log.pipeline drops, log_write_failed — HO-OBS-02), or a day on which the app ran has no metrics_summary line.

## User impact
Evidence for an incident may be missing; health for that day is unknown (shown as NO DATA).

## Mitigate first
1. Free phone storage if it is full.
2. Nothing else is urgent: the app itself is not affected.

## Confirm (checks)
1. pull the logs from the debug-capable build over USB (`adb exec-out run-as <applicationId> tar c files/logs`, errors-detail S9-L5-7.13) and record the file list with sha256 in the incident note.
2. `jq 'select(.event=="metrics_summary") | .ts[0:10]' engine*.jsonl` vs `jq 'select(.event=="shell_started") | .ts[0:10]' shell*.jsonl` — the missing days.
3. `jq 'select(.event=="log_dropped" or .event=="job_failed")' engine*.jsonl` — did the midnight job fail?

## Fix
Fix the midnight job or the writer; if drops come from a flood, find the flooding event (the flood guard line shows its count).

## Escalate / declare
The Developer is the only responder and decides (errors-detail S9-L6-8.7). Declare an incident when the severity is Sev0–Sev2 (observability-design response_2026_12.decisions.severity); write the incident note (docs/operations/incidents/incident-note.md).

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: see Confirm 2–3
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- collector.yaml (pipeline), errors-detail S9-L4-6.9
