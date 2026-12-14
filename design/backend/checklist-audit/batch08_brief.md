# Checklist audit · Stage 5 Auth & security — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1–4 are complete and audited clean; their gates are PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 5 = checklist subtab 7 "Backend Auth & security" (92 checkpoints). Pass 1 = groups 1–2 (1.1–1.15, 2.1–2.4) + walkthrough 3.1 and lock 3.2; pass 2 starts only after the lock. Signatures are PROVISIONAL under the same delegation — judge the records, not the absence of a final signature.
Print the checkpoints: `python3 -B design/backend/checklist-audit/show_batch.py 7`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.
Context: one owner, one phone, no user accounts; the engine is a loopback HTTP server whose only client is the app's own shell; the engine is an OAuth client of Google for the optional Gmail connection. Many checkpoints assume user accounts — "not applicable" is acceptable only with a reason that holds here.
Security requirements: the approved Security Plan v1.1.0 (`legacy/pre-professional/docs/planning/dk_bond_tracker_security_plan_v1.json`, read-only reference, Stage 0 input BE-IN-08) — SEC-01…20, SEC-P1…P10.

## 1. Pass 1 — audit now
**S7-L1-1.1 … 1.15, S7-L1-2.1 … 2.4 and S7-L1-3.1 (this audit is the walkthrough: back-end lead = the author, security reviewer = AGY per the Security Plan roles, plus OpenCode) = 20 checkpoints.** Records: `design/backend/auth/auth-outline.json` and `design/backend/adr/0006-loopback-nonce-and-google-pkce.json`. Check every claim against the Security Plan, `contracts/openapi.yaml` 0.3.2 (securitySchemes, servers, the two security: [] operations, disconnectGmail responses), `contracts/shared-conventions.json`, `design/db/schema.sql` (app_settings), `design/db/adr/0004-no-tenancy.md` and `design/backend/layers/layers-detail.json`.
Also judge: **CR-S3-01** — a change request against the locked Stage 3 pass 1 record (`data-access/data-access-outline.json` S5-L1-1.3 (d), (e): tokens moved from SQLite to the Keystore SecretStore; disconnect per the contract's 502), with new lock `locks/s5-data-access-pass1-v0.2.0.json` (check its hashes and that v0.1.0 is marked superseded); correction **CX-S5-1** (`async/async-detail.json` 4.3); handoff **HO-S5-01**; open item **OI-S5-01**. Do not audit 3.2–3.4 or groups 4+ yet.

## 2. How to judge
PASS = the record answers the checkpoint for this system with evidence that exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 20). 5. Last line exactly: `TAG: BE-CHECKLIST-B8P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B8P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.
