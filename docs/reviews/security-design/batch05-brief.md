# Checklist audit · Security design batch 5 — DevSecOps & threat model (S5, 35 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000` (X-DKBT-Nonce), SQLite `bonds.db`; one owner, one phone; outbound only to public market sources, the Gmail API (gmail.send), GitHub Releases; Google Drive held behind SEC-P7. The contract checklist (04) is closed. Now the security design checklist `tools/checklists/design/07_security.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/security-design/show_batch.py 5` (md5 `7fa3fc0cc7e1e93b855c6f62549286d6`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end. AGENTS.md "Checklist Audit Loop" applies.
Security design home: `design/security/` — `security-design.json` (approved Security Plan v1.1.0 as `baseline_security_plan`, `current_alignment_2026_12` A1…A12, and the new `overview_2026_12`), `threat-model.json`, `asvs-l2.csv`, `masvs-l2.csv`, `roles.json`, `crypto-policy.json`, `risks.json`. Back-end security homes: `design/backend/auth-security/`, `design/backend/integrations/`.

## 1. What to audit
All 35 checkpoints S5-L1-1.1 … S5-L3-7.5. Author's verdicts and evidence: `docs/reviews/security-design/batch05-devsecops.json`. New in this batch: `devsecops_2026_12` and HO-SEC-06 in security-design.json; `attack_patterns` in threat-model.json. Batches 1–4 are closed. Cross-check against .github/workflows/, .github/dependabot.yml, SECURITY.md, design/backend/auth-security/incident-runbook.json, design/backend/runtime-config/runtime-detail.json.
Look hardest at: pipeline claims vs the real workflows (pinning, permissions, what ci.yml actually runs); 2.1 "adapted DAST"; 5.2 rotation adaptation (APK key never on a schedule); 5.5 forensics 7 days vs 12 months; the CAPEC / ATT&CK ids in attack_patterns; partial vs pass.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 35). 5. Last line exactly: `TAG: SEC-CHECKLIST-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: SEC-CHECKLIST-B5-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
