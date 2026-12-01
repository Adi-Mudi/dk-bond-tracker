---
id: FEAT-092
title: Card row order + date format
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: f59f36890b693c703a4a6fb50a09be3f09938431052ad5855af462a967c6fc29
---
# Feature: Card row order + date format
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-092):** Deliver Card row order + date format for Portfolio · Holdings exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Portfolio · Holdings.
## 2. Acceptance Criteria
- **AC-01** (→ PF-H5): Given any holding card; When read left-to-right on the payout line; Then status pill appears before the date; date format is 15 Nov 2024 style
- **2.5 note (unhappy paths):** N/A — PF-H5 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (PF-H5):** Card rows SHALL place the status pill before the date; dates SHALL render as DD Mon YYYY.
- **Scene (row order):** card rows keep the locked order rule (priority/status sort); re-render never reshuffles unexpectedly.
- **Scene (date format):** all card dates render in the same format family (e.g. 18 Jan 2027); no mixed formats in one list.
- **Scene (boundary date):** single-digit days zero-padded consistently per format rule.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Card row order + date format in Portfolio · Holdings; no schema change.
- **4.4 Dependents:** components cited by FCM: F3 Holding card · F4 Payout block.
- **4.5 Clients of contract:** the locked design file for Portfolio · Holdings is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-092 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From portfolio the user filters holdings with chips, reads a holding card, and opens its detail or payout labels render correctly.
**Starting state (5.2):** Portfolio holdings populated; filter default All.
**Finished (5.3):** Filtered list matches chip; card anatomy complete; payout labels (MISSED/LAST) correct; status pills color+text.
**Alternates (5.4):** PAYOUT DETAILS tab shows the payout matrix/queue with block labels.
**Branch rule (5.5):** Filter chips change the visible set + Showing caption count; card tap opens detail.
**Error paths (5.7–5.10):** Zero matches after filter shows the empty-filter state; load failure shows retry.
**Boundaries (5.8):** 0 / 1 / many holdings; label logic at missed vs settled boundaries.
**States (5.11):** loading / empty / filtered / populated / error.
**End states (5.18):** filtered-view; or detail-opened; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- PF-H5 → **TC-PF-H5** (LOCAL, planned): status pill appears before the date; date format is 15 Nov 2024 style

## 8. Test Cases
### TC-PF-H5 (AC-01)
**Given** any holding card.
**When** read left-to-right on the payout line.
**Then** status pill appears before the date; date format is 15 Nov 2024 style.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-092-card-row-order-date-format.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need card row order + date format so that holdings behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Portfolio · Holdings — locked design: `frontend/confirmed/portfolio/portfolio_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-092 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-092-card-row-order-date-format.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH8-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
