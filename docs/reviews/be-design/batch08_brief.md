# Checklist audit · Stage 5 Auth & security — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1–4 are complete and audited clean; their gates are PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 5 = checklist subtab 7 "Backend Auth & security" (92 checkpoints). Pass 1 = groups 1–2 (1.1–1.15, 2.1–2.4) + walkthrough 3.1 and lock 3.2; pass 2 starts only after the lock. Signatures are PROVISIONAL under the same delegation — judge the records, not the absence of a final signature.
Print the checkpoints: `python3 -B docs/reviews/be-design/show_batch.py 7`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.
Context: one owner, one phone, no user accounts; the engine is a loopback HTTP server whose only client is the app's own shell; the engine is an OAuth client of Google for the optional Gmail connection. Many checkpoints assume user accounts — "not applicable" is acceptable only with a reason that holds here.
Security requirements: the approved Security Plan v1.1.0 (`legacy/pre-professional/docs/planning/dk_bond_tracker_security_plan_v1.json`, read-only reference, Stage 0 input BE-IN-08) — SEC-01…20, SEC-P1…P10.

## 1. Pass 1 — audit now
**S7-L1-1.1 … 1.15, S7-L1-2.1 … 2.4 and S7-L1-3.1 (this audit is the walkthrough: back-end lead = the author, security reviewer = AGY per the Security Plan roles, plus OpenCode) = 20 checkpoints.** Records: `design/backend/auth-security/auth-outline.json` and `design/backend/adr/0006-loopback-nonce-and-google-pkce.json`. Check every claim against the Security Plan, `contracts/openapi.yaml` 0.3.2 (securitySchemes, servers, the two security: [] operations, disconnectGmail responses), `contracts/shared-conventions.json`, `design/db/schema.sql` (app_settings), `design/db/adr/0004-no-tenancy.md` and `design/backend/layers/layers-detail.json`.
Also judge: **CR-S3-01** — a change request against the locked Stage 3 pass 1 record (`data-access/data-access-outline.json` S5-L1-1.3 (d), (e): tokens moved from SQLite to the Keystore SecretStore; disconnect per the contract's 502), with new lock `locks/s5-data-access-pass1-v0.2.0.json` (check its hashes and that v0.1.0 is marked superseded); correction **CX-S5-1** (`async/async-detail.json` 4.3); handoff **HO-S5-01**; open item **OI-S5-01**. Do not audit 3.2–3.4 or groups 4+ yet.

## 2. How to judge
PASS = the record answers the checkpoint for this system with evidence that exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 20). 5. Last line exactly: `TAG: BE-CHECKLIST-B8P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B8P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Pass 1 round 2 (re-check) + pass 2 batch A — tokens & sessions
Round 1 (commit `577960c1`): AGY FAIL 17/2/1; OpenCode FAIL 19/1/0. Fixes in commit `949eabfa` (walkthrough findings W1–W4): 1.2 guard position (step 3 of the pipeline); 1.13 no rate-group claim on the OAuth routes; HO-S5-02 (owner of the revoke-pending retry); walkthrough record `auth/pass1-walkthrough.json`; lock `locks/s7-auth-pass1-v0.1.0.json`.
Re-check **S7-L1-1.2, 1.13, 3.1, 3.2, 3.3, 3.4** (3.3: the first pass 2 commit comes after the lock commit; 3.4: no pass 1 change after the lock without a change request — check hashes and `git log`).
Batch A: **S7-L2-4.1 … 4.19 = 19 checkpoints** in `design/backend/auth-security/auth-detail.json`, plus handoff **HO-S5-03**. Several are "adapted" or "n/a (reason)" because the engine accepts no JWT and runs no sessions — judge each reason. Check Google facts (lifetimes, scopes, redirect rules) against Google's public documentation where you can.
Counts total 25. Last line `TAG: BE-CHECKLIST-B8A <…>` (AGY) or `TAG: BE-CHECKLIST-B8A-OC <…>` (OpenCode). Deliver to t29f.

## 5. Batch A round 2 (4 ids) + pass 2 batch B — authorization
Round 2 (commit `0cb5bc0b`): pass 1 re-check closed by both (6/6). Batch A: AGY FAIL (4.2 REAL); OpenCode PASS-WITH-MINORS (4.7 MINOR; note 4.19). Fixes: 4.2 a lost grant clears `app_settings.is_drive_connected` through OauthService (R21) so `Prefs.driveConnected` turns false; 4.7 logs carry the operationId, never the URL; 4.16 names `secrets.token_urlsafe(48)`; 4.19 evidence note. AGY's note on the outline's inputs label is recorded as accepted (`auth-detail.json` round_1).
Re-check **S7-L2-4.2, 4.7, 4.16, 4.19**.
Batch B: **S7-L3-5.1 … 5.11 = 11 checkpoints** in `auth-detail.json`, plus handoff **HO-S5-04**.
Counts total 15. Last line `TAG: BE-CHECKLIST-B8B <…>` (AGY) or `TAG: BE-CHECKLIST-B8B-OC <…>` (OpenCode). Deliver to t29f.

## 6. Batch B round 2 (3 ids) + pass 2 batch C — abuse, secrets & transport
Batch B (commit `94e5a339`): AGY PASS-WITH-MINORS (5.3, 5.7, 5.8; status line); OpenCode PASS-WITH-MINORS (5.3). Fixes: 5.3 cites SEC-09 + layers-detail S3-L2-3.3 and hands the missing never_in_body items to Stage 7 (**HO-S5-05**); the same citation in layers-detail S3-L2-3.3 corrected (**CX-S5-2**, layers-detail 1.3.10); 5.7 names lock_timeout; 5.8 names the state check on oauthCallback only; status line updated.
Re-check **S7-L3-5.3, 5.7, 5.8**.
Batch C: **S7-L4-6.1 … 6.18 = 18 checkpoints** in `auth-detail.json`. Many are n/a (no passwords, cookies, accounts or OTPs) — judge each reason. Check 6.5 (CORS / DNS rebinding reasoning), 6.9 (headers), 6.12 (debug off), 6.13 (scans) against the Security Plan and api-detail.
Counts total 21. Last line `TAG: BE-CHECKLIST-B8C <…>` (AGY) or `TAG: BE-CHECKLIST-B8C-OC <…>` (OpenCode). Deliver to t29f.

## 7. Pass 2 batch D — verify & ship (and gate)
Batch C (commit `c17f87d4`): PASS 21/21 from both; nothing to re-check.
Batch D: **S7-L5-7.1 … 7.21 = 21 checkpoints** in `auth-detail.json`, plus new files `auth/incident-runbook.json` (7.9) and `auth/pass2-review.json` (7.21 — check it against this brief and the replies you sent), and handoff **HO-S5-06**. 7.13–7.20 are "checked absent" — verify each against the record and git (7.20: lock `949eabfa` before the first pass 2 commit `0cb5bc0b`; locked files unchanged).
Counts total 21. Last line `TAG: BE-CHECKLIST-B8D <…>` (AGY) or `TAG: BE-CHECKLIST-B8D-OC <…>` (OpenCode). Deliver to t29f.
