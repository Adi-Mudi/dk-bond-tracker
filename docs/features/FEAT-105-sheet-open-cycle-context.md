---
id: FEAT-105
title: Sheet open + cycle context
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: b80d27bc5af8024410bf233cf67852ebe8427c6b5bb71069dd5952a4e074f209
---
# Feature: Sheet open + cycle context
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-105):** Deliver Sheet open + cycle context for Portfolio · Payment Edit exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Portfolio · Payment Edit.
## 2. Acceptance Criteria
- **AC-01** (→ PF-E1): Given matrix cell tapped; When sheet opens; Then header shows cycle number, scheduled gross and expected net
- **2.5 note (unhappy paths):** N/A — PF-E1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (PF-E1):** The Payment Edit sheet SHALL open from a matrix cell showing cycle context: Cycle #N · Scheduled Gross (Expected Net).
- **Scene (open context):** sheet opens with bond/period context pre-filled and visible.
- **Scene (close):** close dismisses with no data written.
- **Scene (re-open):** re-open after cancel shows values as left per entry-preservation rule.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Sheet open + cycle context in Portfolio · Payment Edit; no schema change.
- **4.4 Dependents:** components cited by FCM: F13 Payment Edit sheet · F8 Cell-selected banner.
- **4.5 Clients of contract:** the locked design file for Portfolio · Payment Edit is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-105 row).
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
- PF-E1 → **TC-PF-E1** (LOCAL, planned): header shows cycle number, scheduled gross and expected net

## 8. Test Cases
### TC-PF-E1 (AC-01)
**Given** matrix cell tapped.
**When** sheet opens.
**Then** header shows cycle number, scheduled gross and expected net.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-105-sheet-open-cycle-context.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need sheet open + cycle context so that payment edit behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Portfolio · Payment Edit — locked design: `frontend/confirmed/portfolio/portfolio_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-105 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-105-sheet-open-cycle-context.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH9-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
