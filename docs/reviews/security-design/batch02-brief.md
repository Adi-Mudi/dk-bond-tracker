# Checklist audit · Security design batch 2 — Identity & access (S2, 35 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000` (X-DKBT-Nonce), SQLite `bonds.db`; one owner, one phone; outbound only to public market sources, the Gmail API (gmail.send), GitHub Releases; Google Drive held behind SEC-P7. The contract checklist (04) is closed. Now the security design checklist `tools/checklists/design/07_security.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/security-design/show_batch.py 2` (md5 `7fa3fc0cc7e1e93b855c6f62549286d6`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end. AGENTS.md "Checklist Audit Loop" applies.
Security design home: `design/security/` — `security-design.json` (approved Security Plan v1.1.0 as `baseline_security_plan`, `current_alignment_2026_12` A1…A12, and the new `overview_2026_12`), `threat-model.json`, `asvs-l2.csv`, `masvs-l2.csv`, `roles.json`, `crypto-policy.json`, `risks.json`. Back-end security homes: `design/backend/auth-security/`, `design/backend/integrations/`.

## 1. What to audit
All 35 checkpoints S2-L1-1.1 … S2-L2-5.4. Author's verdicts and evidence: `docs/reviews/security-design/batch02-identity.json`. New in this batch: `identity_access_2026_12` in security-design.json (it points into the locked back-end auth design `design/backend/auth-security/auth-outline.json` and `auth-detail.json` — check the pointers say what is claimed). Batch 1 is closed; also confirm its last minor: overview_2026_12.top_risks A01 and batch01 S1-L3-6.2 now name the two public OAuth operations as the nonce exception.
Look hardest at: the n/a rows (is each truly not applicable for a no-account, one-owner app, or is it hiding a gap?); 1.7 assurance levels; 2.2 refresh rotation claim; 3.3 partial; 4.4 workload identity; 1.1 pending vs pass.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 35). 5. Last line exactly: `TAG: SEC-CHECKLIST-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: SEC-CHECKLIST-B2-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
