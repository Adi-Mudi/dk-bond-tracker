---
id: FEAT-156
title: Hide amounts on startup switch
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 5e13e68f7f07980f6e306923d76b95f8ada21a71a32b3823abb6c258606e3dd5
---
# Feature: Hide amounts on startup switch
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-156):** Deliver Hide amounts on startup switch for Settings · Privacy & General exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Settings · Privacy & General.
## 2. Acceptance Criteria
- **AC-01** (→ ST-P1): Given Privacy and General subscreen; When it is rendered; Then switch row shows label Hide amounts on startup, helper Replaces portfolio totals and payouts with dots until tapped, switch OFF by default
- **2.5 note (unhappy paths):** N/A — ST-P1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (ST-P1):** Privacy & General SHALL provide a Hide amounts on startup switch with helper copy.
- **Scene (toggle):** switch on/off saves; helper text always visible.
- **Scene (effect):** ON masks amounts app-wide (dots) until toggled off.
- **Scene (persist):** state persists after restart.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Hide amounts on startup switch in Settings · Privacy & General; no schema change.
- **4.4 Dependents:** components cited by FCM: S3 Switch Row (label + helper) · E18 Toggle.
- **4.5 Clients of contract:** the locked design file for Settings · Privacy & General is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-156 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From Settings the user opens Privacy and General, toggles hide-amounts/biometric, picks app lock timeout, and returns to overview with updated values.
**Starting state (5.2):** Settings → Privacy and General subscreen; current prefs loaded.
**Finished (5.3):** Toggles/segmented reflect saved prefs; overview rows show updated values.
**Alternates (5.4):** System spec rows are read-only (Version/Storage/Depository); offline badge informational.
**Branch rule (5.5):** Each control saves independently; timeout option set single-select.
**Error paths (5.7–5.10):** Save failure shows defined error with values kept; biometric unavailable shows fallback copy.
**Boundaries (5.8):** Timeout options exactly Immediate/1min/5min/Never; toggle on/off only.
**States (5.11):** loaded / editing / saving / saved / error.
**End states (5.18):** prefs-saved; or cancelled-unchanged; or error-with-values-kept.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- ST-P1 → **TC-ST-P1** (LOCAL, planned): switch row shows label Hide amounts on startup, helper Replaces portfolio totals and payouts with dots until tapped, switch OFF by default

## 8. Test Cases
### TC-ST-P1 (AC-01)
**Given** Privacy and General subscreen.
**When** it is rendered.
**Then** switch row shows label Hide amounts on startup, helper Replaces portfolio totals and payouts with dots until tapped, switch OFF by default.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-156-hide-amounts-on-startup-switch.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need hide amounts on startup switch so that privacy & general behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Settings · Privacy & General — locked design: `frontend/confirmed/settings/settings_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-156 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-156-hide-amounts-on-startup-switch.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH14-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
