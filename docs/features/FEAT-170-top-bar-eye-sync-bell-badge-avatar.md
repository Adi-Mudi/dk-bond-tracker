---
id: FEAT-170
title: Top bar (eye + sync + bell badge + avatar)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 15f7e3801470fa56804f61c8504119851cab88cffe159c1ef671fc53768c5e21
---
# Feature: Top bar (eye + sync + bell badge + avatar)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-170):** Deliver Top bar (eye + sync + bell badge + avatar) for Alerts · App shell exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Alerts · App shell.
## 2. Acceptance Criteria
- **AC-01** (→ AL-A1): Given any alerts screen; When it is rendered; Then action cluster order: eye-off (Toggle Hide Amounts) → sync → bell with badge → avatar DK; exactly one eye button
- **2.5 note (unhappy paths):** N/A — AL-A1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AL-A1):** The alerts top bar SHALL show brand, hide-amounts eye (next to sync), sync, notifications bell with badge, and avatar.
- **Scene (cross-ref FEAT-218):** cluster order follows the sync-first sweep — Sync → eye-off → Bell → Avatar; pre-sweep AL-A1 quote superseded by FEAT-218.
- **Scene (mask toggle):** eye masks/unmasks amounts in place.
- **Scene (alerts instance):** alerts screens render the same cluster as every page.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Top bar (eye + sync + bell badge + avatar) in Alerts · App shell; no schema change.
- **4.4 Dependents:** components cited by FCM: E1 Top App Bar · E15 IconButton (visibility_off, sync, notifications) · E20 Badge (bell count) · E22 Avatar.
- **4.4x Cross-ref:** pre-sweep AL-A1 quotes eye-off → sync; implementation follows FEAT-218 sync-first order (Sync → eye-off → Bell → Avatar) after the 2026-11-30 sweep.
- **4.5 Clients of contract:** the locked design file for Alerts · App shell is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-170 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From any screen with the app shell mounted, the bar/nav/FAB render per contract and the user reaches their destination.
**Starting state (5.2):** Flutter shell built from static_layout.html; any of the 5 destinations active.
**Finished (5.3):** Cluster/nav/FAB match contract (sync-first, 5-dest, teal FAB) with zero deviations.
**Alternates (5.4):** Back from an inner screen returns to the parent destination with state preserved (content-zone navigation).
**Branch rule (5.5):** Bottom-nav selection switches destination; More opens the secondary sheet.
**Error paths (5.7–5.10):** Shell chrome renders even when content errors — content error states never alter bar/nav order.
**Boundaries (5.8):** Cluster icons at badge 0 / 2 / 99+; FAB present/hidden states.
**States (5.11):** bar states: synced / syncing / failure-red; content states independent of chrome.
**End states (5.18):** destination reached; or back to parent; or content-error with shell intact.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AL-A1 → **TC-AL-A1** (LOCAL, planned): action cluster order: eye-off (Toggle Hide Amounts) → sync → bell with badge → avatar DK; exactly one eye button

## 8. Test Cases
### TC-AL-A1 (AC-01)
**Given** any alerts screen.
**When** it is rendered.
**Then** action cluster order: eye-off (Toggle Hide Amounts) → sync → bell with badge → avatar DK; exactly one eye button.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-170-top-bar-eye-sync-bell-badge-avatar.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need top bar (eye + sync + bell badge + avatar) so that app shell behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Alerts · App shell — locked design: `frontend/confirmed/alerts/alerts_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-170 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-170-top-bar-eye-sync-bell-badge-avatar.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH15 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
