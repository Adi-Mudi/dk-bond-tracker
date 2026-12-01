---
id: FEAT-202
title: Local-index info callout
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 31ed4037a318351de77a1ea179572a333820dba5553a5e7d422e11edd3a53aca
---
# Feature: Local-index info callout
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-202):** Deliver Local-index info callout for Search · No result exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · No result.
## 2. Acceptance Criteria
- **AC-01** (→ SE-N5): Given the no-result screen renders; When callout appears; Then info line: Search indexes local IndexedDB ledger, NSDL master database, and goal allocation pipelines simultaneously
- **2.5 note (unhappy paths):** N/A — SE-N5 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-N5):** The no-result screen SHALL show a local-index info callout describing what search indexes.
- **Scene (info callout):** info line reads Search indexes local IndexedDB ledger, NSDL master database, and goal allocation pipelines simultaneously.
- **Scene (placement):** callout shows on the no-result screen below the recovery block.
- **Scene (static):** callout is informational — no action required to dismiss.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Local-index info callout in Search · No result; no schema change.
- **4.4 Dependents:** components cited by FCM: E11 Banner (info).
- **4.5 Clients of contract:** the locked design file for Search · No result is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-202 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user hits zero local matches and reads the recovery block plus the local-index info callout — never a dead end.
**Starting state (5.2):** Query submitted with zero matches in local storage.
**Finished (5.3):** Recovery block shows search_off icon, headline No matches found in active ledger, helper echoing the query, outline action + Register New ISIN to Watchlist; info callout reads Search indexes local IndexedDB ledger, NSDL master database, and goal allocation pipelines simultaneously.
**Alternates (5.4):** Register New ISIN starts the add flow; editing the query returns to results.
**Branch rule (5.5):** Zero matches → recovery; any match → results.
**Error paths (5.7–5.10):** Index unavailable → defined error with retry; recovery block still offers Register New ISIN.
**Boundaries (5.8):** Empty query shows first-open state, not no-result; long queries echo without clipping.
**States (5.11):** no-result / recovering / error.
**End states (5.18):** registered-new-isin; or query-retried; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-N5 → **TC-SE-N5** (LOCAL, planned): info line: Search indexes local IndexedDB ledger, NSDL master database, and goal allocation pipelines simultaneously

## 8. Test Cases
### TC-SE-N5 (AC-01)
**Given** the no-result screen renders.
**When** callout appears.
**Then** info line: Search indexes local IndexedDB ledger, NSDL master database, and goal allocation pipelines simultaneously.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-202-local-index-info-callout.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need local-index info callout so that no result behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · No result — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-202 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-202-local-index-info-callout.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH18 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
