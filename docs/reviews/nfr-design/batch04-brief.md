# Checklist audit · Non-functional design batch 4 — Usability & Accessibility (S4, 53 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07) and integration (08) checklists are closed. Now the non-functional design checklist `tools/checklists/design/09_non-functional.json` is audited in 7 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/nfr-design/show_batch.py 4` (md5 `9ed59f50f60e478aeb5640625322e459`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
NFR home (new): `design/nfr/nfr-design.json` — `baseline_nfr_register` = the Developer-approved Non-functional Requirements v1.0.6 (NFR-P4 pack signed 2026-12-05) carried verbatim from `legacy/pre-professional/docs/planning/dk_bond_tracker_nfr_v1.json` (compare them); `current_alignment_2026_12` A1–A6; `overview_2026_12`; handoffs HO-NFR-01…03. Cross-check with `design/backend/inputs/inputs.json` (quality_goals), `design/db/inputs/inputs_baseline.md` §7, `design/security/`, `apps/frontend/android/app/build.gradle.kts`, `.github/workflows/ci.yml`.

## 1. What to audit
All 53 checkpoints S4-L1-1.1 … S4-L4-10.7. Author's verdicts and evidence: `docs/reviews/nfr-design/batch04-usability.json`. New in this batch: `usability_accessibility_2026_12` (the locked front-end design is READ, never edited — gaps go to HO-FE-04 / HO-FE-07 in contracts/catalog.json) in design/nfr/nfr-design.json. Batches 1–3 are closed.
Look hardest at: every claim about the locked front-end design (design/frontend/stitch/confirmed/dashboard/DESIGN.md §5, app_frame/app_frame_notes.md, essentials/component_audit.html, essentials/app_essentials.html) — does the file really say it?; NFR-UX-001…007 and UX-NA1 vs the register; n/a rows 2.5, 2.6, 6.2, 6.5; the 11 partials and whether HO-FE-04 / 07 really cover them; 4.3 portrait lock vs WCAG 1.3.4; 9.1 adapted testing with one user.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 53). 5. Last line exactly: `TAG: NFR-CHECKLIST-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: NFR-CHECKLIST-B4-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
