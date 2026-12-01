---
id: FEAT-069
title: Linked bonds (with links)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: b8e4f4caad11d672bdd8ede27b119d6658bf29e04a8d34484dcebd7db6a6f636
---
# Feature: Linked bonds (with links)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-069):** Deliver Linked bonds (with links) for Goals exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Goals.
## 2. Acceptance Criteria
- **AC-01** (→ GL-22): Given linked bonds exist; When row viewed then tapped; Then total interest (e.g. ₹1,42,500) shown; tap opens detail
- **2.5 note (unhappy paths):** N/A — GL-22 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (GL-22):** Each linked-bond row SHALL show total interest received (not monthly) and open the bond detail on tap (FR9, AC6).
- **Scene (row fields):** each linked-bond row shows total interest received (not monthly).
- **Scene (tap):** tapping the row opens the bond detail.
- **Scene (total):** displayed interest is the total, never a monthly figure.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Linked bonds (with links) in Goals; no schema change.
- **4.4 Dependents:** components cited by FCM: G9 Linked Bonds card · G10 Linked Bond Row (→).
- **4.5 Clients of contract:** the locked design file for Goals is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-069 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user taps Details on a goal card and reads the detail view with Saved so far, rail, derivation rows, and linked bonds.
**Starting state (5.2):** Goal exists; entered from the list via Details (list scroll position held).
**Finished (5.3):** Detail shows Saved so far + unlabelled rail (never target or %), month-wise rows (Month, Target, Invested, Returns, Running Total dim), linked-bond rows with total interest; missed banner when applicable.
**Alternates (5.4):** Back (button or edge-swipe) returns to the list with position intact.
**Branch rule (5.5):** Missed months → banner shown; zero missed → no banner; zero linked bonds → empty-linked variant.
**Error paths (5.7–5.10):** Load failure → defined error with retry; back still works.
**Boundaries (5.8):** 0 / 1 / many rows; long names wrap; amounts respect hide-amounts eye.
**States (5.11):** loaded / banner-shown / empty-linked / error.
**End states (5.18):** back-to-list; or bond-opened; or edit-opened; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- GL-22 → **TC-GL-22** (LOCAL, planned): total interest (e.g. ₹1,42,500) shown; tap opens detail

## 8. Test Cases
### TC-GL-22 (AC-01)
**Given** linked bonds exist.
**When** row viewed then tapped.
**Then** total interest (e.g. ₹1,42,500) shown; tap opens detail.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-069-linked-bonds-with-links.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need linked bonds (with links) so that goals behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Goals — locked design: `frontend/confirmed/goals/goals_single_page_base.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-069 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-069-linked-bonds-with-links.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH23 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
