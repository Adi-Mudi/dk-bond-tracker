---
id: FEAT-200
title: Fetch from Depository & Add to Watchlist
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 54e50ceb9dba222e3d69dd76103b2469366c61ba79f75e0c7b11fd7a29f4ab97
---
# Feature: Fetch from Depository & Add to Watchlist
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-200):** Deliver Fetch from Depository & Add to Watchlist for Search · No result exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · No result.
## 2. Acceptance Criteria
- **AC-01** (→ SE-N3): Given exact ISIN detected; When actions render; Then full-width primary accent button Fetch from Depository & Add to Watchlist → is present and tappable
- **2.5 note (unhappy paths):** N/A — SE-N3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-N3):** The ISIN result SHALL offer a primary action: Fetch from Depository & Add to Watchlist.
- **Scene (primary action):** full-width primary accent button Fetch from Depository & Add to Watchlist → is present and tappable below the ISIN card.
- **Scene (tap):** tapping starts the fetch-and-add flow to the watchlist.
- **Scene (exact only):** action renders only on exact ISIN detection.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Fetch from Depository & Add to Watchlist in Search · No result; no schema change.
- **4.4 Dependents:** components cited by FCM: Q8 ISIN Direct Card · E8 Buttons (primary).
- **4.5 Clients of contract:** the locked design file for Search · No result is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-200 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user queries an exact 12-digit ISIN, sees detection badges, reads the ISIN result card, and taps the primary fetch-and-add action.
**Starting state (5.2):** Query equals a 12-digit ISIN (e.g. INE641A07137).
**Finished (5.3):** Badges Exact ISIN Detected (green) + DIRECT FETCH READY above the card; card shows name, ISIN · coupon line, rating pill; full-width primary accent button Fetch from Depository & Add to Watchlist → tappable.
**Alternates (5.4):** Non-exact query → normal results or no-result recovery (no badges).
**Branch rule (5.5):** Exact ISIN → detection flow; otherwise → standard results path.
**Error paths (5.7–5.10):** Depository fetch failure → defined error with retry; card still renders from local data.
**Boundaries (5.8):** Exactly 12 digits triggers detection; 11 or 13 digits do not; uppercase/lowercase normalized.
**States (5.11):** detecting / badges-shown / fetching / error.
**End states (5.18):** fetched-and-added; or back-to-results; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-N3 → **TC-SE-N3** (LOCAL, planned): full-width primary accent button Fetch from Depository & Add to Watchlist → is present and tappable

## 8. Test Cases
### TC-SE-N3 (AC-01)
**Given** exact ISIN detected.
**When** actions render.
**Then** full-width primary accent button Fetch from Depository & Add to Watchlist → is present and tappable.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-200-fetch-from-depository-add-to-watchlist.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need fetch from depository & add to watchlist so that no result behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · No result — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-200 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-200-fetch-from-depository-add-to-watchlist.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH18 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
