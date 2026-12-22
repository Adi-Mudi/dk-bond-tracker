# Checklist audit · Observability design batch 5 — Metrics & Traces (S5, 68 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 5` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home: `observability/observability-design.json` — new in this batch: `metrics_traces_2026_12` (daily metrics_summary with fixed-bucket histograms incl. every SLO threshold; no spans or sampling — requestId path + timing lines, ADR-OBS-0001). Batches 1–4 are closed or closing.

## 1. What to audit
All 68 checkpoints S5-L1-1.1 … S5-L4-7.3. Author's verdicts and evidence: `docs/reviews/obs-design/batch05-metrics.json`.
Look hardest at: the bucket boundaries vs the approved budgets (inputs.json latency_budget, NFR-PERF-001 / 004 — every threshold present?); the cardinality budget arithmetic; n/a rows (no spans, no sampler) vs rows answered by a local equivalent; "by design" vs present-tense claims; the 16 metric keys in telemetry-plan.json vs the metrics_summary description in errors-detail.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 68). 5. Last line exactly: `TAG: OBS-CHECKLIST-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B5-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
