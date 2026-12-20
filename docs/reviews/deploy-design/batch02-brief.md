# Checklist audit · Deployment design batch 2 — Environments & Config Baseline (S2, 48 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08) and non-functional (09) checklists are closed. Now the deployment design checklist `tools/checklists/design/10_deployment.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/deploy-design/show_batch.py 2` (md5 `7e0440ba4962e123682b237466be003b`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Deployment home: `design/deployment/deployment-design.json` — new in this batch: `environments_2026_12` (mobile adaptation: an environment is a build variant on a device) + handoffs HO-DEP-01 (staging variant + banner), HO-DEP-02 (protect feat). Masters: `design/backend/runtime-config/runtime-outline.json` S10-L1-1.1…1.8, `runtime-detail.json`, `apps/frontend/android/app/build.gradle.kts`, `design/security/`. Batch 1 is closed or closing.

## 1. What to audit
All 48 checkpoints S2-L1-1.1 … S2-L3-7.9. Author's verdicts and evidence: `docs/reviews/deploy-design/batch02-environments.json`.
Look hardest at: the n/a rows (containers, IaC, TLS, policy-as-code, carbon) — truly n/a for an Android-only local app?; 1.2 three environments mapped to build variants (does the scaffold have a staging variant? check build.gradle.kts); 4.5 signing key validity claim; 5.2 MASVS as the benchmark; 7.1 drift adapted; partials 1.7 / 1.8 / 6.3 / 7.3.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 48). 5. Last line exactly: `TAG: DEP-CHECKLIST-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DEP-CHECKLIST-B2-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
