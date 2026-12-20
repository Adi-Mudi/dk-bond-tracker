# Checklist audit · Deployment design batch 3 — Build Pipeline & Artifact Integrity (S3, 44 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08) and non-functional (09) checklists are closed. Now the deployment design checklist `tools/checklists/design/10_deployment.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/deploy-design/show_batch.py 3` (md5 `7e0440ba4962e123682b237466be003b`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Deployment home: `design/deployment/deployment-design.json` — new in this batch: `build_pipeline_2026_12`. Masters: `design/security/security-design.json` devsecops_2026_12 (pipeline, build_integrity), `design/backend/runtime-config/runtime-detail.json` S10-L2-4.1 / S10-L4-8.1–8.3, `.github/workflows/`, `tools/versioning/release.py`, `apps/frontend/android/app/build.gradle.kts`. Batches 1–2 are closed or closing.

## 1. What to audit
All 44 checkpoints S3-L1-1.1 … S3-L3-7.10. Author's verdicts and evidence: `docs/reviews/deploy-design/batch03-build.json`.
Look hardest at: any claim that something runs today vs designed (read every workflow); 3.2 "no continue-on-error anywhere"; 5.3 tags not overwritten (release.py uses git tag -a without -f); 6.2 key holding (one holder — accepted?); 6.8 reproducibility gap; 7.2 GitHub log retention claim; 7.7 CRA; the 12 partials and their handoffs.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 44). 5. Last line exactly: `TAG: DEP-CHECKLIST-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DEP-CHECKLIST-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
