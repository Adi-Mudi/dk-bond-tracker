---
id: FEAT-054
title: Goal card
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 9ec0420030410a6c586260e8a6e5b6a96c6fbee47cf9da588b7796731e1d9bc5
---
# Feature: Goal card
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-054):** Deliver Goal card for Goals exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Goals.
## 2. Acceptance Criteria
- **AC-01** (→ GL-07): Given goal list; When cards render; Then all six elements present; no target or %-of-target text anywhere (AC2)
- **2.5 note (unhappy paths):** N/A — GL-07 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (GL-07):** Each goal card SHALL show name, dates, Saved ₹, status pill, exactly one months signal, pace and Details — NEVER a target amount (FR2).
- **Scene (card fields):** name, dates, Saved ₹, status pill, exactly one months signal, pace, Details — NEVER a target amount.
- **Scene (no target):** target amount must not appear on any goal card.
- **Scene (long name):** long goal names wrap or ellipsize without breaking layout.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Goal card in Goals; no schema change.
- **4.4 Dependents:** components cited by FCM: G2 Goal Card · E13 Status Pill · E14 Progress Rail · E8 Buttons (Details btn).
- **4.5 Clients of contract:** the locked design file for Goals is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-054 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user scans a goal card with name, dates, Saved ₹, status pill, one months signal, pace line, and Details action.
**Starting state (5.2):** Goals list populated; card rendered from stored goal data.
**Finished (5.3):** All card fields visible; exactly one months signal (green X/Y ✓ or red N months missed, negative wins); no target amount anywhere.
**Alternates (5.4):** Tap Details → goal detail path; card itself is non-editable.
**Branch rule (5.5):** Missed months → red signal; on-track → green signal; status pill picks one of four tiers (colour + text).
**Error paths (5.7–5.10):** Missing optional field renders the defined placeholder; card never fails as a whole.
**Boundaries (5.8):** 6-8px unlabelled progress rail; pace line inert read-only text; long names ellipsize.
**States (5.11):** on-track / missed / archived-dim / loading-skeleton.
**End states (5.18):** detail-opened; or list-unchanged; or loading-resolved.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- GL-07 → **TC-GL-07** (LOCAL, planned): all six elements present; no target or %-of-target text anywhere (AC2)

## 8. Test Cases
### TC-GL-07 (AC-01)
**Given** goal list.
**When** cards render.
**Then** all six elements present; no target or %-of-target text anywhere (AC2).
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-054-goal-card.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need goal card so that goals behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Goals — locked design: `frontend/confirmed/goals/goals_single_page_base.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-054 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-054-goal-card.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH21 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
