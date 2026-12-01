---
id: FEAT-015
title: Interest Credit Day
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: c0c49315687f9511b7d0a972e9f41b7402ba2511a78a90d4e73076b382fdcba9
---
# Feature: Interest Credit Day
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-015):** Deliver Interest Credit Day for Watchlist · Add Bond form exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · Add Bond form.
## 2. Acceptance Criteria
- **AC-01** (→ WL-C8): Given Add Bond form opened after fetch; When the Interest Credit Day field renders; Then the field is readonly with an auto chip; no numeric entry is possible
- **2.5 note (unhappy paths):** N/A — WL-C8 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-C8):** Add Bond SHALL show Interest Credit Day as readonly AUTO (never user-entered; the separate Move credit-day 1-31 stays a Move-form field).
- **Scene (Add Bond readonly):** Interest Credit Day shows readonly AUTO — numeric entry rejected.
- **Scene (Move form):** the separate Move form exposes an editable 1–31 day field.
- **Scene (bounds):** values outside 1–31 rejected with inline error.
- **Scene (persistence):** day persists after save and re-open as the stored value.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Interest Credit Day in Watchlist · Add Bond form; no schema change.
- **4.4 Dependents:** components cited by FCM: E9 Text Input (readonly AUTO) · W6 Auto/You-Enter Chips.
- **4.5 Clients of contract:** the locked design file for Watchlist · Add Bond form is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-015 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the page entry state the user opens the Add Bond/Move form, fills valid values, saves, and returns with the record visible.
**Starting state (5.2):** Form hidden until FAB or ADD FORM tab; prior list state intact.
**Finished (5.3):** Saved record appears in the list; counts update; form resets.
**Alternates (5.4):** Cancel/Back collapses the form with entered values preserved per area rule.
**Branch rule (5.5):** FAB + opens Add Bond; ADD FORM tab reveals the same form; Move form opens from row actions.
**Error paths (5.7–5.10):** Validation failure shows inline error under the field; ISIN duplicate shows the duplicate banner; network/save failure shows retry message — form values kept.
**Boundaries (5.8):** Empty required fields block save; ISIN 12 chars; numeric fields reject non-numeric input where readonly.
**States (5.11):** hidden / open / partially filled / validation-error / saving / saved / collapsed.
**End states (5.18):** saved-and-listed; or collapsed-with-draft; or error-with-values-kept.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-C8 → **TC-WL-C8** (LOCAL, planned): the field is readonly with an auto chip; no numeric entry is possible

## 8. Test Cases
### TC-WL-C8 (AC-01)
**Given** Add Bond form opened after fetch.
**When** the Interest Credit Day field renders.
**Then** the field is readonly with an auto chip; no numeric entry is possible.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-015-interest-credit-day.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need interest credit day so that add bond form behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · Add Bond form — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-015 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-015-interest-credit-day.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH3-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
