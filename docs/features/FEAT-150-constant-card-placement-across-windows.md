---
id: FEAT-150
title: Constant card placement across windows
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 19a3633f68ed49362f3e7e5234a3009a4f3f696588d8f5cc2853c52956fa31ca
---
# Feature: Constant card placement across windows
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-150):** Deliver Constant card placement across windows for Dashboard · Cross-cutting exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Dashboard · Cross-cutting.
## 2. Acceptance Criteria
- **AC-01** (→ DB-X3): Given windows 01-04 are compared; When layout is checked; Then KPI pairs, tab rows, and content blocks occupy the same relative positions in every window; no card floats to a different location per screen
- **2.5 note (unhappy paths):** N/A — DB-X3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (DB-X3):** Card and KPI placement SHALL be constant across all four windows (Q5 ruling).
- **Scene (same positions):** KPI pairs/cards occupy the same relative positions across windows 01-04.
- **Scene (no drift):** no card floats to a different location per window.
- **Scene (compare):** side-by-side window comparison shows aligned chrome and KPI rows.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Constant card placement across windows in Dashboard · Cross-cutting; no schema change.
- **4.4 Dependents:** components cited by FCM: D1 KPI Stat Card · D4 Holding Card (placement rule).
- **4.5 Clients of contract:** the locked design file for Dashboard · Cross-cutting is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-150 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The operation completes against the existing backend contract with defined timing/atomicity; the client observes the defined result exactly once.
**Starting state (5.2):** Existing API/schema unchanged (additive-only unless the spec marks breaking); caller holds required inputs.
**Finished (5.3):** Result matches the contract; no double-post; response within the defined bound; state consistent client+server.
**Alternates (5.4):** Offline path follows the defined local-first/fallback rule; idempotent retry never duplicates.
**Branch rule (5.5):** Success → committed result; failure → defined error copy + retry; offline → defined fallback.
**Error paths (5.7–5.10):** Timeout/error shows the spec error copy and a retry action; never a silent failure; internals never leak.
**Boundaries (5.8):** Response time, grouping boundaries, and scope limits per the mapped requirement.
**States (5.11):** idle / in-flight / success / error / offline.
**End states (5.18):** committed-result; or error-with-retry; or offline-queued/defined-fallback.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- DB-X3 → **TC-DB-X3** (LOCAL, planned): KPI pairs, tab rows, and content blocks occupy the same relative positions in every window; no card floats to a different location per screen

## 8. Test Cases
### TC-DB-X3 (AC-01)
**Given** windows 01-04 are compared.
**When** layout is checked.
**Then** KPI pairs, tab rows, and content blocks occupy the same relative positions in every window; no card floats to a different location per screen.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-150-constant-card-placement-across-windows.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need constant card placement across windows so that cross-cutting behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Dashboard · Cross-cutting — locked design: `frontend/confirmed/dashboard/dashboard_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-150 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-150-constant-card-placement-across-windows.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH13-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
