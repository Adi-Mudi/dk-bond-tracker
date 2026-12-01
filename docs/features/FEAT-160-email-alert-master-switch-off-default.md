---
id: FEAT-160
title: Email alert master switch (OFF default)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 8d89bc981364f25fa3aac50026e09d0b1558fd95f60e956212bc711829f493bc
---
# Feature: Email alert master switch (OFF default)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-160):** Deliver Email alert master switch (OFF default) for Settings · Notifications exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Settings · Notifications.
## 2. Acceptance Criteria
- **AC-01** (→ ST-N1): Given Notifications subscreen; When it is rendered; Then section EMAIL ALERT shows switch row Email alert with NEW pill, value Off, helper: Local notifications only — turn on to also get alerts by email; no greyed email input or greyed test button is drawn
- **AC-02** (→ ST-N1): Given implementation; When the switch turns ON; Then email field + Send test email become available (they are not part of the OFF-state static design)
- **2.5 note (unhappy paths):** N/A — ST-N1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (ST-N1):** Notifications SHALL provide an Email alert master switch, OFF by default, with a helper line — no disabled/greyed input skeleton in the static design (renamed from Email dispatch; developer: the greyed loading look was not good).
- **Scene (default OFF):** Email alert master OFF with helper line.
- **Scene (no skeleton):** no greyed input skeleton in static design (round-3 fix).
- **Scene (toggle ON):** turning ON reveals email field + test action per implementation.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Email alert master switch (OFF default) in Settings · Notifications; no schema change.
- **4.4 Dependents:** components cited by FCM: S6 Master Switch Card · E18 Toggle · S9 Info Callout · E20 Badge (NEW).
- **4.5 Clients of contract:** the locked design file for Settings · Notifications is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-160 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From Settings the user opens Notifications, toggles Email alert master and alert preference switches, and returns with overview values updated.
**Starting state (5.2):** Settings → Notifications subscreen; prefs loaded (defaults: alerts all ON, email OFF).
**Finished (5.3):** Master + three toggles reflect saved state; overview shows Alerts count and Email status.
**Alternates (5.4):** Email master OFF keeps helper-only state (no greyed skeleton in static design).
**Branch rule (5.5):** Master switch gates email fields when ON; alert toggles independent.
**Error paths (5.7–5.10):** Save failure shows defined error with switches kept as-were.
**Boundaries (5.8):** Exactly 3 alert toggles; retention row fixed 90 Days.
**States (5.11):** loaded / toggling / saving / saved / error.
**End states (5.18):** prefs-saved; or cancelled-unchanged; or error-with-values-kept.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- ST-N1 → **TC-ST-N1** (LOCAL, planned): section EMAIL ALERT shows switch row Email alert with NEW pill, value Off, helper: Local notifications only — turn on to also get alerts by email; no greyed email input or greyed test button is drawn | THEN: email field + Send test email become available (they are not part of the OFF-state static design)

## 8. Test Cases
### TC-ST-N1 (AC-01)
**Given** Notifications subscreen.
**When** it is rendered.
**Then** section EMAIL ALERT shows switch row Email alert with NEW pill, value Off, helper: Local notifications only — turn on to also get alerts by email; no greyed email input or greyed test button is drawn.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-ST-N1 (AC-02)
**Given** implementation.
**When** the switch turns ON.
**Then** email field + Send test email become available (they are not part of the OFF-state static design).
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-160-email-alert-master-switch-off-default.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need email alert master switch (off default) so that notifications behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Settings · Notifications — locked design: `frontend/confirmed/settings/settings_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-160 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-160-email-alert-master-switch-off-default.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH14-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
