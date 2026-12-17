# Checklist audit · Deployment design batch 7 — Deployment Lock (S7, 40 checkpoints — the last deployment batch)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08) and non-functional (09) checklists are closed. Now the deployment design checklist `tools/checklists/design/10_deployment.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/deploy-design/show_batch.py 7` (md5 `7e0440ba4962e123682b237466be003b`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Deployment home: `design/deployment/deployment-design.json` — new in this batch: `lock_2026_12` and the new `design/deployment/lock-record.json` (LOCKED WITH CONDITIONS, PROVISIONAL; rows needing the final signature stay pending). No app has been built yet: anything "proven / live" must be a condition, not a pass. Batches 1–6 are closed or closing.

## 1. What to audit
All 40 checkpoints S7-L1-1.1 … S7-L3-6.8. Author's verdicts and evidence: `docs/reviews/deploy-design/batch07-lock.json`.
Look hardest at: any row marked pass that needs something to exist or have run already (environments, drills, monitoring, access); "planned" rows 2.1 / 2.2 / 2.5 / 2.7 / 2.8 — is a plan with a date enough for those rows?; 3.4 the 8 "To check" entries; lock-record.json open_items, evidence_index, sha256 of the listed files; 1.10 upstream locks.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 40). 5. Last line exactly: `TAG: DEP-CHECKLIST-B7 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DEP-CHECKLIST-B7-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
