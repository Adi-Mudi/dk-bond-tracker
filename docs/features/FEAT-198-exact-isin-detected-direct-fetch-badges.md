---
id: FEAT-198
title: Exact ISIN Detected + Direct Fetch badges
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 5a9af6f50a557cc160319e58c0093ebcd95f672f4d69f1ef7a139d2e9e37c841
---
# Feature: Exact ISIN Detected + Direct Fetch badges
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-198):** Deliver Exact ISIN Detected + Direct Fetch badges for Search · No result exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · No result.
## 2. Acceptance Criteria
- **AC-01** (→ SE-N1): Given the user queries INE641A07137; When detection runs; Then badges Exact ISIN Detected (green) and DIRECT FETCH READY appear above the result card
- **2.5 note (unhappy paths):** N/A — SE-N1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-N1):** When the query is an exact 12-digit ISIN, the screen SHALL show Exact ISIN Detected + Direct Fetch Ready badges.
- **Scene (exact ISIN):** querying INE641A07137 (12 digits) triggers detection.
- **Scene (badges):** Exact ISIN Detected (green) and DIRECT FETCH READY badges appear above the result card.
- **Scene (non-exact):** a non-12-digit query shows no badges.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Exact ISIN Detected + Direct Fetch badges in Search · No result; no schema change.
- **4.4 Dependents:** components cited by FCM: E20 Badge · E13 Status Pill.
- **4.5 Clients of contract:** the locked design file for Search · No result is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-198 row).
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
- SE-N1 → **TC-SE-N1** (LOCAL, planned): badges Exact ISIN Detected (green) and DIRECT FETCH READY appear above the result card

## 8. Test Cases
### TC-SE-N1 (AC-01)
**Given** the user queries INE641A07137.
**When** detection runs.
**Then** badges Exact ISIN Detected (green) and DIRECT FETCH READY appear above the result card.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-198-exact-isin-detected-direct-fetch-badges.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need exact isin detected + direct fetch badges so that no result behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · No result — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-198 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-198-exact-isin-detected-direct-fetch-badges.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH18 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
