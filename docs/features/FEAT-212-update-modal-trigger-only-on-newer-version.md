---
id: FEAT-212
title: Update modal trigger (only on newer version)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 7a602cb54ce7fc0e4ddfe7581a447c3fb027576ef8b0970d33e7003599d19ad8
---
# Feature: Update modal trigger (only on newer version)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-212):** Deliver Update modal trigger (only on newer version) for About · Update exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for About · Update.
## 2. Acceptance Criteria
- **AC-01** (→ AB-U1): Given app opens with current version; When no newer version exists; Then no modal is shown anywhere on About or at launch
- **AC-02** (→ AB-U1): Given a newer version exists; When check completes; Then the update modal appears automatically
- **2.5 note (unhappy paths):** N/A — AB-U1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AB-U1):** The update modal SHALL appear ONLY when a newer version exists — silent on current builds.
- **Scene (current build):** app opens with current version → no modal anywhere on About or at launch.
- **Scene (newer exists):** check completes with a newer version → update modal appears automatically.
- **Scene (must-not):** modal must not appear on current builds (silent).
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Update modal trigger (only on newer version) in About · Update; no schema change.
- **4.4 Dependents:** components cited by FCM: rules note (no UI component).
- **4.5 Clients of contract:** the locked design file for About · Update is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-212 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** When a newer version exists the update modal appears and the user picks Update now, Later, or Remind me tomorrow.
**Starting state (5.2):** Update check completed and found a newer version (or app launch with newer available).
**Finished (5.3):** Modal shows auto_awesome icon, Update available headline, v1.0.4 → v1.0.5 bump, release-notes body, close X; stacked full-width Update now (accent fill), Later (outline), Remind me tomorrow (text link), all >=48px; Later/Remind dismiss without updating.
**Alternates (5.4):** Current build → no modal anywhere (silent per AB-U1).
**Branch rule (5.5):** Update now → update flow; Later → dismiss now; Remind me tomorrow → dismiss until next day.
**Error paths (5.7–5.10):** Update download failure → defined error with retry inside the modal; modal never half-dismisses.
**Boundaries (5.8):** Long release notes scroll inside the card (radius 16 over dimmed scrim) without clipping actions.
**States (5.11):** hidden / shown / updating / error.
**End states (5.18):** update-started; or dismissed-later; or dismissed-remind; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AB-U1 → **TC-AB-U1** (LOCAL, planned): no modal is shown anywhere on About or at launch | THEN: the update modal appears automatically

## 8. Test Cases
### TC-AB-U1 (AC-01)
**Given** app opens with current version.
**When** no newer version exists.
**Then** no modal is shown anywhere on About or at launch.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-AB-U1 (AC-02)
**Given** a newer version exists.
**When** check completes.
**Then** the update modal appears automatically.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-212-update-modal-trigger-only-on-newer-version.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need update modal trigger (only on newer version) so that update behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** About · Update — locked design: `frontend/confirmed/about/about_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-212 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-212-update-modal-trigger-only-on-newer-version.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH19 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
