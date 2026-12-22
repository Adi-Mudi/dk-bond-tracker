# Checklist audit · Observability design batch 9 — Platform, Cost & Governance (S9, 64 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 9` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home: `observability/observability-design.json` — new in this batch: `platform_governance_2026_12` + HO-OBS-06 (registry CI check + live check). No backend, vendor or bill (ADR-OBS-0001): the platform is the app-private log folder + jq; the budget is space (5 MB / 7 days). Batches 1–8 are closed.

## 1. What to audit
All 64 checkpoints S9-L1-1.1 … S9-L4-7.3. Author's verdicts and evidence: `docs/reviews/obs-design/batch09-platform.json`.
Look hardest at: n/a rows vs adapted rows (is any n/a hiding a real local duty?); the space budget numbers vs telemetry-plan volume_estimate and NFR-OBS-001; access claims vs errors-detail S9-L5-7.5 / 7.13 and OD-OBS-1; the governance rules vs how semconv.json and check_versions.py actually work; the maturity statement; "by design" vs present tense.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 64). 5. Last line exactly: `TAG: OBS-CHECKLIST-B9 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B9-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
