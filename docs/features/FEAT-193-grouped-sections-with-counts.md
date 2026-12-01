---
id: FEAT-193
title: Grouped sections with counts
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 9ba94327215b87586b166d9be60bc60961f0e018b884ffc4df0af26598937336
---
# Feature: Grouped sections with counts
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-193):** Deliver Grouped sections with counts for Search · Results exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · Results.
## 2. Acceptance Criteria
- **AC-01** (→ SE-R2): Given the query Tata matches 4 items; When results render; Then sections appear in order: PORTFOLIO HOLDINGS (2) DIRECT DEMAT, WATCHLIST CANDIDATES (1) MONITORED, LINKED FINANCIAL GOALS (1) ALLOCATION
- **2.5 note (unhappy paths):** N/A — SE-R2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-R2):** Results SHALL be grouped by entity with section headers and counts: Portfolio Holdings, Watchlist Candidates, Linked Financial Goals.
- **Scene (section order):** PORTFOLIO HOLDINGS, WATCHLIST CANDIDATES, LINKED FINANCIAL GOALS in that order.
- **Scene (counts):** example query Tata renders PORTFOLIO HOLDINGS (2) DIRECT DEMAT, WATCHLIST CANDIDATES (1) MONITORED, LINKED FINANCIAL GOALS (1) ALLOCATION.
- **Scene (empty section):** a section with zero matches is hidden, not shown as (0).
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Grouped sections with counts in Search · Results; no schema change.
- **4.4 Dependents:** components cited by FCM: Q4 Result Group Header.
- **4.5 Clients of contract:** the locked design file for Search · Results is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-193 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user reads grouped results in section order with headers and counts.
**Starting state (5.2):** Query with matches across one or more entities.
**Finished (5.3):** Sections render in order PORTFOLIO HOLDINGS, WATCHLIST CANDIDATES, LINKED FINANCIAL GOALS — each present section shows its (n) count and category tag (DIRECT DEMAT / MONITORED / ALLOCATION).
**Alternates (5.4):** A query matching only one entity shows only that section.
**Branch rule (5.5):** Section with zero matches is hidden; all non-empty sections keep the fixed order.
**Error paths (5.7–5.10):** Grouping failure → defined error with retry; sections never silently drop.
**Boundaries (5.8):** 0 / 1 / many per section; example query Tata yields (2) / (1) / (1).
**States (5.11):** grouped / single-section / empty.
**End states (5.18):** grouped-results-shown; or empty-result.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-R2 → **TC-SE-R2** (LOCAL, planned): sections appear in order: PORTFOLIO HOLDINGS (2) DIRECT DEMAT, WATCHLIST CANDIDATES (1) MONITORED, LINKED FINANCIAL GOALS (1) ALLOCATION

## 8. Test Cases
### TC-SE-R2 (AC-01)
**Given** the query Tata matches 4 items.
**When** results render.
**Then** sections appear in order: PORTFOLIO HOLDINGS (2) DIRECT DEMAT, WATCHLIST CANDIDATES (1) MONITORED, LINKED FINANCIAL GOALS (1) ALLOCATION.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-193-grouped-sections-with-counts.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need grouped sections with counts so that results behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · Results — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-193 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-193-grouped-sections-with-counts.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
