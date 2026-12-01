---
id: FEAT-184
title: Rating Mismatch rename + upgrade=good/downgrade=danger
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 0a2ab86f834e65c6e79b930b20ad418eb2ebf912542f8ca221959663b2e04b55
---
# Feature: Rating Mismatch rename + upgrade=good/downgrade=danger
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-184):** Deliver Rating Mismatch rename + upgrade=good/downgrade=danger for Alerts · Cross-cutting exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Alerts · Cross-cutting.
## 2. Acceptance Criteria
- **AC-01** (→ AL-X2): Given the design is scanned; When rating wording is checked; Then labels read Rating Mismatch everywhere (no Rating Watch); downgrade advisory uses danger red; positive/upgrade tone stays green
- **2.5 note (unhappy paths):** N/A — AL-X2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AL-X2):** Rating wording SHALL be Rating Mismatch (renamed from Rating Watch); rating UPGRADES are good (green), DOWNGRADES are danger (red).
- **Scene (wording):** labels read Rating Mismatch everywhere; the string Rating Watch must not appear.
- **Scene (downgrade):** downgrade advisory uses danger red.
- **Scene (upgrade):** upgrade/good tone stays green.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Rating Mismatch rename + upgrade=good/downgrade=danger in Alerts · Cross-cutting; no schema change.
- **4.4 Dependents:** components cited by FCM: rules note (no UI component).
- **4.5 Clients of contract:** the locked design file for Alerts · Cross-cutting is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-184 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user opens any alerts screen and the design-constraint holds: single Nordic theme, correct rating wording, zero destructive purge controls.
**Starting state (5.2):** Alerts area rendered from locked frames; no theme state to set (single theme only).
**Finished (5.3):** Constraint verified on every alerts frame — palette, wording, and no-purge badge all pass.
**Alternates (5.4):** Cross-cutting rule applies identically on list, detail, and shell alerts screens.
**Branch rule (5.5):** Each alerts screen either conforms or blocks — there is no alternate theme branch.
**Error paths (5.7–5.10):** A violated constraint (theme picker, Rating Watch string, purge control) is a blocker reported before sign-off.
**Boundaries (5.8):** Scan covers all alerts frames; footer badge reads ZERO DESTRUCTIVE PURGE.
**States (5.11):** conforming / blocker-found.
**End states (5.18):** verified-conforming; or blocker-raised.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AL-X2 → **TC-AL-X2** (LOCAL, planned): labels read Rating Mismatch everywhere (no Rating Watch); downgrade advisory uses danger red; positive/upgrade tone stays green

## 8. Test Cases
### TC-AL-X2 (AC-01)
**Given** the design is scanned.
**When** rating wording is checked.
**Then** labels read Rating Mismatch everywhere (no Rating Watch); downgrade advisory uses danger red; positive/upgrade tone stays green.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-184-rating-mismatch-rename-upgrade-good-downgrade-danger.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need rating mismatch rename + upgrade=good/downgrade=danger so that cross-cutting behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Alerts · Cross-cutting — locked design: `frontend/confirmed/alerts/alerts_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-184 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-184-rating-mismatch-rename-upgrade-good-downgrade-danger.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
