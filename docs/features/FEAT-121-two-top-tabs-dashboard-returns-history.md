---
id: FEAT-121
title: Two top tabs (Dashboard \| Returns History)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 699ba445a924128c3b11f8122088484173dd6ad7f291938a0c484be0ccb2c905
---
# Feature: Two top tabs (Dashboard \| Returns History)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-121):** Deliver Two top tabs (Dashboard \| Returns History) for Dashboard · App shell exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Dashboard · App shell.
## 2. Acceptance Criteria
- **AC-01** (→ DB-A2): Given the Dashboard root screen; When it is rendered; Then a segmented control shows Dashboard (active, filled) and Returns History; tapping Returns History switches to the Returns History view (window 02)
- **AC-02** (→ DB-A2): Given the Returns History / Cashflow screens (windows 02-03); When they are rendered; Then the top-level pair is replaced by the Ledger | Cashflow sub-tabs (FEAT-131); no duplicate top tab row is shown
- **2.5 note (unhappy paths):** N/A — DB-A2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (DB-A2):** The dashboard root (window 01) SHALL present two top-level tabs — Dashboard | Returns History — with Dashboard active by default; the tab pair SHALL appear on the Dashboard root only.
- **Scene (two tabs):** Dashboard | Returns History render as the top-level pair on the dashboard root.
- **Scene (default):** default active tab = Dashboard.
- **Scene (switch):** switching preserves each tab state; Returns History opens the Ledger|Cashflow sub-view.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Two top tabs (Dashboard \| Returns History) in Dashboard · App shell; no schema change.
- **4.4 Dependents:** components cited by FCM: KIT33 Segmented control (tabs).
- **4.5 Clients of contract:** the locked design file for Dashboard · App shell is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-121 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the dashboard root the user sees the top tabs Dashboard | Returns History (default Dashboard); switching opens Returns History with its Ledger|Cashflow sub-tabs.
**Starting state (5.2):** Dashboard root; app shell contract active; default tab Dashboard.
**Finished (5.3):** Active tab content fully rendered — dashboard overview, or Returns History with Ledger (default) | Cashflow sub-view.
**Alternates (5.4):** Returns History → Ledger (default) or Cashflow sub-view; bottom nav switches destinations without losing tab choice per area rule.
**Branch rule (5.5):** Top-tab selection swaps root content; sub-tab selection swaps Ledger vs Cashflow content only.
**Error paths (5.7–5.10):** Content load failure shows retry inside the content zone; chrome and tabs stay intact.
**Boundaries (5.8):** Zero data → per-view empty states; chip/count rows render zeros correctly.
**States (5.11):** dashboard-view / returns-ledger / returns-cashflow / error.
**End states (5.18):** view-rendered; or sub-view-switched; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- DB-A2 → **TC-DB-A2** (LOCAL, planned): a segmented control shows Dashboard (active, filled) and Returns History; tapping Returns History switches to the Returns History view (window 02)

## 8. Test Cases
### TC-DB-A2 (AC-01)
**Given** the Dashboard root screen.
**When** it is rendered.
**Then** a segmented control shows Dashboard (active, filled) and Returns History; tapping Returns History switches to the Returns History view (window 02).
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-DB-A2 (AC-02)
**Given** the Returns History / Cashflow screens (windows 02-03).
**When** they are rendered.
**Then** the top-level pair is replaced by the Ledger | Cashflow sub-tabs (FEAT-131); no duplicate top tab row is shown.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-121-two-top-tabs-dashboard-returns-history.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need two top tabs (dashboard \| returns history) so that app shell behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Dashboard · App shell — locked design: `frontend/confirmed/dashboard/dashboard_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-121 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-121-two-top-tabs-dashboard-returns-history.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH10 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
