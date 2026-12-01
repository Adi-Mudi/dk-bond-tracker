---
id: FEAT-194
title: Portfolio result cards
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: ac2b687c0b3956d8b100859fc3cf25bd7972a26f1c67cc7042f3fda7546f4fe9
---
# Feature: Portfolio result cards
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-194):** Deliver Portfolio result cards for Search · Results exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · Results.
## 2. Acceptance Criteria
- **AC-01** (→ SE-R3): Given the Portfolio section renders; When cards appear; Then each card: company name, INE mono id, rating chip (AAA CRISIL / AAA ICRA), On-going pill, payout or line detail (Payout: 18 Jan 2027 / Green Infra · 8.40%), masked amount ₹ •••• with bracketed principal
- **2.5 note (unhappy paths):** N/A — SE-R3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-R3):** Portfolio result cards SHALL show name, mono ISIN, rating chip, status pill, payout/line detail, and masked amount.
- **Scene (card fields):** company name, INE mono id, rating chip (AAA CRISIL / AAA ICRA), On-going pill, payout or line detail (Payout: 18 Jan 2027 / Green Infra · 8.40%), masked amount ₹ •••• with bracketed principal.
- **Scene (mask):** amounts stay masked while hide-amounts eye is active.
- **Scene (tap):** tapping the card opens the holding detail.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Portfolio result cards in Search · Results; no schema change.
- **4.4 Dependents:** components cited by FCM: Q5 Portfolio Result Card · E13 Status Pill (On-going, AA rating chips).
- **4.5 Clients of contract:** the locked design file for Search · Results is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-194 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user scans a Portfolio result card with all required fields and taps through to the holding.
**Starting state (5.2):** Portfolio Holdings section rendered for the active query.
**Finished (5.3):** Each card shows company name, INE mono id, rating chip (AAA CRISIL / AAA ICRA), On-going pill, payout or line detail (Payout: 18 Jan 2027 / Green Infra · 8.40%), masked amount ₹ •••• with bracketed principal.
**Alternates (5.4):** Tapping the card opens holding detail; back returns to results with query and scroll preserved.
**Branch rule (5.5):** Hide-amounts eye on → amounts masked; eye off → amounts revealed per shell rule.
**Error paths (5.7–5.10):** Missing optional detail line omits that line only — card still renders; full failure → defined error state.
**Boundaries (5.8):** Long names wrap to at most two lines; ₹ •••• mask never leaks the real amount while masked.
**States (5.11):** masked / revealed / partial-detail.
**End states (5.18):** card-opened; or results-returned; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-R3 → **TC-SE-R3** (LOCAL, planned): each card: company name, INE mono id, rating chip (AAA CRISIL / AAA ICRA), On-going pill, payout or line detail (Payout: 18 Jan 2027 / Green Infra · 8.40%), masked amount ₹ •••• with bracketed principal

## 8. Test Cases
### TC-SE-R3 (AC-01)
**Given** the Portfolio section renders.
**When** cards appear.
**Then** each card: company name, INE mono id, rating chip (AAA CRISIL / AAA ICRA), On-going pill, payout or line detail (Payout: 18 Jan 2027 / Green Infra · 8.40%), masked amount ₹ •••• with bracketed principal.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-194-portfolio-result-cards.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need portfolio result cards so that results behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · Results — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-194 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-194-portfolio-result-cards.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
