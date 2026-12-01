---
id: FEAT-098
title: Cell tap → Payment Edit
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: b650873a876d5588bba1196157ccec4fc94af1d0d0352ba34037cee14910798c
---
# Feature: Cell tap → Payment Edit
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-098):** Deliver Cell tap → Payment Edit for Portfolio · Payout exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Portfolio · Payout.
## 2. Acceptance Criteria
- **AC-01** (→ PF-P4): Given payout matrix; When a cell is tapped; Then Payment Edit opens and its banner names the selected issuer and month
- **2.5 note (unhappy paths):** N/A — PF-P4 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (PF-P4):** Tapping a cell SHALL open the Payment Edit sheet with the cell context (Cell selected: issuer · month).
- **Scene (prefill):** Payment Edit opens prefilled with the cell’s bond/period.
- **Scene (save):** save returns to the matrix with the cell state updated.
- **Scene (cancel):** cancel returns with no change to the cell.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Cell tap → Payment Edit in Portfolio · Payout; no schema change.
- **4.4 Dependents:** components cited by FCM: F6 Matrix cell · F13 Payment Edit sheet · F8 Cell-selected banner.
- **4.5 Clients of contract:** the locked design file for Portfolio · Payout is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-098 row).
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
- PF-P4 → **TC-PF-P4** (LOCAL, planned): Payment Edit opens and its banner names the selected issuer and month

## 8. Test Cases
### TC-PF-P4 (AC-01)
**Given** payout matrix.
**When** a cell is tapped.
**Then** Payment Edit opens and its banner names the selected issuer and month.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-098-cell-tap-payment-edit.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need cell tap → payment edit so that payout behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Portfolio · Payout — locked design: `frontend/confirmed/portfolio/portfolio_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-098 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-098-cell-tap-payment-edit.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH8-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
