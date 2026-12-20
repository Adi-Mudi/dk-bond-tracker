# Runbook: Errors spiking or the error budget burning

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `ErrorBudgetBurn, ErrorSpike, NewErrorFingerprint` (alerts/engine.yaml) · Class: ticket · Severity: Sev2 (budget burn) / Sev3 (spike, new fingerprint)

## Meaning
Critical-path internalError is spending the 0.1 % budget too fast (1 d and 7 d > 2×), or one code spiked, or a new error fingerprint appeared (errors-detail S9-L6-8.2, 8.6).

## User impact
Saves or reads fail for the owner more often than allowed.

## Mitigate first
1. Turn the failing feature off where a switch exists: auto-fetch toggle (Settings), disconnect Google (Settings).
2. If the errors started with a release: ship the fix as the next release (roll forward); while the budget is spent only fixes ship (error-budget-policy.md §2).

## Confirm (checks)
1. pull the logs from the debug-capable build over USB (`adb exec-out run-as <applicationId> tar c files/logs`, errors-detail S9-L5-7.13) and record the file list with sha256 in the incident note.
2. `jq 'select(.event=="internal_error") | [.fingerprint, .operationId, .excType] | @tsv' engine*.jsonl | sort | uniq -c | sort -rn` — top fingerprints.
3. Find one failing request by correlationId: `jq 'select(.requestId=="<id>")' engine*.jsonl shell*.jsonl`.
4. Daily table: `observability/dashboards/daily-summary.md` — when did the rate change; which release.

## Fix
Fix the code; add a test that reproduces the fingerprint; if no registry code fits, raise a change request for a new code (errors-detail S9-L6-8.4).

## Escalate / declare
The Developer is the only responder and decides (errors-detail S9-L6-8.7). Declare an incident when the severity is Sev0–Sev2 (observability-design response_2026_12.decisions.severity); write the incident note (docs/operations/incidents/incident-note.md).

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: see Confirm 2–3
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- error-budget-policy.md; errors-detail S9-L6-8.3 (the back-end runbook this one replaces for the observability side)
