---
id: FEAT-131
title: Ledger \| Cashflow sub-tabs
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 78009be3d8da7f99a92f0d6d4c6b4a98ed7aaeef60a25130ebb67b9af3bd3a8e
---
# Feature: Ledger \| Cashflow sub-tabs
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-131):** Deliver Ledger \| Cashflow sub-tabs for Dashboard · Returns History (02/03) exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Dashboard · Returns History (02/03).
## 2. Acceptance Criteria
- **AC-01** (→ DB-R1): Given the user opens Returns History from the Dashboard top tab; When the view loads; Then a segmented control shows Ledger (active) and Cashflow; switching sub-tabs swaps between window 02 and window 03 content without losing the app bar
- **2.5 note (unhappy paths):** N/A — DB-R1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (DB-R1):** The Returns History screens (windows 02-03) SHALL show Ledger | Cashflow sub-tabs with Ledger active by default.
- **Scene (sub-tabs):** Ledger | Cashflow switch swaps returns content only.
- **Scene (ledger default):** Ledger active by default; monthly rows with NO company names.
- **Scene (cashflow):** Cashflow shows rhythm, month chips, payout rows WITH companies (by design).
- **Scene (month switch):** selecting another month chip re-renders that month’s breakdown.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Ledger \| Cashflow sub-tabs in Dashboard · Returns History (02/03); no schema change.
- **4.4 Dependents:** components cited by FCM: KIT33 Segmented control (tabs).
- **4.5 Clients of contract:** the locked design file for Dashboard · Returns History (02/03) is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-131 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From Returns History the user switches Ledger | Cashflow sub-tabs; Ledger shows monthly consolidated rows (no companies), Cashflow shows rhythm + month chips + payout details.
**Starting state (5.2):** Returns History view active (entered from top tab).
**Finished (5.3):** Selected sub-view fully rendered with correct content per locked design.
**Alternates (5.4):** Month chips in Cashflow re-render the payout breakdown for that month.
**Branch rule (5.5):** Sub-tab selection swaps Ledger vs Cashflow content only; chrome unchanged.
**Error paths (5.7–5.10):** Sub-view load failure shows retry in the content zone.
**Boundaries (5.8):** Zero months → empty ledger; zero payouts → empty cashflow; counts render 0.
**States (5.11):** ledger / cashflow / loading / error.
**End states (5.18):** sub-view-rendered; or month-switched; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- DB-R1 → **TC-DB-R1** (LOCAL, planned): a segmented control shows Ledger (active) and Cashflow; switching sub-tabs swaps between window 02 and window 03 content without losing the app bar

## 8. Test Cases
### TC-DB-R1 (AC-01)
**Given** the user opens Returns History from the Dashboard top tab.
**When** the view loads.
**Then** a segmented control shows Ledger (active) and Cashflow; switching sub-tabs swaps between window 02 and window 03 content without losing the app bar.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-131-ledger-cashflow-sub-tabs.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need ledger \| cashflow sub-tabs so that returns history (02/03) behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Dashboard · Returns History (02/03) — locked design: `frontend/confirmed/dashboard/dashboard_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-131 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-131-ledger-cashflow-sub-tabs.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH11-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
