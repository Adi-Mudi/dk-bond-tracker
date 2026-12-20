# Checklist audit · Deployment design batch 5 — Deployment Strategy & Rollout (S5, 46 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08) and non-functional (09) checklists are closed. Now the deployment design checklist `tools/checklists/design/10_deployment.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/deploy-design/show_batch.py 5` (md5 `7e0440ba4962e123682b237466be003b`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Deployment home: `design/deployment/deployment-design.json` — new in this batch: `rollout_2026_12` + HO-DEP-07, the first deployment ADR `design/deployment/adr/0001-rollout-staging-then-install.json`, and a correction in `build_pipeline_2026_12.source.secret_scan` (db-migrate.yml already runs a partial pattern scan). Masters: `design/backend/runtime-config/`, `design/db/operations/runbooks.md`, `design/db/adr/0005-changelog-naming-on-device.md`, `.github/workflows/db-migrate.yml`. Batches 1–4 are closed.

## 1. What to audit
All 46 checkpoints S5-L1-1.1 … S5-L3-5.11. Author's verdicts and evidence: `docs/reviews/deploy-design/batch05-rollout.json`.
Look hardest at: the 12 n/a rows (canary, Play tracks, AAB, vitals gate, managed publishing, capacity, big tables) — truly n/a for a sideloaded single-user APK?; 4.3 / 4.4 migrations at start-up vs 12-Factor and expand-contract (deviation honest?); 4.1 pre-migration backup (HO-DEP-07); 5.9 "big-bang migration" avoided or only claimed?; 3.7 / 3.11 no forced update; the ADR.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 46). 5. Last line exactly: `TAG: DEP-CHECKLIST-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DEP-CHECKLIST-B5-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
