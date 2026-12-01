---
id: FEAT-078
title: Error / offline / save-failure + retry
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: a16e495f2885529a5eb9975984c8666b57e89ed47c9e25b947d104962e393f23
---
# Feature: Error / offline / save-failure + retry
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-078):** Deliver Error / offline / save-failure + retry for Goals exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Goals.
## 2. Acceptance Criteria
- **AC-01** (→ GL-31): Given failure occurs; When error raised; Then strip + Retry; typed values intact

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (GL-31):** Errors/offline/save-failure SHALL show a persistent strip with Retry; entries preserved.
- **Scene (strip):** errors/offline/save-failure show a persistent strip with Retry.
- **Scene (entries kept):** form entries preserved across failure and retry.
- **Scene (retry):** Retry re-attempts the failed action without clearing input.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Error / offline / save-failure + retry in Goals; no schema change.
- **4.4 Dependents:** components cited by FCM: E11 Banner · E8 Buttons (retry btn).
- **4.5 Clients of contract:** the locked design file for Goals is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-078 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** On any goals failure the user sees a persistent strip with Retry and keeps every entered value.
**Starting state (5.2):** An action failed: load error, offline, or save failure.
**Finished (5.3):** Persistent strip visible with Retry; form entries and list state preserved exactly as before the failure.
**Alternates (5.4):** Retry succeeds → strip clears and the action completes; offline → defined offline copy until connectivity returns.
**Branch rule (5.5):** Load error → strip on list/detail; save error → strip in form with entries kept; offline → strip with retry.
**Error paths (5.7–5.10):** The strip itself is the error surface — never a silent failure; internals never leak.
**Boundaries (5.8):** Strip persists until resolved or dismissed per rule; retry never duplicates a successful prior write.
**States (5.11):** failed / retrying / recovered.
**End states (5.18):** recovered; or still-failed-with-strip; or abandoned-with-entries-kept.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- GL-31 → **TC-GL-31** (LOCAL, planned): strip + Retry; typed values intact

## 8. Test Cases
### TC-GL-31 (AC-01)
**Given** failure occurs.
**When** error raised.
**Then** strip + Retry; typed values intact.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-078-error-offline-save-failure-retry.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need error / offline / save-failure + retry so that goals behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Goals — locked design: `frontend/confirmed/goals/goals_single_page_base.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-078 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-078-error-offline-save-failure-retry.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH24 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
