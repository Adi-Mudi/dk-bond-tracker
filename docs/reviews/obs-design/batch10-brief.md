# Checklist audit · Observability design batch 10 — Observability Lock (S10, 64 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 10` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home: `observability/observability-design.json` (status LOCKED WITH CONDITIONS — PROVISIONAL, section `lock_2026_12`) and NEW `observability/lock-record.json` (files with sha256, traceability journey → SLO → alert → runbook → dashboard, exceptions EX-01…08, open items HO-OBS-01…07 + OD-OBS-1, risks, signers). Also: OD-OBS-1 rewritten (deployment defines staging as release-signed, not debuggable), log_write_failed registered, 14 glossary terms in docs/planning/glossary.csv. Batches 1–9 are closed.

## 1. What to audit
All 64 checkpoints S10-L1-1.1 … S10-L4-7.5. Author's verdicts and evidence: `docs/reviews/obs-design/batch10-lock.json`.
Look hardest at: physical audit — recompute sha256 of every file in lock-record.json files[] (and check no observability file is missing from the list); the names audit claims (re-run them: plan ↔ semconv ↔ catalog ↔ alert exprs ↔ runbook queries); the traceability table vs the SLO, alert and runbook files; other-locks alignment (contract error codes, NFR, deployment staging); glossary terms vs existing terms; pending rows are only those needing the final signature / tag.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 64). 5. Last line exactly: `TAG: OBS-CHECKLIST-B10 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B10-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
