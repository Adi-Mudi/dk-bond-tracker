# Checklist audit · Observability design batch 3 — Telemetry Standards & Pipeline (S3, 69 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 3` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home: `observability/observability-design.json` — new in this batch: `standards_pipeline_2026_12`, and new files `observability/telemetry-plan.json` (49 catalog events by feature), `observability/semconv.json` (65 fields + 49 events), `observability/collector.yaml` (documents the in-process pipeline — no Collector, ADR-OBS-0001). Batches 1–2 are closed.

## 1. What to audit
All 69 checkpoints S3-L1-1.1 … S3-L4-7.3. Author's verdicts and evidence: `docs/reviews/obs-design/batch03-pipeline.json`.
Look hardest at: the n/a rows that cite ADR-OBS-0001 — is each OTel item truly absent, or does a local equivalent exist that should be judged instead?; telemetry-plan.json vs the errors-detail event_catalog (all 49 covered? fields copied right?); collector.yaml numbers (10,000 queue, 50 ms, 5 × 1 MB, 7 days) vs errors-detail S9-L4-6.9 / S9-L5-7.2; 6.1 custom correlation id (partial right?); any present-tense claim about code that does not exist.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 69). 5. Last line exactly: `TAG: OBS-CHECKLIST-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
