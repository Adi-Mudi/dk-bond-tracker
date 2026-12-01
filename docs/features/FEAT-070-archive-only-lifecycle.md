---
id: FEAT-070
title: Archive only lifecycle
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: b57473136695d6d9813d4c49e3447c691146377baa3b82e0399af3f43267b14f
---
# Feature: Archive only lifecycle
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-070):** Deliver Archive only lifecycle for Goals exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Goals.
## 2. Acceptance Criteria
- **AC-01** (→ GL-23): Given archive tapped; When goal archived; Then goal leaves active list; portfolio/holdings untouched
- **2.5 note (unhappy paths):** N/A — GL-23 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (GL-23):** Lifecycle SHALL end via Achieved (automatic) or Archived (user); portfolio and linked bonds are NEVER affected (FR11).
- **Scene (achieve):** lifecycle ends via Achieved (automatic when target met).
- **Scene (archive):** lifecycle ends via Archived (user action).
- **Scene (never touch portfolio):** portfolio and linked bonds are NEVER affected by goal lifecycle end.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Archive only lifecycle in Goals; no schema change.
- **4.4 Dependents:** components cited by FCM: E10 Overflow menu ⋮ (menu items).
- **4.5 Clients of contract:** the locked design file for Goals is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-070 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The goal reaches an end state — Achieved automatically or Archived by the user — without touching portfolio or linked bonds.
**Starting state (5.2):** Active goal; progress tracked; archive action available from overflow.
**Finished (5.3):** Achieved fires automatically at target; Archived runs from the menu; in both cases portfolio and linked bonds are NEVER affected.
**Alternates (5.4):** Active goals stay in the main list; archived/completed show dimmed and ordered last.
**Branch rule (5.5):** Target met → Achieved (auto); user picks Archive → Archived; no other end states exist.
**Error paths (5.7–5.10):** Archive failure → defined error with retry; goal stays active until success.
**Boundaries (5.8):** Exactly two end paths; a destructive purge of linked data must not occur.
**States (5.11):** active / achieved / archived.
**End states (5.18):** achieved; or archived; or still-active; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- GL-23 → **TC-GL-23** (LOCAL, planned): goal leaves active list; portfolio/holdings untouched

## 8. Test Cases
### TC-GL-23 (AC-01)
**Given** archive tapped.
**When** goal archived.
**Then** goal leaves active list; portfolio/holdings untouched.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-070-archive-only-lifecycle.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need archive only lifecycle so that goals behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Goals — locked design: `frontend/confirmed/goals/goals_single_page_base.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-070 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-070-archive-only-lifecycle.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH23 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
