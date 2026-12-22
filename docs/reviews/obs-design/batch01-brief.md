# Checklist audit · Observability design batch 1 — Observability Design overview (S1, 90 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 1` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home (new): `observability/observability-design.json` — overview, principles, output-file plan, standards, error model, roles, management, avoided errors; decision `observability/adr/0001-local-telemetry-no-otel.json` (no OpenTelemetry SDK / Collector / remote backend — telemetry stays on the phone). Masters: `design/backend/errors-logs/` (errors-and-logs.json, errors-outline, errors-detail S9), `design/backend/integrations/integration-detail.json` S8-L6, `design/backend/runtime-config/`, `design/backend/async-jobs/`, `design/nfr/nfr-design.json`, `design/security/`.

## 1. What to audit
All 90 checkpoints S1-L1-1.1 … S1-L4-9.3. Author's verdicts and evidence: `docs/reviews/obs-design/batch01-overview.json`.
Look hardest at: the OpenTelemetry deviation (2.3, 4.1, 4.2, 4.9) — is ADR-OBS-0001 a sound, honest adaptation?; every claim about the errors-logs masters (field dictionary, never_logged, severity mapping S9-L4-6.16, catalog codes, PII scanner S9-L5-7.14) — does the cited checkpoint say it?; 3.x output files (planned vs present — only READMEs exist today); 5.x error model vs the contract error catalog; 8.x "avoided" claims that rely on code not yet written.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 90). 5. Last line exactly: `TAG: OBS-CHECKLIST-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
