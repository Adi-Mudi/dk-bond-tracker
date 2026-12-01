---
id: FEAT-146
title: Detail actions (View Returns History / Back to Dashboard)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 4627a4369518264743f254613f94fd85b56c895d7de7df6b4285d4ec9727b1a4
---
# Feature: Detail actions (View Returns History / Back to Dashboard)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-146):** Deliver Detail actions (View Returns History / Back to Dashboard) for Dashboard · Holding Detail (04) exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Dashboard · Holding Detail (04).
## 2. Acceptance Criteria
- **AC-01** (→ DB-D5): Given Holding Detail is opened; When the action area renders; Then primary filled button View Returns History sits above outlined button Back to Dashboard; both full-width, tappable targets ≥48dp
- **2.5 note (unhappy paths):** N/A — DB-D5 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (DB-D5):** The Holding Detail screen SHALL offer two stacked actions: primary View Returns History, secondary Back to Dashboard.
- **Scene (primary):** View Returns History opens the returns view.
- **Scene (secondary):** Back to Dashboard returns to dashboard root.
- **Scene (both):** both actions ≥48px and reachable without scroll at 412dp.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Detail actions (View Returns History / Back to Dashboard) in Dashboard · Holding Detail (04); no schema change.
- **4.4 Dependents:** components cited by FCM: D14 Detail Action Stack · E8 Buttons.
- **4.5 Clients of contract:** the locked design file for Dashboard · Holding Detail (04) is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-146 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From holdings or matrix the user opens Bond Detail, reads returns overview and facts, and navigates back with prior state preserved.
**Starting state (5.2):** Target bond exists; opened from row tap (FEAT-093) or matrix push-nav (FEAT-100).
**Finished (5.3):** Detail fully rendered (returns overview, facts, audit); back restores parent list/matrix position.
**Alternates (5.4):** Actions on detail open payment edit or share flows per area rules; refresh re-reads bond data.
**Branch rule (5.5):** Entry source (row vs matrix) determines the back target.
**Error paths (5.7–5.10):** Bond load failure shows retry; unknown ISIN shows not-found with back path.
**Boundaries (5.8):** Bond with zero payments shows empty returns section; many payments paginate per area rule.
**States (5.11):** loading / populated / empty-returns / error / not-found.
**End states (5.18):** back-to-parent; or action-completed; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- DB-D5 → **TC-DB-D5** (LOCAL, planned): primary filled button View Returns History sits above outlined button Back to Dashboard; both full-width, tappable targets ≥48dp

## 8. Test Cases
### TC-DB-D5 (AC-01)
**Given** Holding Detail is opened.
**When** the action area renders.
**Then** primary filled button View Returns History sits above outlined button Back to Dashboard; both full-width, tappable targets ≥48dp.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-146-detail-actions-view-returns-history-back-to-dashboard.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need detail actions (view returns history / back to dashboard) so that holding detail (04) behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Dashboard · Holding Detail (04) — locked design: `frontend/confirmed/dashboard/dashboard_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-146 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-146-detail-actions-view-returns-history-back-to-dashboard.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH13-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
