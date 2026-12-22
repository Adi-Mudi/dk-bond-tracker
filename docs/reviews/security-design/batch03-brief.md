# Checklist audit · Security design batch 3 — Data & transport (S3, 56 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000` (X-DKBT-Nonce), SQLite `bonds.db`; one owner, one phone; outbound only to public market sources, the Gmail API (gmail.send), GitHub Releases; Google Drive held behind SEC-P7. The contract checklist (04) is closed. Now the security design checklist `tools/checklists/design/07_security.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/security-design/show_batch.py 3` (md5 `7fa3fc0cc7e1e93b855c6f62549286d6`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end. AGENTS.md "Checklist Audit Loop" applies.
Security design home: `design/security/` — `security-design.json` (approved Security Plan v1.1.0 as `baseline_security_plan`, `current_alignment_2026_12` A1…A12, and the new `overview_2026_12`), `threat-model.json`, `asvs-l2.csv`, `masvs-l2.csv`, `roles.json`, `crypto-policy.json`, `risks.json`. Back-end security homes: `design/backend/auth-security/`, `design/backend/integrations/`.

## 1. What to audit
All 56 checkpoints S3-L1-1.1 … S3-L3-8.4. Author's verdicts and evidence: `docs/reviews/security-design/batch03-data.json`. New in this batch: `data_transport_2026_12` and handoff HO-SEC-03 in security-design.json; authorities design/db/governance/classification.csv and retention-and-erasure.md. Batches 1–2 are closed.
Look hardest at: 3.7 (the release network config must still allow cleartext to 127.0.0.1 for the engine — is that stated consistently with SEC-13 / SEC-18?); 2.8 post-quantum inventory; 3.5 pinning n/a; 4.5 envelope "adapted"; 6.3 / 6.8 rights for a one-owner app; the n/a rows (3.4, 3.6, 6.5, 7.3); partial vs pass.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 56). 5. Last line exactly: `TAG: SEC-CHECKLIST-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: SEC-CHECKLIST-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
