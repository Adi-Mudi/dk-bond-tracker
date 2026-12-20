# Checklist audit · Observability design batch 6 — Client & User Experience (S6, 62 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 6` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home: `observability/observability-design.json` — new in this batch: `client_ux_2026_12` (the Flutter shell's own local log — crash / ANR from ApplicationExitInfo, Flutter error handlers, api_call_failed with correlationId) + HO-OBS-04. No web client, no Play in v1, nothing leaves the phone (ADR-OBS-0001). The front-end design is LOCKED and must not change — a reference on error screens is a front-end change request (HO-OBS-04 b). Batches 1–5 are closed.

## 1. What to audit
All 62 checkpoints S6-L1-1.1 … S6-L4-7.3. Author's verdicts and evidence: `docs/reviews/obs-design/batch06-client.json`.
Look hardest at: claims about the front-end design (design/frontend/stitch/confirmed — read-only; is the error-page wording right?); targets vs the NFR register (PERF-001 / 004, CAP-001 / 003, REL-003); the shell event list is NEW design (not in the back-end masters) — is it consistent with errors-detail rules (masks, flood guard, fingerprint, retention cap)?; n/a rows vs adapted rows; consent reasoning; "by design" vs present-tense claims.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 62). 5. Last line exactly: `TAG: OBS-CHECKLIST-B6 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B6-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
