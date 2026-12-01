---
id: FEAT-203
title: Nordic Mist Light only (no theme picker)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 20d1b67f6ca6d18c790d16534965ed413b92ad2530706f85b662d7267053da14
---
# Feature: Nordic Mist Light only (no theme picker)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-203):** Deliver Nordic Mist Light only (no theme picker) for Search · Cross-cutting exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · Cross-cutting.
## 2. Acceptance Criteria
- **AC-01** (→ SE-X1): Given any search screen; When it renders; Then palette #EFF2F5/#FFFFFF/#CFD7E2/#18212C/#28595B; zero theme options
- **2.5 note (unhappy paths):** N/A — SE-X1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-X1):** Search SHALL use Nordic Mist Light only — no theme/appearance picker (Q12).
- **Scene (palette only):** search frames render only #EFF2F5/#FFFFFF/#CFD7E2/#18212C/#28595B.
- **Scene (no picker):** zero theme/appearance options anywhere on search screens.
- **Scene (must-not):** any theme switcher on search = blocker (Q12 single theme).
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Nordic Mist Light only (no theme picker) in Search · Cross-cutting; no schema change.
- **4.4 Dependents:** components cited by FCM: design tokens (no UI component).
- **4.5 Clients of contract:** the locked design file for Search · Cross-cutting is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-203 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user opens any search screen and the design-constraint holds: single Nordic theme, zero destructive purge controls.
**Starting state (5.2):** Search area rendered from locked frames; no theme state to set (single theme only).
**Finished (5.3):** Constraint verified on every search frame — palette and no-purge badge both pass.
**Alternates (5.4):** Cross-cutting rule applies identically on field, results, and no-result screens.
**Branch rule (5.5):** Each search screen either conforms or blocks — there is no alternate theme branch.
**Error paths (5.7–5.10):** A violated constraint (theme picker, purge control) is a blocker reported before sign-off.
**Boundaries (5.8):** Scan covers all search frames; footer badge reads ZERO DESTRUCTIVE PURGE.
**States (5.11):** conforming / blocker-found.
**End states (5.18):** verified-conforming; or blocker-raised.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-X1 → **TC-SE-X1** (LOCAL, planned): palette #EFF2F5/#FFFFFF/#CFD7E2/#18212C/#28595B; zero theme options

## 8. Test Cases
### TC-SE-X1 (AC-01)
**Given** any search screen.
**When** it renders.
**Then** palette #EFF2F5/#FFFFFF/#CFD7E2/#18212C/#28595B; zero theme options.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-203-nordic-mist-light-only-no-theme-picker.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need nordic mist light only (no theme picker) so that cross-cutting behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · Cross-cutting — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-203 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-203-nordic-mist-light-only-no-theme-picker.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH18 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
