---
id: FEAT-113
title: Exit handling
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: a5ad8e4f50b428633d3ad814ef61c5110bf3e6efd444fae8f798aa42a137c4c4
---
# Feature: Exit handling
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-113):** Deliver Exit handling for Portfolio · Payment Edit exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Portfolio · Payment Edit.
## 2. Acceptance Criteria
- **AC-01** (→ PF-E9): Given payment sheet in exit mode; When user fills exit remarks; Then exit save requires the remark; a regular payment cannot save while exit mode is active
- **2.5 note (unhappy paths):** N/A — PF-E9 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (PF-E9):** Exit handling SHALL require Exit Remarks (e.g. Issuer Call Option) and be mutually exclusive with a regular payment save.
- **Scene (dirty exit):** exiting a dirty form follows the defined keep/discard rule; never silent partial write.
- **Scene (clean exit):** clean form exits with no prompt.
- **Scene (mid-save exit):** app close during save leaves either committed or uncommitted state per idempotency rule — never a half record.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Exit handling in Portfolio · Payment Edit; no schema change.
- **4.4 Dependents:** components cited by FCM: F20 Exit remarks block · E9 Text Input.
- **4.5 Clients of contract:** the locked design file for Portfolio · Payment Edit is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-113 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the payout matrix the user opens Payment Edit with cycle context pre-filled, enters amount/type/date/remarks, watches the breakdown compute, saves, and returns with the cell updated.
**Starting state (5.2):** Target bond and period exist; sheet opened from matrix cell or row with context captured.
**Finished (5.3):** Payment saved once; matrix cell state and TOTAL INFLOW updated; sheet closed.
**Alternates (5.4):** Cancel closes with zero change; cycle navigation moves between periods keeping valid entered values.
**Branch rule (5.5):** TDS toggle recomputes the breakdown (interest-only rule); payment type changes visible fields.
**Error paths (5.7–5.10):** Invalid amount/date/missing required remarks show inline errors; save failure keeps all values with retry.
**Boundaries (5.8):** Amount ≥ minimum per rule; TDS on/off both valid; credit date within allowed range; ≥1 remark chip required to save.
**States (5.11):** open / editing / validation-error / computing / saving / saved / closed.
**End states (5.18):** saved-and-reflected; or cancelled-unchanged; or error-with-values-kept.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- PF-E9 → **TC-PF-E9** (LOCAL, planned): exit save requires the remark; a regular payment cannot save while exit mode is active

## 8. Test Cases
### TC-PF-E9 (AC-01)
**Given** payment sheet in exit mode.
**When** user fills exit remarks.
**Then** exit save requires the remark; a regular payment cannot save while exit mode is active.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-113-exit-handling.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need exit handling so that payment edit behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Portfolio · Payment Edit — locked design: `frontend/confirmed/portfolio/portfolio_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-113 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-113-exit-handling.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH10 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
