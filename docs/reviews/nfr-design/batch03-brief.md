# Checklist audit · Non-functional design batch 3 — Reliability & Availability (S3, 52 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07) and integration (08) checklists are closed. Now the non-functional design checklist `tools/checklists/design/09_non-functional.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/nfr-design/show_batch.py 3` (md5 `9ed59f50f60e478aeb5640625322e459`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
NFR home (new): `design/nfr/nfr-design.json` — `baseline_nfr_register` = the Developer-approved Non-functional Requirements v1.0.6 (NFR-P4 pack signed 2026-12-05) carried verbatim from `legacy/pre-professional/docs/planning/dk_bond_tracker_nfr_v1.json` (compare them); `current_alignment_2026_12` A1–A6; `overview_2026_12`; handoffs HO-NFR-01…03. Cross-check with `design/backend/inputs/inputs.json` (quality_goals), `design/db/inputs/inputs_baseline.md` §7, `design/security/`, `apps/frontend/android/app/build.gradle.kts`, `.github/workflows/ci.yml`.

## 1. What to audit
All 52 checkpoints S3-L1-1.1 … S3-L4-9.10. Author's verdicts and evidence: `docs/reviews/nfr-design/batch03-reliability.json`. New in this batch: `reliability_2026_12` (BIA, tiers, FMEA, recovery, SLOs) + HO-NFR-06 in design/nfr/nfr-design.json. Batches 1–2 are closed or closing.
Look hardest at: the recovery group 4.1–4.5 (Drive backup HELD behind SEC-P7 — is "partial" right, or is it worse?), 2.3 off-device RPO; FMEA rows vs design/db/operations/topology.md and backup-and-restore.md; 2.1 local availability definition; n/a rows 7.2, 8.3, 8.6, 8.7; 7.1 process death (front end is locked — is a handoff right?); 9.1 drill cadence.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 52). 5. Last line exactly: `TAG: NFR-CHECKLIST-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: NFR-CHECKLIST-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
