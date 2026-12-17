# Runbook: A staging build missed a device target

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `DevicePassBreach`, `BudgetSpentFreeze` (alerts/release-checks.yaml) · Class: ticket (release check) · Severity: Sev2

## Meaning
The device pass missed an NFR target (PERF-001 / 004, CAP-001 / 003, REL-003) or showed a crash / ANR, or the error budget is spent (BudgetSpentFreeze — then only fixes ship, error-budget-policy.md §2).

## User impact
Promoting the build would make the app slower or less stable than approved.

## Mitigate first
1. Do not promote the staging build (deployment ADR-0001). The installed release stays as it is.

## Confirm (checks)
1. The device-pass record: which target, how far off.
2. Pull the staging device's logs over USB (`adb exec-out run-as <applicationId> tar c files/logs`) and run `jq 'select(.event=="previous_exit")' shell*.jsonl`.
3. Compare with the previous release in `observability/dashboards/quarterly-review.md`.

## Fix
Fix, rebuild, re-run the device pass; record the result with the release record (go / no-go pack, integration-detail S8-L6-14.9).

## Escalate / declare
The Developer decides go / no-go (S8-L6-14.9).

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: see Confirm 2
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- error-budget-policy.md; design/deployment/deployment-design.json
