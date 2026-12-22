# Checklist audit · Deployment design batch 6 — Rollback, Recovery & Verification (S6, 50 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08) and non-functional (09) checklists are closed. Now the deployment design checklist `tools/checklists/design/10_deployment.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/deploy-design/show_batch.py 6` (md5 `7e0440ba4962e123682b237466be003b`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Deployment home: `design/deployment/deployment-design.json` — new in this batch: `recovery_2026_12`. It builds on `design/nfr/nfr-design.json` reliability_2026_12 (BIA, RPO / RTO, FMEA, backup HELD), `design/db/operations/backup-and-restore.md`, `runbooks.md`, `design/backend/auth-security/incident-runbook.json`, ADR-DEP-0001. Batches 1–5 are closed or closing.

## 1. What to audit
All 50 checkpoints S6-L1-1.1 … S6-L3-7.8. Author's verdicts and evidence: `docs/reviews/deploy-design/batch06-recovery.json`.
Look hardest at: the roll-forward answers to rollback rows 1.2–1.8 (consistent with ADR-DEP-0001 and Android's downgrade rule?); the backup / DR partials (Drive held, no immutable copy, no 7-day integrity check — honest?); 6.2 / 7.2 adapted watch windows; any claim that a test or drill already runs (CI vs first release); 4.3 n/a.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 50). 5. Last line exactly: `TAG: DEP-CHECKLIST-B6 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DEP-CHECKLIST-B6-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
