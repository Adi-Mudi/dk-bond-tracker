# Checklist audit · Non-functional design batch 1 — Non-functional Design overview (S1, 34 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07) and integration (08) checklists are closed. Now the non-functional design checklist `tools/checklists/design/09_non-functional.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/nfr-design/show_batch.py 1` (md5 `9ed59f50f60e478aeb5640625322e459`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
NFR home (new): `design/nfr/nfr-design.json` — `baseline_nfr_register` = the Developer-approved Non-functional Requirements v1.0.6 (NFR-P4 pack signed 2026-12-05) carried verbatim from `legacy/pre-professional/docs/planning/dk_bond_tracker_nfr_v1.json` (compare them); `current_alignment_2026_12` A1–A6; `overview_2026_12`; handoffs HO-NFR-01…03. Cross-check with `design/backend/inputs/inputs.json` (quality_goals), `design/db/inputs/inputs_baseline.md` §7, `design/security/`, `apps/frontend/android/app/build.gradle.kts`, `.github/workflows/ci.yml`.

## 1. What to audit
All 34 checkpoints S1-L1-1.1 … S1-L3-6.6. Author's verdicts and evidence: `docs/reviews/nfr-design/batch01-overview.json`.
Look hardest at: is the register copy really verbatim; A3 (test baseline), A4 (minSdk in the scaffold), A5 (NFR-P1 vs signed-via-NFR-P4-pack — is that reading right?); 1.6 satisfaction; 1.8 legal list; 2.2 current state; 3.6 / 5.2 / 5.4 partials; 4.2 "threshold = minimum = target"; 5.5 consistency (check the numbers in the back-end and DB inputs yourself).

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 34). 5. Last line exactly: `TAG: NFR-CHECKLIST-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: NFR-CHECKLIST-B1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
