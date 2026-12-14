# Checklist audit · Stage 6 Integrations — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1–5 are complete and audited clean; their gates are PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 6 = checklist subtab 8 "Backend Integrations" (141 checkpoints). Pass 1 = group 1 (1.1–1.16) + walkthrough 2.1 and lock 2.2; pass 2 (groups 3–14) only after the lock. Signatures are PROVISIONAL under the delegation — judge the records, not the absence of a final signature.
Print the checkpoints: `python3 -B design/backend/checklist-audit/show_batch.py 8`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.
Context: a phone app with no server; the engine pulls from 11 public Indian bond / rating / regulatory sites (no APIs contracts, no keys), GitHub Releases (update check) and Google (opt-in OAuth + Gmail). Approved vendor contract: `contracts/third_party_contract.json`. Security Plan (read-only reference): `legacy/pre-professional/docs/planning/dk_bond_tracker_security_plan_v1.json`.

## 1. Pass 1 — audit now
**S8-L1-1.1 … 1.16 and S8-L1-2.1 (this audit is the walkthrough: back-end lead = the author, security reviewer = AGY, plus OpenCode) = 17 checkpoints.** Records: `design/backend/integrations/integration-outline.json` (inventory, checkpoints, decisions D6-1…D6-5) and `design/backend/adr/0007-integrations-wrappers-pull-gmail-api.json`. Check every claim against the third-party contract, `design/backend/inputs/inputs.json` (integrations, DS-01…06), `design/backend/service-layer-plan.json` (gateways), `design/db/schema.sql`, the Security Plan, and the Stage 5 handoffs HO-S5-01…03 in `design/backend/auth/auth-detail.json` / `auth-outline.json`.
Also judge: corrections **CX-S6-1** (`async/async-catalog.json` feedbackOutboxRelay and `async/async-detail.json` — Gmail API for both feedback routes; no attempt counted without a grant) and **CX-S6-2** (async-catalog midnightJobRun runs the revoke retry); handoff **HO-S6-01**; open item **OI-S6-01**; and whether D6-1…D6-5 really resolve HO-S5-01…03. Vendor facts (status pages, versioning, Google client types) may be checked against public documentation.
Do not audit 2.2–2.4 or groups 3+ yet.

## 2. How to judge
PASS = the record answers the checkpoint for this system with evidence that exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 17). 5. Last line exactly: `TAG: BE-CHECKLIST-B9P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B9P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.
