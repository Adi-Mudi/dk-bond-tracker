# Checklist audit · Non-functional design batch 5 — Compatibility, Flexibility & Maintainability (S5, 48 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07) and integration (08) checklists are closed. Now the non-functional design checklist `tools/checklists/design/09_non-functional.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/nfr-design/show_batch.py 5` (md5 `9ed59f50f60e478aeb5640625322e459`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
NFR home (new): `design/nfr/nfr-design.json` — `baseline_nfr_register` = the Developer-approved Non-functional Requirements v1.0.6 (NFR-P4 pack signed 2026-12-05) carried verbatim from `legacy/pre-professional/docs/planning/dk_bond_tracker_nfr_v1.json` (compare them); `current_alignment_2026_12` A1–A6; `overview_2026_12`; handoffs HO-NFR-01…03. Cross-check with `design/backend/inputs/inputs.json` (quality_goals), `design/db/inputs/inputs_baseline.md` §7, `design/security/`, `apps/frontend/android/app/build.gradle.kts`, `.github/workflows/ci.yml`.

## 1. What to audit
All 48 checkpoints S5-L1-1.1 … S5-L4-6.12. Author's verdicts and evidence: `docs/reviews/nfr-design/batch05-compatibility.json`. New in this batch: `compatibility_maintainability_2026_12` + HO-NFR-08 in design/nfr/nfr-design.json. Batches 1–4 are closed.
Look hardest at: 2.1 Android 9+ (PSRS) vs minSdk 24 (NFR-CMP-001) — the two really disagree?; 1.3 / 2.8 Play 64-bit and 16 KB (serious_python native libs); 3.4 old versions (engine inside the APK); 3.6 export (ST-D1 ruling); 5.6 the 18 import-linter contracts and the layer-guard job; 6.3 freshness numbers; 6.7 review rule vs AGENTS.md Q9; 6.9 delivery targets; partial vs pass.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 48). 5. Last line exactly: `TAG: NFR-CHECKLIST-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: NFR-CHECKLIST-B5-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
