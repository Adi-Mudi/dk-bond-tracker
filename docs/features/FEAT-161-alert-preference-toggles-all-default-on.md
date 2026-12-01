---
id: FEAT-161
title: Alert preference toggles (all default ON)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 976373a1fc235860357499045d694309f47438ad9825c504813acd9c72267c9b
---
# Feature: Alert preference toggles (all default ON)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-161):** Deliver Alert preference toggles (all default ON) for Settings · Notifications exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Settings · Notifications.
## 2. Acceptance Criteria
- **AC-01** (→ ST-N2): Given Notifications subscreen; When it is rendered; Then Alert Preferences (Local) · 3 Active shows three switch rows all ON: Danger and Rating Watch Alerts (CRISIL/ICRA negative outlook & downgrade advisories), Payout & Coupon Reminders (3-day advance notice for scheduled ECS credits), Depository Mismatch Alerts (Flag CAS discrepancies between NSDL/CDSL); caption Defaults: all alerts enabled
- **2.5 note (unhappy paths):** N/A — ST-N2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (ST-N2):** Notifications SHALL list three alert preference toggles, ALL enabled by default, with descriptions and a defaults caption.
- **Scene (all ON):** three alert toggles default ON with Defaults caption.
- **Scene (count):** exactly three toggles (Danger/Rating, Payout, Depository).
- **Scene (independent):** each toggle saves independently; overview count updates.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Alert preference toggles (all default ON) in Settings · Notifications; no schema change.
- **4.4 Dependents:** components cited by FCM: S7 Alert Toggle Card · E18 Toggle.
- **4.5 Clients of contract:** the locked design file for Settings · Notifications is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-161 row).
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

## 7. Criterion Maps to Test
- ST-N2 → **TC-ST-N2** (LOCAL, planned): Alert Preferences (Local) · 3 Active shows three switch rows all ON: Danger and Rating Watch Alerts (CRISIL/ICRA negative outlook & downgrade advisories), Payout & Coupon Reminders (3-day advance notice for scheduled ECS credits), Depository Mismatch Alerts (Flag CAS discrepancies between NSDL/CDSL); caption Defaults: all alerts enabled

## 8. Test Cases
### TC-ST-N2 (AC-01)
**Given** Notifications subscreen.
**When** it is rendered.
**Then** Alert Preferences (Local) · 3 Active shows three switch rows all ON: Danger and Rating Watch Alerts (CRISIL/ICRA negative outlook & downgrade advisories), Payout & Coupon Reminders (3-day advance notice for scheduled ECS credits), Depository Mismatch Alerts (Flag CAS discrepancies between NSDL/CDSL); caption Defaults: all alerts enabled.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-161-alert-preference-toggles-all-default-on.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need alert preference toggles (all default on) so that notifications behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Settings · Notifications — locked design: `frontend/confirmed/settings/settings_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-161 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-161-alert-preference-toggles-all-default-on.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH14-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
