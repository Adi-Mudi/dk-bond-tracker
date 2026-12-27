# Error budget policy — DK Bond Tracker

Version 0.1.0-dev.2+budget-math-fixed · 2026-12-17 · PROVISIONAL (signed by the Developer under delegation; final signature at the end)
Owner and decider: the Developer (product owner, engineering lead and SRE / ops are the same person in this one-person project).
Sources: errors-detail S9-L6-8.5 / 8.6 / 8.7 / 8.9 / 8.10, integration-detail S8-L6-14.5 / 14.9, `observability/slo/*.yaml`.

## 1. Budgets (28-day rolling window unless stated)

| SLO (file) | Target | Budget = (1 − target) × valid events | Example at today's volume |
|---|---|---|---|
| critical-path-availability (slo/engine.yaml) | 99.9 % | 0.1 % of critical-path requests | ≈ 200 requests a day × 28 = 5,600 → 5–6 failed requests in 28 days; as time, 0.1 % of 28 days ≈ 40 minutes |
| read-latency (slo/engine.yaml) | 95 % under 200 ms | 5 % of reads | ≈ 150 reads a day × 28 = 4,200 → 210 slow reads |
| write-latency (slo/engine.yaml) | 95 % under 300 ms | 5 % of writes | ≈ 30 writes a day × 28 = 840 → 42 slow writes |
| cold-start (slo/app-startup.yaml) | 95 % within 3.5 s | 5 % of cold starts | ≈ 3 a day × 28 = 84 → 4 slow starts |
| engine-start (slo/app-startup.yaml) | 99 % | 1 % of app starts | ≈ 5 a day × 28 = 140 → 1–2 failed starts |
| lookup-within-deadline (slo/sources.yaml) | 99 % | 1 % of lookups | volume set by use |
| identity-success (slo/sources.yaml, 30 days) | 95 % | 5 % of identity lookups | volume set by use |
| feedback-sent (slo/sources.yaml) | 99 % | 1 % of feedback rows | volume set by use |

The volumes are estimates from `observability/telemetry-plan.json` (volume_estimate); the quarterly review replaces them with measured counts. In time, the availability budget of 0.1 % of 28 days is about 40 minutes.

## 2. When a budget is spent

- **critical-path-availability spent, or a Sev0 / Sev1 open:** only fixes ship (errors-detail S9-L6-8.9). Feature releases wait; the next release must contain the fix. Reliability work comes first until the 28-day rate is back under 0.1 %.
- **a latency or start-up budget spent:** the next release includes the performance fix and the device pass must show the target met again (NFR-PERF-001 / 004, CAP-001).
- **a source budget spent:** vendors offer no SLA; the response is a parser fix, a fallback source or a changed refresh rule (integration-runbook) — not a release freeze.
- The way back from a bad release is **roll forward** (a fixed release with a higher version); Android blocks a downgrade without uninstalling (NFR alignment A8, deployment roll-forward rule).

## 3. Single-incident rule

Any Sev0–Sev2 incident, or any one incident that uses more than 20 % of a 28-day budget, gets a postmortem note within 48 h, with every action's owner (the Developer) and due date (errors-detail S9-L6-8.10; template in batch 8).

## 4. Allowed during a freeze

Security fixes, data-safety fixes, dependency patches for a known vulnerability, and changes that cannot burn the budget (documentation, tests, CI) are allowed while only fixes ship.

## 5. Escalation

There is no one to escalate to: the Developer decides. A disagreement between the auditors' review (AGY (first) and Kimi (last)) and the Developer is recorded in the release record with the reason for the decision — an accepted limit of a one-person project (errors-detail S9-L6-8.7).

## 6. Reporting

- every release: the go / no-go pack carries the 28-day critical-path internalError rate against the 0.1 % budget (integration-detail S8-L6-14.9);
- every quarter: `observability/dashboards/quarterly-review.md` — budget remaining and burn per SLO, kept with the review record.

## 7. Review

This policy and every SLO are reviewed each quarter (next 2027-03-31) and when an SLO is breached twice in a row.
