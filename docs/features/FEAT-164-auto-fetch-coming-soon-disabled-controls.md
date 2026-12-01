---
id: FEAT-164
title: Auto-fetch COMING SOON (disabled controls)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: d8c837702b5ddbe69704c610d21c7e0316eb96bdec968a0ef2dc4b336910fdce
---
# Feature: Auto-fetch COMING SOON (disabled controls)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-164):** Deliver Auto-fetch COMING SOON (disabled controls) for Settings · Data & Backup exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Settings · Data & Backup.
## 2. Acceptance Criteria
- **AC-01** (→ ST-D2): Given Data and Backup subscreen; When it is rendered; Then Auto-Fetch Service section shows COMING SOON badge, master switch OFF and disabled, Sync now button disabled, Last synced — never, helper: Heads-up: auto-fetch is coming soon — not yet available…
- **AC-02** (→ ST-D2): Given the Settings root renders; When the overview Auto-fetch row is shown; Then row shows COMING SOON pill with value Never synced
- **2.5 note (unhappy paths):** N/A — ST-D2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (ST-D2):** Auto-fetch SHALL be presented as COMING SOON: OFF, controls disabled, heads-up helper (developer ruling: mark the option coming soon).
- **Scene (coming soon):** COMING SOON badge shown; master switch OFF and disabled.
- **Scene (children disabled):** Sync now disabled; no enable path in current build.
- **Scene (helper):** heads-up helper text explains coming-soon status.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Auto-fetch COMING SOON (disabled controls) in Settings · Data & Backup; no schema change.
- **4.4 Dependents:** components cited by FCM: S6 Master Switch Card (disabled) · E20 Badge (COMING SOON) · S9 Info Callout.
- **4.5 Clients of contract:** the locked design file for Settings · Data & Backup is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-164 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From Settings the user opens Data and Backup, reads the Google Drive status (or connects), and sees snapshot status — no local export controls exist anywhere.
**Starting state (5.2):** Data subscreen; defaults Drive not connected, auto-fetch disabled (COMING SOON).
**Finished (5.3):** Drive connection state and snapshot rows render correctly; zero local file buttons.
**Alternates (5.4):** Connect Google Drive starts the Google auth path (implementation); auto-fetch remains disabled (coming soon).
**Branch rule (5.5):** connected vs not-connected states; auto-fetch never enabled (coming soon).
**Error paths (5.7–5.10):** Drive connect failure shows defined error + retry; snapshot read failure shows retry.
**Boundaries (5.8):** Snapshot rows render defined values (Schema/Hashing/Records).
**States (5.11):** disconnected / connecting / connected / error.
**End states (5.18):** drive-connected; or read-only-viewed; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- ST-D2 → **TC-ST-D2** (LOCAL, planned): Auto-Fetch Service section shows COMING SOON badge, master switch OFF and disabled, Sync now button disabled, Last synced — never, helper: Heads-up: auto-fetch is coming soon — not yet available… | THEN: row shows COMING SOON pill with value Never synced

## 8. Test Cases
### TC-ST-D2 (AC-01)
**Given** Data and Backup subscreen.
**When** it is rendered.
**Then** Auto-Fetch Service section shows COMING SOON badge, master switch OFF and disabled, Sync now button disabled, Last synced — never, helper: Heads-up: auto-fetch is coming soon — not yet available….
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-ST-D2 (AC-02)
**Given** the Settings root renders.
**When** the overview Auto-fetch row is shown.
**Then** row shows COMING SOON pill with value Never synced.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-164-auto-fetch-coming-soon-disabled-controls.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need auto-fetch coming soon (disabled controls) so that data & backup behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Settings · Data & Backup — locked design: `frontend/confirmed/settings/settings_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-164 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-164-auto-fetch-coming-soon-disabled-controls.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH15 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
