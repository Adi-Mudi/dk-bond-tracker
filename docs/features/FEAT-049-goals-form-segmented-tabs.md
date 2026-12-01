---
id: FEAT-049
title: GOALS / FORM segmented tabs
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: e31bf1a0408cc0e327491a26e08926c759990692995cde9b543948db27776a33
---
# Feature: GOALS / FORM segmented tabs
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-049):** Deliver GOALS / FORM segmented tabs for Goals exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Goals.
## 2. Acceptance Criteria
- **AC-01** (→ GL-02): Given goals list; When a tab is tapped; Then pane switches; tabs stay sticky; counts match data
- **2.5 note (unhappy paths):** N/A — GL-02 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (GL-02):** GOALS/FORM segmented tabs SHALL be sticky on the list frame and switch panes with live counts.
- **Scene (sticky):** GOALS/FORM segmented tabs stay sticky on the list frame while scrolling.
- **Scene (live counts):** switching panes updates live counts.
- **Scene (pane switch):** FORM pane shows the form entry state; GOALS pane shows the list.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of GOALS / FORM segmented tabs in Goals; no schema change.
- **4.4 Dependents:** components cited by FCM: G1 GOALS/FORM tabs.
- **4.5 Clients of contract:** the locked design file for Goals is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-049 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user reads the sticky GOALS/FORM segmented tabs on the list frame and switches panes.
**Starting state (5.2):** Goals list frame open; GOALS pane active by default with live counts.
**Finished (5.3):** Pane switched with live counts updated; tabs remain sticky while the active pane scrolls.
**Alternates (5.4):** FORM pane hosts the create form entry state; GOALS pane hosts the list.
**Branch rule (5.5):** Tap GOALS → list pane; tap FORM → form pane; counts refresh on each switch.
**Error paths (5.7–5.10):** Pane content failure → defined error inside the pane; tabs stay functional.
**Boundaries (5.8):** Counts render 0 / 1 / many; tabs never clip at 412dp.
**States (5.11):** goals-active / form-active / switching.
**End states (5.18):** pane-shown; or form-started; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- GL-02 → **TC-GL-02** (LOCAL, planned): pane switches; tabs stay sticky; counts match data

## 8. Test Cases
### TC-GL-02 (AC-01)
**Given** goals list.
**When** a tab is tapped.
**Then** pane switches; tabs stay sticky; counts match data.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-049-goals-form-segmented-tabs.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need goals / form segmented tabs so that goals behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Goals — locked design: `frontend/confirmed/goals/goals_single_page_base.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-049 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-049-goals-form-segmented-tabs.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH21 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
