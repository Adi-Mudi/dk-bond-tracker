---
id: FEAT-139
title: Month summary row (payouts, inflow, TDS)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 20620b12f72b6e5e57a015e335a54ec1cde223c64c96580003f3dc23cd41de0a
---
# Feature: Month summary row (payouts, inflow, TDS)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-139):** Deliver Month summary row (payouts, inflow, TDS) for Dashboard · Cashflow (03) exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Dashboard · Cashflow (03).
## 2. Acceptance Criteria
- **AC-01** (→ DB-C3): Given December 2026 is selected; When the breakdown renders; Then summary row shows December 2026 · 2 payouts · Inflow ₹ 44,237 · (TDS -₹ 3,280)
- **AC-02** (→ DB-C3): Given a different month chip is selected; When the breakdown re-renders; Then summary row and payout rows show only that month's data (Q7 ruling)
- **2.5 note (unhappy paths):** N/A — DB-C3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (DB-C3):** The Cashflow view SHALL show a month summary row: month, payout count, inflow total, and TDS total for the selected month.
- **Scene (summary math):** N payouts, Inflow, and TDS totals equal the sum of that month’s payout rows.
- **Scene (mask):** summary amounts honor hide-amounts toggle.
- **Scene (single payout):** 1-payout month renders N=1 correctly.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Month summary row (payouts, inflow, TDS) in Dashboard · Cashflow (03); no schema change.
- **4.4 Dependents:** components cited by FCM: D9 Month Summary Row.
- **4.5 Clients of contract:** the locked design file for Dashboard · Cashflow (03) is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-139 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From Returns History (Cashflow sub-view) the user reads the rhythm card, picks a month chip, reads the month summary and payout rows (date + company + status + amount), and can open the complete schedule.
**Starting state (5.2):** Cashflow sub-view active; default month chip = current per design (December 2026).
**Finished (5.3):** Rhythm metrics, summary row, and payout rows for the selected month all render; companies visible here by design.
**Alternates (5.4):** Another month chip re-renders summary + rows for that month; View Complete Schedule opens the schedule path.
**Branch rule (5.5):** Month chip selection is the primary branch; sub-tab chrome unchanged.
**Error paths (5.7–5.10):** Zero payouts for month → empty breakdown; load failure → retry.
**Boundaries (5.8):** 0/1/many payouts; inflow/TDS totals at 0; single payout month.
**States (5.11):** loading / empty-month / populated / error.
**End states (5.18):** month-viewed; or schedule-opened; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- DB-C3 → **TC-DB-C3** (LOCAL, planned): summary row shows December 2026 · 2 payouts · Inflow ₹ 44,237 · (TDS -₹ 3,280)

## 8. Test Cases
### TC-DB-C3 (AC-01)
**Given** December 2026 is selected.
**When** the breakdown renders.
**Then** summary row shows December 2026 · 2 payouts · Inflow ₹ 44,237 · (TDS -₹ 3,280).
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-DB-C3 (AC-02)
**Given** a different month chip is selected.
**When** the breakdown re-renders.
**Then** summary row and payout rows show only that month's data (Q7 ruling).
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-139-month-summary-row-payouts-inflow-tds.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need month summary row (payouts, inflow, tds) so that cashflow (03) behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Dashboard · Cashflow (03) — locked design: `frontend/confirmed/dashboard/dashboard_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-139 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-139-month-summary-row-payouts-inflow-tds.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH12-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
