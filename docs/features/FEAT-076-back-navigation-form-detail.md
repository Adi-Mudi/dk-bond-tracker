---
id: FEAT-076
title: Back navigation (form & detail)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 5988d42436e688f09d210cafb70f4f71f100b6df2440060546c802c068ae2295
---
# Feature: Back navigation (form & detail)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-076):** Deliver Back navigation (form & detail) for Goals exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Goals.
## 2. Acceptance Criteria
- **AC-01** (→ GL-29): Given values typed; When back used; Then all entries preserved
- **2.5 note (unhappy paths):** N/A — GL-29 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (GL-29):** Back SHALL preserve entered values on form and detail (edge-swipe = system back).
- **Scene (form back):** Back preserves entered values on the form.
- **Scene (detail back):** Back on detail returns to list with position intact.
- **Scene (system back):** edge-swipe equals system back with the same preservation.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Back navigation (form & detail) in Goals; no schema change.
- **4.4 Dependents:** components cited by FCM: E1 Top App Bar (shell nav).
- **4.5 Clients of contract:** the locked design file for Goals is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-076 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user opens the create or edit goal form, enters the four fields, and saves once back to the list.
**Starting state (5.2):** Form hidden until FAB or FORM tab (create) or Edit goal (edit, prefilled).
**Finished (5.3):** Exactly four inputs (name, start date, end date, amount ₹ monthly); total months and target auto-computed read-only; Save persists once via repository and returns to list.
**Alternates (5.4):** Back preserves entered values (edge-swipe = system back); edit cancel discards edits keeping the original goal.
**Branch rule (5.5):** Create → new goal appended; Edit → same goal updated (no duplicate); invalid input → defined validation message, Save blocked.
**Error paths (5.7–5.10):** Save failure → persistent strip with Retry; all entries preserved; double-tap creates exactly one goal.
**Boundaries (5.8):** Amount accepts positive rupee values; dates bound to valid range; empty required fields block Save.
**States (5.11):** empty-create / prefilled-edit / saving / error-retry.
**End states (5.18):** saved-to-list; or back-with-values; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- GL-29 → **TC-GL-29** (LOCAL, planned): all entries preserved

## 8. Test Cases
### TC-GL-29 (AC-01)
**Given** values typed.
**When** back used.
**Then** all entries preserved.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-076-back-navigation-form-detail.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need back navigation (form & detail) so that goals behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Goals — locked design: `frontend/confirmed/goals/goals_single_page_base.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-076 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-076-back-navigation-form-detail.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH23 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
