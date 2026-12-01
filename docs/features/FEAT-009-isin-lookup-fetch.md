---
id: FEAT-009
title: ISIN lookup + Fetch
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: bde4dd3d18ea73c2ab1cd63ad0bd7f50487d216d6bd0d1d5689264869592bf10
---
# Feature: ISIN lookup + Fetch
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-009):** Deliver ISIN lookup + Fetch for Watchlist · Add Bond form exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · Add Bond form.
## 2. Acceptance Criteria
- **AC-01** (→ WL-C2): Given a valid ISIN is entered; When Fetch is tapped; Then the lookup runs and a result state is shown
- **2.5 note (unhappy paths):** N/A — WL-C2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-C2):** The lookup SHALL accept a 12-character ISIN and run Fetch.
- **Scene (ISIN <12):** fewer than 12 characters does not trigger Fetch.
- **Scene (ISIN =12):** valid 12-char uppercase ISIN triggers Fetch.
- **Scene (lowercase):** lowercase input normalized to uppercase before Fetch.
- **Scene (paste):** pasted ISIN with whitespace is trimmed before validation.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of ISIN lookup + Fetch in Watchlist · Add Bond form; no schema change.
- **4.4 Dependents:** components cited by FCM: E9 Text Input · W5 Fetch States ×4 · E8 Buttons.
- **4.5 Clients of contract:** the locked design file for Watchlist · Add Bond form is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-009 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** User enters or pastes a 12-char ISIN, triggers Fetch, sees Checking then Found with auto-filled fields, saves.
**Starting state (5.2):** Add Bond form open; ISIN field focused or filled.
**Finished (5.3):** Fields populated from depository master; Fetch indicator returns to idle; save enabled.
**Alternates (5.4):** Lowercase ISIN normalized to uppercase before fetch; already-known ISIN short-circuits to Found.
**Branch rule (5.5):** Found → autofill; Not Found → manual-entry path; Offline → retry path.
**Error paths (5.7–5.10):** Not Found shows the miss message with manual-entry fallback; Offline shows retry — no silent hang.
**Boundaries (5.8):** ISIN <12 chars blocks fetch; exactly 12 triggers; >12 truncated/rejected per field rule.
**States (5.11):** idle / checking / found / not-found / offline / autofilled.
**End states (5.18):** autofilled-form; or manual-entry-form; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-C2 → **TC-WL-C2** (LOCAL, planned): the lookup runs and a result state is shown

## 8. Test Cases
### TC-WL-C2 (AC-01)
**Given** a valid ISIN is entered.
**When** Fetch is tapped.
**Then** the lookup runs and a result state is shown.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-009-isin-lookup-fetch.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need isin lookup + fetch so that add bond form behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · Add Bond form — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-009 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-009-isin-lookup-fetch.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH3-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
