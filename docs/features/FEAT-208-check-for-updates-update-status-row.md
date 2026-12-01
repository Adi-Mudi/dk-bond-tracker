---
id: FEAT-208
title: Check for updates + Update status row
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 2106d72972eb8fbc2de98fb381dac94bf6a5291a5efc0e897e498f875f48293b
---
# Feature: Check for updates + Update status row
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-208):** Deliver Check for updates + Update status row for About · First open exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for About · First open.
## 2. Acceptance Criteria
- **AC-01** (→ AB-F2): Given First open renders; When controls appear; Then primary Check for updates button (accent) + status row schedule Update status — not checked in slate; tapping check runs the update check and updates the status row
- **2.5 note (unhappy paths):** N/A — AB-F2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AB-F2):** First open SHALL offer Check for updates with an Update status row (not checked by default).
- **Scene (controls):** primary Check for updates button (accent) + status row Update status — not checked in slate.
- **Scene (tap check):** tapping check runs the update check and updates the status row.
- **Scene (default):** status starts not-checked until the user taps.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Check for updates + Update status row in About · First open; no schema change.
- **4.4 Dependents:** components cited by FCM: E8 Buttons (Check for updates) · B4 Update Status Row.
- **4.5 Clients of contract:** the locked design file for About · First open is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-208 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user taps Check for updates and reads the Update status row update.
**Starting state (5.2):** About first open; Update status row shows not checked in slate.
**Finished (5.3):** Check runs and the status row updates to the check result (current or newer available).
**Alternates (5.4):** Newer version found → update modal flow (AB-U1) takes over.
**Branch rule (5.5):** No newer → status stays current; newer exists → modal appears.
**Error paths (5.7–5.10):** Check network failure → status row shows the defined failure copy with retry; no modal.
**Boundaries (5.8):** Repeated taps are coalesced while a check is in flight.
**States (5.11):** not-checked / checking / current / newer / failed.
**End states (5.18):** status-updated; or modal-opened; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AB-F2 → **TC-AB-F2** (LOCAL, planned): primary Check for updates button (accent) + status row schedule Update status — not checked in slate; tapping check runs the update check and updates the status row

## 8. Test Cases
### TC-AB-F2 (AC-01)
**Given** First open renders.
**When** controls appear.
**Then** primary Check for updates button (accent) + status row schedule Update status — not checked in slate; tapping check runs the update check and updates the status row.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-208-check-for-updates-update-status-row.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need check for updates + update status row so that first open behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** About · First open — locked design: `frontend/confirmed/about/about_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-208 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-208-check-for-updates-update-status-row.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH19 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
