# Checklist audit · Deployment design batch 4 — Change Control & Release Governance (S4, 43 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08) and non-functional (09) checklists are closed. Now the deployment design checklist `tools/checklists/design/10_deployment.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/deploy-design/show_batch.py 4` (md5 `7e0440ba4962e123682b237466be003b`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Deployment home: `design/deployment/deployment-design.json` — new in this batch: `change_control_2026_12` + HO-DEP-05. It extends the contract change control (`contracts/catalog.json` governance.change_control) to every change. Masters: AGENTS.md, `tools/versioning/release.py`, `.github/workflows/release.yml`, `apps/frontend/pubspec.yaml`. Batches 1–3 are closed or closing.

## 1. What to audit
All 43 checkpoints S4-L1-1.1 … S4-L2-6.12. Author's verdicts and evidence: `docs/reviews/deploy-design/batch04-change.json`.
Look hardest at: 1.2 emergency approval "within 1 hour" vs the contract emergency rule; 2.7 / 2.8 self-approval and dual authorisation in a one-person team (partial right?); 4.5 versionName / versionCode mapping vs pubspec.yaml (version: 1.0.0+1) and Gradle (flutter.versionCode); 4.2 freeze rule; 5.4 / 6.9 n/a; any claim that something exists that does not (release PRs, milestones).

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 43). 5. Last line exactly: `TAG: DEP-CHECKLIST-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DEP-CHECKLIST-B4-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
