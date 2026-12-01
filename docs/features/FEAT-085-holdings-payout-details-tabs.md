---
id: FEAT-085
title: HOLDINGS \| PAYOUT DETAILS tabs
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: aac77ed78021270168c83b39b6faf7a329709351722fcecc9929557d26c20c20
---
# Feature: HOLDINGS \| PAYOUT DETAILS tabs
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-085):** Deliver HOLDINGS \| PAYOUT DETAILS tabs for Portfolio · App shell exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Portfolio · App shell.
## 2. Acceptance Criteria
- **AC-01** (→ PF-A2): Given portfolio list screen; When a tab is tapped; Then the pane switches and the count badge matches the data
- **2.5 note (unhappy paths):** N/A — PF-A2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (PF-A2):** The HOLDINGS | PAYOUT DETAILS segmented control SHALL switch panes and show live counts (Holdings 14).
- **Scene (switch):** HOLDINGS ⇄ PAYOUT DETAILS swaps content; chrome unchanged.
- **Scene (state):** each tab keeps its own scroll/selection when switching back.
- **Scene (zero):** each tab has its own empty state.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of HOLDINGS \| PAYOUT DETAILS tabs in Portfolio · App shell; no schema change.
- **4.4 Dependents:** components cited by FCM: KIT33 Segmented control.
- **4.5 Clients of contract:** the locked design file for Portfolio · App shell is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-085 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From portfolio the user switches between HOLDINGS and PAYOUT DETAILS tabs; each tab shows its content with state preserved.
**Starting state (5.2):** Portfolio page with ≥1 holding; default tab = HOLDINGS.
**Finished (5.3):** Active tab content fully rendered; counts/labels correct for that tab.
**Alternates (5.4):** Deep link/action opens PAYOUT DETAILS directly (e.g. from payout row).
**Branch rule (5.5):** Tab selection swaps content zone only; shell chrome unchanged.
**Error paths (5.7–5.10):** Tab content load failure shows retry inside the content zone; chrome intact.
**Boundaries (5.8):** Zero holdings → holdings empty state; zero payouts → payout empty state.
**States (5.11):** holdings-empty / holdings-populated / payout-empty / payout-populated / error.
**End states (5.18):** tab-viewed; or row-action from tab; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- PF-A2 → **TC-PF-A2** (LOCAL, planned): the pane switches and the count badge matches the data

## 8. Test Cases
### TC-PF-A2 (AC-01)
**Given** portfolio list screen.
**When** a tab is tapped.
**Then** the pane switches and the count badge matches the data.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-085-holdings-payout-details-tabs.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need holdings \| payout details tabs so that app shell behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Portfolio · App shell — locked design: `frontend/confirmed/portfolio/portfolio_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-085 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-085-holdings-payout-details-tabs.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH7-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
