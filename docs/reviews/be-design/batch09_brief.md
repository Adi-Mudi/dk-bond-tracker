# Checklist audit · Stage 6 Integrations — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1–5 are complete and audited clean; their gates are PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 6 = checklist subtab 8 "Backend Integrations" (141 checkpoints). Pass 1 = group 1 (1.1–1.16) + walkthrough 2.1 and lock 2.2; pass 2 (groups 3–14) only after the lock. Signatures are PROVISIONAL under the delegation — judge the records, not the absence of a final signature.
Print the checkpoints: `python3 -B docs/reviews/be-design/show_batch.py 8`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.
Context: a phone app with no server; the engine pulls from 11 public Indian bond / rating / regulatory sites (no APIs contracts, no keys), GitHub Releases (update check) and Google (opt-in OAuth + Gmail). Approved vendor contract: `contracts/third_party_contract.json`. Security Plan (read-only reference): `legacy/pre-professional/docs/planning/dk_bond_tracker_security_plan_v1.json`.

## 1. Pass 1 — audit now
**S8-L1-1.1 … 1.16 and S8-L1-2.1 (this audit is the walkthrough: back-end lead = the author, security reviewer = AGY, plus OpenCode) = 17 checkpoints.** Records: `design/backend/integrations/integration-outline.json` (inventory, checkpoints, decisions D6-1…D6-5) and `design/backend/adr/0007-integrations-wrappers-pull-gmail-api.json`. Check every claim against the third-party contract, `design/backend/inputs/inputs.json` (integrations, DS-01…06), `design/backend/service-layer-plan.json` (gateways), `design/db/schema.sql`, the Security Plan, and the Stage 5 handoffs HO-S5-01…03 in `design/backend/auth-security/auth-detail.json` / `auth-outline.json`.
Also judge: corrections **CX-S6-1** (`async/async-catalog.json` feedbackOutboxRelay and `async/async-detail.json` — Gmail API for both feedback routes; no attempt counted without a grant) and **CX-S6-2** (async-catalog midnightJobRun runs the revoke retry); handoff **HO-S6-01**; open item **OI-S6-01**; and whether D6-1…D6-5 really resolve HO-S5-01…03. Vendor facts (status pages, versioning, Google client types) may be checked against public documentation.
Do not audit 2.2–2.4 or groups 3+ yet.

