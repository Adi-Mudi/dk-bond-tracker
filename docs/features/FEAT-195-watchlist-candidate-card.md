---
id: FEAT-195
title: Watchlist candidate card
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 2ae59e9eea72e6e922256693f96a36a74ef51f22fcfb2e46a1d3eb6ad4f0d41e
---
# Feature: Watchlist candidate card
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-195):** Deliver Watchlist candidate card for Search · Results exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · Results.
## 2. Acceptance Criteria
- **AC-01** (→ SE-R4): Given the Watchlist section renders; When card appears; Then Tata Motors Finance Limited · INE601U07238 · 9.60% p.a. chip · Watchlist pill · Broker: Grip / Zerodha · View Covenants → link
- **2.5 note (unhappy paths):** N/A — SE-R4 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-R4):** Watchlist candidate cards SHALL show name, mono ISIN, yield chip, Watchlist pill, broker line, and View Covenants link.
- **Scene (card fields):** Tata Motors Finance Limited · INE601U07238 · 9.60% p.a. chip · Watchlist pill · Broker: Grip / Zerodha · View Covenants → link.
- **Scene (link):** View Covenants navigates to the covenants view.
- **Scene (mask):** numeric values respect the hide-amounts eye state.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Watchlist candidate card in Search · Results; no schema change.
- **4.4 Dependents:** components cited by FCM: Q6 Watchlist Candidate Card · E13 Status Pill (Watchlist) · E8 Buttons (View Covenants).
- **4.5 Clients of contract:** the locked design file for Search · Results is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-195 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user scans a Watchlist candidate card and follows the View Covenants link.
**Starting state (5.2):** Watchlist Candidates section rendered for the active query.
**Finished (5.3):** Card shows name, mono ISIN, yield chip (9.60% p.a.), Watchlist pill, broker line (Broker: Grip / Zerodha), and View Covenants → link.
**Alternates (5.4):** Tapping View Covenants navigates to the covenants view; back returns to results.
**Branch rule (5.5):** Yield chip present only when yield data exists; pill always shows Watchlist.
**Error paths (5.7–5.10):** Covenants fetch failure → defined error with retry on the covenants side; card itself still renders.
**Boundaries (5.8):** Single-line fields never clip; masked numerics respect hide-amounts eye.
**States (5.11):** masked / revealed / loading-covenants.
**End states (5.18):** covenants-opened; or results-returned; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-R4 → **TC-SE-R4** (LOCAL, planned): Tata Motors Finance Limited · INE601U07238 · 9.60% p.a. chip · Watchlist pill · Broker: Grip / Zerodha · View Covenants → link

## 8. Test Cases
### TC-SE-R4 (AC-01)
**Given** the Watchlist section renders.
**When** card appears.
**Then** Tata Motors Finance Limited · INE601U07238 · 9.60% p.a. chip · Watchlist pill · Broker: Grip / Zerodha · View Covenants → link.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-195-watchlist-candidate-card.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need watchlist candidate card so that results behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · Results — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-195 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-195-watchlist-candidate-card.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
