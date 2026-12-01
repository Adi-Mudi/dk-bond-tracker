---
id: FEAT-190
title: No-recent zero state + helper
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: d7712874f9214553e1417a6d836038d505f83a9ba33da67b8b2ba4683f0e08b7
---
# Feature: No-recent zero state + helper
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-190):** Deliver No-recent zero state + helper for Search · First open exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · First open.
## 2. Acceptance Criteria
- **AC-01** (→ SE-E1): Given the user opens search with no history; When the screen renders; Then zero-state block shows history icon, headline No recent searches, helper Query corporate bonds, 12-digit ISIN codes (e.g. INE306N...), or mapped financial milestones
- **2.5 note (unhappy paths):** N/A — SE-E1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-E1):** First open SHALL show a calm zero state: No recent searches + helper describing what to query.
- **Scene (first open):** opening search with no history shows history icon + headline No recent searches + helper Query corporate bonds, 12-digit ISIN codes (e.g. INE306N...), or mapped financial milestones.
- **Scene (no results sections):** zero state renders without result groups.
- **Scene (after first query):** first real query replaces the zero state with results.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of No-recent zero state + helper in Search · First open; no schema change.
- **4.4 Dependents:** components cited by FCM: E12 Empty State.
- **4.5 Clients of contract:** the locked design file for Search · First open is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-190 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user opens search with no history and reads the calm zero state with its helper line.
**Starting state (5.2):** No prior queries stored; search opened for the first time (or history cleared).
**Finished (5.3):** Zero state fully rendered: history icon, headline No recent searches, helper Query corporate bonds, 12-digit ISIN codes (e.g. INE306N...), or mapped financial milestones.
**Alternates (5.4):** First query replaces the zero state with results; leaving search preserves history rules.
**Branch rule (5.5):** No history → zero state; any query → results or zero-result state.
**Error paths (5.7–5.10):** Zero state is not an error — no retry UI, no red styling.
**Boundaries (5.8):** One history item flips the screen to the recent/history rendering; helper text wraps without clipping.
**States (5.11):** zero / after-first-query.
**End states (5.18):** zero-shown; or first-query-results.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-E1 → **TC-SE-E1** (LOCAL, planned): zero-state block shows history icon, headline No recent searches, helper Query corporate bonds, 12-digit ISIN codes (e.g. INE306N...), or mapped financial milestones

## 8. Test Cases
### TC-SE-E1 (AC-01)
**Given** the user opens search with no history.
**When** the screen renders.
**Then** zero-state block shows history icon, headline No recent searches, helper Query corporate bonds, 12-digit ISIN codes (e.g. INE306N...), or mapped financial milestones.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-190-no-recent-zero-state-helper.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need no-recent zero state + helper so that first open behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · First open — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-190 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-190-no-recent-zero-state-helper.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
