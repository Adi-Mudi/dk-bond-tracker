---
id: FEAT-096
title: Matrix cell states
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 305056ee28616f67e500a9fcf33a03a1edabfa58c24b3c09ea7882b7c1302028
---
# Feature: Matrix cell states
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-096):** Deliver Matrix cell states for Portfolio · Payout exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Portfolio · Payout.
## 2. Acceptance Criteria
- **AC-01** (→ PF-P2): Given payout matrix incl. matured rows; When cells render; Then each cell shows exactly one state — Due/Sched/Paid/Settled/— — with the correct colour; Paid shows ✓ + amount
- **2.5 note (unhappy paths):** N/A — PF-P2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (PF-P2):** Each matrix cell SHALL show one of: Due (red pill), Sched (date pill), Paid (green ✓ amount), Settled (grey), or — for no activity.
- **Scene (cell states):** paid / due / empty cells each have a distinct defined look with text, not color alone.
- **Scene (tap):** tapping an editable cell opens Payment Edit prefilled with that period.
- **Scene (locked cell):** non-editable cells show the locked/disabled affordance.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Matrix cell states in Portfolio · Payout; no schema change.
- **4.4 Dependents:** components cited by FCM: F6 Matrix cell.
- **4.5 Clients of contract:** the locked design file for Portfolio · Payout is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-096 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From portfolio the user opens PAYOUT DETAILS, reads the cashflow matrix with current-month-first columns, taps a cell, edits/saves a payment, and returns with totals updated.
**Starting state (5.2):** Portfolio payout tab with payout data; CY selector at current year.
**Finished (5.3):** Matrix renders; cell states correct; TOTAL INFLOW row equals the sum of visible cells; save reflected.
**Alternates (5.4):** CY selector switches year; cells without data show the empty state; deep link from matrix opens Bond Detail (FEAT-100).
**Branch rule (5.5):** Cell tap → Payment Edit prefilled; row/cell labels by state (paid/due/empty).
**Error paths (5.7–5.10):** Save failure keeps edits with retry; load failure shows retry inside content zone.
**Boundaries (5.8):** 0 payouts → empty state; 1 payout → single cell; many → full matrix; totals mask with privacy toggle.
**States (5.11):** loading / empty / populated / cell-editing / error.
**End states (5.18):** saved-payment; or year-switched; or detail-opened; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- PF-P2 → **TC-PF-P2** (LOCAL, planned): each cell shows exactly one state — Due/Sched/Paid/Settled/— — with the correct colour; Paid shows ✓ + amount

## 8. Test Cases
### TC-PF-P2 (AC-01)
**Given** payout matrix incl. matured rows.
**When** cells render.
**Then** each cell shows exactly one state — Due/Sched/Paid/Settled/— — with the correct colour; Paid shows ✓ + amount.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-096-matrix-cell-states.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need matrix cell states so that payout behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Portfolio · Payout — locked design: `frontend/confirmed/portfolio/portfolio_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-096 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-096-matrix-cell-states.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH8-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
