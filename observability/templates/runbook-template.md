# Runbook: <what is wrong, in plain words>

Owner: the Developer · Version: 0.1.0-dev.1+first-runbook · Last tested: not yet (dry run before the first release — drill plan, observability-design response_2026_12.learning.drills)
Alert: `<AlertName>` (alerts/<file>.yaml) · Class: page / ticket / state · Severity: Sev0–Sev3

## Meaning
<what the rule detected, with its source checkpoint>

## User impact
<what the owner notices>

## Mitigate first
1. <first safe action: switch off, retry, do not uninstall, roll forward>

## Confirm (checks)
1. <USB pull + jq query>

## Fix
<root-cause fix, test, release>

## Escalate / declare
<who decides, when to declare>

## Links
- Health view: `observability/dashboards/daily-summary.md`
- Log query: <jq>
- Way back from a bad release: roll forward — a fixed release with a higher version (`design/deployment/deployment-design.json`, roll-forward rule; Android blocks a downgrade)
- <runbooks, design checkpoints>
