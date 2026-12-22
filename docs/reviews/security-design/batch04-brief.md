# Checklist audit · Security design batch 4 — Application & API (S4, 46 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000` (X-DKBT-Nonce), SQLite `bonds.db`; one owner, one phone; outbound only to public market sources, the Gmail API (gmail.send), GitHub Releases; Google Drive held behind SEC-P7. The contract checklist (04) is closed. Now the security design checklist `tools/checklists/design/07_security.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/security-design/show_batch.py 4` (md5 `7fa3fc0cc7e1e93b855c6f62549286d6`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end. AGENTS.md "Checklist Audit Loop" applies.
Security design home: `design/security/` — `security-design.json` (approved Security Plan v1.1.0 as `baseline_security_plan`, `current_alignment_2026_12` A1…A12, and the new `overview_2026_12`), `threat-model.json`, `asvs-l2.csv`, `masvs-l2.csv`, `roles.json`, `crypto-policy.json`, `risks.json`. Back-end security homes: `design/backend/auth-security/`, `design/backend/integrations/`.

## 1. What to audit
All 46 checkpoints S4-L1-1.1 … S4-L3-8.4. Author's verdicts and evidence: `docs/reviews/security-design/batch04-application.json`. New in this batch: `application_api_2026_12` and handoff HO-SEC-05 in security-design.json. Batches 1–3 are closed. Cross-check claims against contracts/openapi.yaml, design/backend/auth-security/auth-detail.json, design/backend/errors-logs/, design/db/schema.sql (ULID ids) and the apps/frontend/android scaffold.
Look hardest at: claims about the contract (415 / 406, rate groups, Idempotency-Key on every write, page maxima, security headers); 3.1 ULID non-enumerability; 4.5 CSRF reasoning; 5.5 hardening vs the real build.gradle.kts; the n/a rows; 7.6 tamper as partial.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 46). 5. Last line exactly: `TAG: SEC-CHECKLIST-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: SEC-CHECKLIST-B4-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
