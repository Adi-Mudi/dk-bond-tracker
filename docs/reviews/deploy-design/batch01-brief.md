# Checklist audit · Deployment design batch 1 — Deployment Design overview (S1, 28 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08) and non-functional (09) checklists are closed. Now the deployment design checklist `tools/checklists/design/10_deployment.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/deploy-design/show_batch.py 1` (md5 `7e0440ba4962e123682b237466be003b`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Deployment home (new): `design/deployment/deployment-design.json` — `overview_2026_12` (scope, deploy vs release, transition constraints, acceptance, enabling systems, release types, CM and contingency policy, CM plan, roles and segregation, risks DR-01…06, delivery measures, golden path). Masters it points to: AGENTS.md, `.github/workflows/`, `tools/versioning/release.py`, `design/backend/runtime-config/`, `design/db/operations/`, `design/security/`. Also in this commit: an after-lock correction in `design/nfr/nfr-design.json` (A8: rollback = roll forward, because Android refuses an APK downgrade without uninstall) recorded in `design/nfr/lock-record.json` changes.

## 1. What to audit
All 28 checkpoints S1-L1-1.1 … S1-L2-4.5. Author's verdicts and evidence: `docs/reviews/deploy-design/batch01-overview.json`.
Look hardest at: the transition constraints (is it true that Android blocks an APK downgrade without uninstall, and that an older engine refuses a newer database — see design/db/operations/runbooks.md?); 1.8 enabling systems vs the real workflows; 2.1 release types vs tools/versioning/release.py; 2.4 / 3.8 partials; 2.6 segregation for a one-person team; risks DR-01…06; the A8 NFR correction (is "after lock, minor" handled by the NFR change rules?).

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 28). 5. Last line exactly: `TAG: DEP-CHECKLIST-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DEP-CHECKLIST-B1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