## 2. How to judge
PASS = the record answers the checkpoint for this system with evidence that exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 17). 5. Last line exactly: `TAG: BE-CHECKLIST-B9P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B9P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Pass 1 round 2 (re-check) + pass 2 batch A — outbound calls
Round 1 (commit `2ae78f5a`): AGY FAIL (2.1 + CX-S6-1, D6-3 REAL); OpenCode FAIL (2.1; note 1.13). Fixes in commit `16e40615` (walkthrough findings W1–W4): CX-S6-1 reference → async-detail S6-L3-5.2 and the no-grant guard written into 5.2 (async-detail 1.3.4); D6-3 names the 'Desktop app' client type and verifies at the first build with OAuth code; 1.13 structure.json note; walkthrough record `integrations/pass1-walkthrough.json`; lock `locks/s8-integrations-pass1-v0.1.0.json`.
Re-check **S8-L1-1.13, 2.1, 2.2, 2.3, 2.4, CX-S6-1, D6-3** (2.3: first pass 2 commit after the lock commit; 2.4: locked files unchanged — hashes and `git log`).
Batch A: **S8-L2-3.1 … 3.19 = 19 checkpoints** in `design/backend/integrations/integration-detail.json`, plus handoff **HO-S6-02**. Check numbers against layers-detail S3-L3-6.10, the third-party contract (2_level_2), inputs DS-04/05, `design/db/schema.sql` (data_source, fetch_run, source_snapshot) and Stage 3/4 records.
Counts total 26. Last line `TAG: BE-CHECKLIST-B9A <…>` (AGY) or `TAG: BE-CHECKLIST-B9A-OC <…>` (OpenCode). Deliver to t29f.

## 5. Batch A round 2 (5 ids) + pass 2 batch B — webhooks and vendor change
Round 2 (commit `37601e96`): pass 1 re-check closed by both. Batch A: AGY FAIL (3.2, 3.17 REAL; 3.13 MINOR); OpenCode PASS-WITH-MINORS (notes 3.2, 3.11). Fixes: 3.2 one Gmail call per outbox attempt, Stage 4 async-detail 6.2 corrected (**CX-S6-3**, async-detail 1.3.5), interim caveat; 3.17 explicit allow-list of 16 hosts from the third-party contract (BSE, NSE two each); 3.13 bz2 catalogs; 3.11 note on the contract's 5xx. Self-caught: 3.3's breaker and Stage 4's per-source backoff both wrote data_source.next_retry_at with different timings — now one rule (Stage 4 formula; 24 h on a block).
Re-check **S8-L2-3.2, 3.3, 3.11, 3.13, 3.17** and CX-S6-3.
Batch B: **S8-L3-4.1 … 4.24 and S8-L4-5.1 … 5.13 = 37 checkpoints** in `integration-detail.json`, plus handoff **HO-S6-03** (DB lane: cache_hours seed vs DS-04). Most of group 4 is n/a (no webhooks in or out) — judge each reason and the outbound-mail analogues it points to.
Counts total 42. Last line `TAG: BE-CHECKLIST-B9B <…>` (AGY) or `TAG: BE-CHECKLIST-B9B-OC <…>` (OpenCode). Deliver to t29f.

## 6. Pass 2 batch C — probe, session, headless browser, crawl
Round 3 (commit `3403f691`): PASS 42/42 from both; nothing to re-check.
Batch C: **S8-L5-6.1 … 6.5, 7.1 … 7.6, 8.1 … 8.7, 9.1 … 9.4 = 22 checkpoints** in `integration-detail.json`. Check each source's fetch method (6.4) against the saved samples in `legacy/tests/bond_master/fixtures/` and the third-party vendor table; group 8 is n/a (no headless browser) — judge the reason; check 7.6's block classification against `source_snapshot.fetch_outcome` and 3.3.
Counts total 22. Last line `TAG: BE-CHECKLIST-B9C <…>` (AGY) or `TAG: BE-CHECKLIST-B9C-OC <…>` (OpenCode). Deliver to t29f.

## 7. Batch C round 2 (5 ids) + pass 2 batch D — extraction, validate & store, keep working
Batch C (commit `02b43379`): AGY FAIL (7.6 REAL); OpenCode FAIL (7.6 REAL; 6.5, 8.1 MINOR). Fixes: 7.6 maps each engine class to the schema's stored codes (fetch_outcome ok | notFound | timeout | error, last_error_code, fetch_run.error_code) and separates a single 429 (cooldown) from a block (third 429 in a run, 403, CAPTCHA, login wall); 3.3 and 3.4 aligned; 6.5 count (27 samples + blocked_page = 28); 8.1 no longer claims ADR-BE-0007 records it (that ADR is a locked pass 1 record).
Re-check **S8-L2-3.3, 3.4, S8-L5-6.5, 7.6, 8.1**.
Batch D: **S8-L5-10.1 … 10.5, 11.1 … 11.5, 12.1 … 12.6, 13.1 … 13.8 = 24 checkpoints** in `integration-detail.json`. Check every stored value against `design/db/schema.sql` (source_snapshot, fetch_run, bond_instrument, data_source) and the "adapted" reasons (no raw-page store, no quarantine table, no server).
Counts total 29. Last line `TAG: BE-CHECKLIST-B9D <…>` (AGY) or `TAG: BE-CHECKLIST-B9D-OC <…>` (OpenCode). Deliver to t29f.

## 8. Batch D round 2 (2 ids) + pass 2 batch E — operate & ship gate
Batch D (commit `150e9b89`): AGY PASS-WITH-MINORS (11.5, 12.5); OpenCode PASS-WITH-MINORS (11.5). Fixes: HO-S6-02 now lists fetch_summary, the source events, debug-artifact retention and the integration metrics; 12.5 cites inputs NFR-OBS-001.
Re-check **S8-L5-11.5, 12.5**.
Batch E: **S8-L6-14.1 … 14.19 = 19 checkpoints** in `integration-detail.json`, plus new files `integrations/integration-runbook.json` (14.3) and `integrations/pass2-review.json` (14.19 — check it against this brief and the replies you sent). Check 14.2 against `design/db/schema.sql` alert (alert_type, lengths) and 14.18 by git.
Counts total 21. Last line `TAG: BE-CHECKLIST-B9E <…>` (AGY) or `TAG: BE-CHECKLIST-B9E-OC <…>` (OpenCode). Deliver to t29f.
