# Checklist audit · Observability design batch 7 — SLOs, Dashboards & Alerting (S7, 75 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 7` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home: `observability/observability-design.json` — new in this batch: `slo_alerting_2026_12` + HO-OBS-05, and NEW FILES: `observability/slo/{engine,app-startup,sources}.yaml` (OpenSLO v1), `observability/alerts/{engine,sources,release-checks}.yaml`, `observability/error-budget-policy.md`, `observability/dashboards/{daily-summary,quarterly-review}.md`. Masters: errors-detail S9-L6-8.1…8.13, integration-detail S8-L6-14.2 / 14.5 / 14.9, NFR register, inputs.json latency_budget. No pager / Prometheus / dashboard service (ADR-OBS-0001). Batches 1–6 are closed.

## 1. What to audit
All 75 checkpoints S7-L1-1.1 … S7-L4-7.3. Author's verdicts and evidence: `docs/reviews/obs-design/batch07-slo.json`.
Look hardest at: every SLO target / window vs its source (S9-L6-8.5, S8-L6-14.5, NFR, latency budget) — any invented number?; OpenSLO v1 validity of the YAML (apiVersion, kind, ratioMetric, timeWindow, objectives); the budget math in error-budget-policy.md §1; alert rules vs S9-L6-8.2 / 8.6 / 8.8 and S8-L6-14.2 (any rule that contradicts them?); the adapted burn-rate deviation; the watchdog partial; HO-OBS-05 (b) roll-forward correction of S9-L6-8.3; "by design" vs present-tense claims.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 75). 5. Last line exactly: `TAG: OBS-CHECKLIST-B7 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B7-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
