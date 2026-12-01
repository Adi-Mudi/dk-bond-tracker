---
id: FEAT-189
title: Scope pills with counts
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 608a6650d1bd12c2d69f0e2832195660eb7b8dd49daf78a66588e6834222947d
---
# Feature: Scope pills with counts
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-189):** Deliver Scope pills with counts for Search · Field exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · Field.
## 2. Acceptance Criteria
- **AC-01** (→ SE-F2): Given any search screen; When pills render; Then four pills render fully visible below the field (no clipping/overlap): All always shows its count (e.g. All (0) / All (4)); Portfolio / Watchlist / Goals show (n) counts when they have matches, and render without a count when zero — All is active by default
- **AC-02** (→ SE-F2): Given the user switches scope; When a non-All pill is tapped; Then query text stays; counts and results update to that entity
- **2.5 note (unhappy paths):** N/A — SE-F2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-F2):** Scope pills SHALL filter results by entity with live counts: All, Portfolio, Watchlist, Goals — All active by default; changing scope keeps the query and updates counts.
- **Scene (four pills):** All/Portfolio/Watchlist/Goals render fully visible below the field with no clipping or overlap.
- **Scene (all default):** All is active by default and always shows its count (All (0) / All (4)).
- **Scene (zero count):** Portfolio/Watchlist/Goals show (n) with matches and render without a count when zero.
- **Scene (switch):** tapping a non-All pill keeps the query text and updates counts and results to that entity.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Scope pills with counts in Search · Field; no schema change.
- **4.4 Dependents:** components cited by FCM: Q2 Scope Pill (count).
- **4.5 Clients of contract:** the locked design file for Search · Field is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-189 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user reads four scope pills below the field and taps one to filter results while the query text stays.
**Starting state (5.2):** Search open; All active by default with its count shown.
**Finished (5.3):** Active pill matches the entity scope; counts and results updated; query preserved.
**Alternates (5.4):** Tapping All restores the full result set with the same query.
**Branch rule (5.5):** Pill tap switches scope only — query text never resets.
**Error paths (5.7–5.10):** Scope with zero matches hides its count and shows the empty result state for that scope.
**Boundaries (5.8):** All always shows a count; Portfolio/Watchlist/Goals show (n) with matches and no count at zero; all four pills fully visible (no clipping/overlap).
**States (5.11):** All-active / entity-active / zero-count.
**End states (5.18):** filtered-results; or all-restored; or empty-scope.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-F2 → **TC-SE-F2** (LOCAL, planned): four pills render fully visible below the field (no clipping/overlap): All always shows its count (e.g. All (0) / All (4)); Portfolio / Watchlist / Goals show (n) counts when they have matches, and render without a count when zero — All is active by default | THEN: query text stays; counts and results update to that entity

## 8. Test Cases
### TC-SE-F2 (AC-01)
**Given** any search screen.
**When** pills render.
**Then** four pills render fully visible below the field (no clipping/overlap): All always shows its count (e.g. All (0) / All (4)); Portfolio / Watchlist / Goals show (n) counts when they have matches, and render without a count when zero — All is active by default.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-SE-F2 (AC-02)
**Given** the user switches scope.
**When** a non-All pill is tapped.
**Then** query text stays; counts and results update to that entity.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-189-scope-pills-with-counts.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need scope pills with counts so that field behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · Field — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-189 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-189-scope-pills-with-counts.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
