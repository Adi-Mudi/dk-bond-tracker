---
id: FEAT-188
title: Search field with clear X + Cancel
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 6d41065b6297bac63adcead7a4467b5a48eed3fc3a8a66fda49e83b5c3da675d
---
# Feature: Search field with clear X + Cancel
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-188):** Deliver Search field with clear X + Cancel for Search · Field exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · Field.
## 2. Acceptance Criteria
- **AC-01** (→ SE-F1): Given any search screen; When the field renders; Then field shows magnifier + query (or placeholder Search bonds, ISIN, goals…) + clear X; Cancel sits to the right of the field
- **AC-02** (→ SE-F1): Given the user taps clear; When query is cleared; Then input empties; scope pills and zero-state remain; Cancel exits search mode
- **2.5 note (unhappy paths):** N/A — SE-F1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-F1):** The search field SHALL include magnifier icon, query input, clear (X) control, and a Cancel button (Apple HIG).
- **Scene (field):** field shows magnifier + query or placeholder Search bonds, ISIN, goals… + clear X; Cancel sits right of the field.
- **Scene (clear):** tapping clear empties input; scope pills and zero-state remain; Cancel exits search mode.
- **Scene (empty query):** zero query shows first-open state, not an error.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Search field with clear X + Cancel in Search · Field; no schema change.
- **4.4 Dependents:** components cited by FCM: Q1 Search Field Bar · E9 Text Input · E15 IconButton (clear) · E8 Buttons (Cancel).
- **4.5 Clients of contract:** the locked design file for Search · Field is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-188 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user opens search, sees the field with magnifier and placeholder, types or clears a query with the X control, and Cancel exits search mode.
**Starting state (5.2):** Search screen open; field focused or idle; pills and first-open state below.
**Finished (5.3):** Query entered, cleared, or Cancel pressed — field state matches the action; search mode exited on Cancel.
**Alternates (5.4):** Clear X empties the query in place without leaving search; Cancel exits the mode entirely.
**Branch rule (5.5):** Empty query → first-open zero state; non-empty query → results.
**Error paths (5.7–5.10):** No matches → defined zero-result state with a way back; field itself never errors.
**Boundaries (5.8):** Zero-length query, 1 char, and long query all render without clipping; placeholder shows only when empty.
**States (5.11):** empty-with-placeholder / typing / cleared / exited.
**End states (5.18):** results-shown; or zero-state; or search-exited.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-F1 → **TC-SE-F1** (LOCAL, planned): field shows magnifier + query (or placeholder Search bonds, ISIN, goals…) + clear X; Cancel sits to the right of the field | THEN: input empties; scope pills and zero-state remain; Cancel exits search mode

## 8. Test Cases
### TC-SE-F1 (AC-01)
**Given** any search screen.
**When** the field renders.
**Then** field shows magnifier + query (or placeholder Search bonds, ISIN, goals…) + clear X; Cancel sits to the right of the field.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-SE-F1 (AC-02)
**Given** the user taps clear.
**When** query is cleared.
**Then** input empties; scope pills and zero-state remain; Cancel exits search mode.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-188-search-field-with-clear-x-cancel.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need search field with clear x + cancel so that field behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · Field — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-188 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-188-search-field-with-clear-x-cancel.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
