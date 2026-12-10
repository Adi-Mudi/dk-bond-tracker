# Stage gates — DK Bond Tracker database design

One record of every Database subtab gate: who signed, when, and the evidence. Gate rows signed here do not edit the locked records (their files stay hash-locked in `design/db/locks/`).

| Subtab gate | Status | Signed by · date | Evidence |
|---|---|---|---|
| Inputs · Path B (S3-15.14) | signed | Developer · 2026-12-10 | `inputs/inputs_baseline.md` §20; lock 01 v0.1.0 |
| Requirements Coverage (S4-18.1) | **signed** | Developer (product owner, tech lead) · 2026-12-11; data modeller db-claude lane · 2026-12-10 | `coverage/gate-signoff.md`; lock 02 v0.2.0 |
| Select (S5-11.11) | **signed** | Developer (product owner, tech lead) · 2026-12-10 | `conventions.md` §9 (data modeller signed there); lock 03 v0.1.0; checklist batch 3 PASS-WITH-MINORS |
| Conceptual (S6) | **signed** | Developer · 2026-12-11 | `conceptual/conceptual_design.md` §12.12; lock 04 v0.1.0 |
| Logical (S7-15.1) | **signed** | Developer · 2026-12-10 | Logical v0.6.2 (CR-007 pending), checker 0 errors; lock 05 v0.2.0 (CR-001 approved); checklist batch 5 PASS-WITH-MINORS |
| Physical (S8-12.1) + P7 freeze | **signed**; freeze approved, tag `v0.5.1-db-claude-physical` (the readiness checklist line written before this approval is superseded by this row) | Developer · 2026-12-10 | `physical/P7_review_freeze.md` §4; lock 06 v0.1.0; checklist batch 6 PASS-WITH-MINORS |
| Data Governance & Security (S9-13.11) | **signed** | Developer · 2026-12-10 | `governance/`; lock 07 v0.2.0 (CR-002 approved); checklist batch 7 PASS-WITH-MINORS |
| Operations & Resilience (S10-10.9) | **signed** | Developer · 2026-12-10 | `operations/`; lock 08 v0.2.0 (CR-002, CR-003, CR-005 approved); checklist batch 8 PASS-WITH-MINORS |
| Migrations (S11-8.16) | **signed** (Developer 2026-12-11); lock signed (CR-004, CR-005 approved); checklist batch 9 passed (AGY R2 PASS-WITH-MINORS) | Developer · 2026-12-10 (lock) | `migration-plan.md`; lock 09 v0.2.0 |
| Verification (S12) | **design-time GO** (batch 10 passed by AGY + OpenCode); build GO at build step 8 (`verification/go-live-plan.md`) | Developer · 2026-12-11 | `verification/` |
| Schema Lock (S13) | **LOCKED WITH CONDITIONS** — tag `db-baseline-1.1.0` (1.0.0 superseded by CR-008) | Developer · 2026-12-11 | — |

**CR-008 (approved by the Developer 2026-12-11 — "fix and give me the final design"):** `row_version` optimistic concurrency on the 14 editable tables (ADR-0008); Logical v0.7.0, Physical v0.6.0; baseline `db-baseline-1.1.0`.

**CR-007 (approved by the Developer 2026-12-11):** Logical v0.6.2 — the System area holds only `system:` tables under the updated checklist/checker (rule B16); lock 05 → v0.3.0. Checker 0 errors on all three levels.

**CR-006 (approved by the Developer 2026-12-11):** post-approval sweep of stale text found by the OpenCode rounds — locks 01, 02, 03, 04, 08, 09 bumped (conceptual §3 derived values marked, inputs IN-10 glossary pin + test count, freeze/§9 lines updated to the signed state, inventory cells explicit). No model change.

Change requests approved by the Developer on 2026-12-10: CR-001 (Logical v0.6.1 System-area tags), CR-002 (governance fixes), CR-003 (operations fixes), CR-004 (migration policy v1.1), CR-005 (Developer rulings: backup stale age and branch protection are outside the database design).

Open items by phase (not gate blockers for the design): on-device GO run and timed restore at build step 8; Liquibase CLI run on the first CI push; backend duties in the hand-over lists (`coverage/handover.md`, `physical/handover.md`, `governance/handover.md`, `operations/handover.md`, `migration-plan.md` M1–M7).
