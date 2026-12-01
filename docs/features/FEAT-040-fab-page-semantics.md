---
id: FEAT-040
title: FAB page semantics
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 07bed1d1644336a0c359e09fe0472ba3650ea7045cc8c7afcb5865d5d9e39354
---
# Feature: FAB page semantics
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-040):** Deliver FAB page semantics for Watchlist · first open exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · first open.
## 2. Acceptance Criteria
- **AC-01** (→ WL-G3): Given each page's FAB; When tapped; Then the correct form for that page opens
- **2.5 note (unhappy paths):** N/A — WL-G3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-G3):** FAB route logic SHALL differ per page (Add Bond versus Goal form).
- **Scene (routing):** FAB target is page-specific (Add Bond on Dashboard/Portfolio/Watchlist; Goal create on Goals).
- **Scene (hidden):** FAB hidden on More, inner screens, and open forms.
- **Scene (position):** right:16 bottom:104 clears the bottom nav on every list destination.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of FAB page semantics in Watchlist · first open; no schema change.
- **4.4 Dependents:** components cited by FCM: FAB + (create).
- **4.5 Clients of contract:** the locked design file for Watchlist · first open is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-040 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** On a list destination the FAB is visible; tapping it opens that page’s create flow (Add Bond / Goal) at the defined position clearing the bottom nav.
**Starting state (5.2):** User on Dashboard, Portfolio, or Watchlist (list destination); shell contract active.
**Finished (5.3):** Correct create flow opens for the page; FAB never overlaps the bottom nav.
**Alternates (5.4):** Goals destination opens the Goal create flow; More/inner/form screens hide the FAB.
**Branch rule (5.5):** FAB target routes by current destination; hidden where prohibited.
**Error paths (5.7–5.10):** Create-flow open failure shows the standard error with retry; FAB remains available.
**Boundaries (5.8):** Exactly one FAB per screen; position right:16 bottom:104; 56px diameter.
**States (5.11):** visible / hidden / pressed / flow-open.
**End states (5.18):** flow-opened; or flow-cancelled returning to list; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-G3 → **TC-WL-G3** (LOCAL, planned): the correct form for that page opens

## 8. Test Cases
### TC-WL-G3 (AC-01)
**Given** each page's FAB.
**When** tapped.
**Then** the correct form for that page opens.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-040-fab-page-semantics.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need fab page semantics so that first open behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · first open — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-040 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-040-fab-page-semantics.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH6-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
