---
id: FEAT-187
title: Bottom nav + content-mounted search (app-bar invariance)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 5e399b97eb4ff30829548db38ecb078f293a4098e4e102b8e9d95a42ea1a86bf
---
# Feature: Bottom nav + content-mounted search (app-bar invariance)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-187):** Deliver Bottom nav + content-mounted search (app-bar invariance) for Search · App shell exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · App shell.
## 2. Acceptance Criteria
- **AC-01** (→ SE-A2): Given any search screen; When it renders; Then standard brand top bar unchanged (app-bar invariance note present); bottom nav Dashboard/Portfolio/Watchlist/Goals/More with More active; FAB hidden
- **2.5 note (unhappy paths):** N/A — SE-A2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-A2):** Search SHALL mount in the dynamic content viewport preserving global app-bar invariance; bottom nav visible with More active.
- **Scene (invariance):** standard brand top bar unchanged on every search screen (app-bar invariance note present).
- **Scene (nav):** bottom nav Dashboard/Portfolio/Watchlist/Goals/More with More active.
- **Scene (fab):** FAB hidden on search.
- **Scene (viewport):** search content mounts in the dynamic content viewport, not inside the app bar.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Bottom nav + content-mounted search (app-bar invariance) in Search · App shell; no schema change.
- **4.4 Dependents:** components cited by FCM: E2 Bottom Nav · E1 Top App Bar (invariant).
- **4.5 Clients of contract:** the locked design file for Search · App shell is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-187 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From any screen with the app shell mounted, the bar/nav/FAB render per contract and the user reaches their destination.
**Starting state (5.2):** Flutter shell built from static_layout.html; any of the 5 destinations active.
**Finished (5.3):** Cluster/nav/FAB match contract (sync-first, 5-dest, teal FAB) with zero deviations.
**Alternates (5.4):** Back from an inner screen returns to the parent destination with state preserved (content-zone navigation).
**Branch rule (5.5):** Bottom-nav selection switches destination; More opens the secondary sheet.
**Error paths (5.7–5.10):** Shell chrome renders even when content errors — content error states never alter bar/nav order.
**Boundaries (5.8):** Cluster icons at badge 0 / 2 / 99+; FAB present/hidden states.
**States (5.11):** bar states: synced / syncing / failure-red; content states independent of chrome.
**End states (5.18):** destination reached; or back to parent; or content-error with shell intact.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-A2 → **TC-SE-A2** (LOCAL, planned): standard brand top bar unchanged (app-bar invariance note present); bottom nav Dashboard/Portfolio/Watchlist/Goals/More with More active; FAB hidden

## 8. Test Cases
### TC-SE-A2 (AC-01)
**Given** any search screen.
**When** it renders.
**Then** standard brand top bar unchanged (app-bar invariance note present); bottom nav Dashboard/Portfolio/Watchlist/Goals/More with More active; FAB hidden.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-187-bottom-nav-content-mounted-search-app-bar-invariance.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need bottom nav + content-mounted search (app-bar invariance) so that app shell behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · App shell — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-187 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-187-bottom-nav-content-mounted-search-app-bar-invariance.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
