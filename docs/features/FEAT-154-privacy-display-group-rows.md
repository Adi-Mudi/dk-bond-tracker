---
id: FEAT-154
title: Privacy & Display group rows
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 395c272026f39203432ac8af886551515baa4057d002287d7937a9a3c5f01de4
---
# Feature: Privacy & Display group rows
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-154):** Deliver Privacy & Display group rows for Settings · Overview exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Settings · Overview.
## 2. Acceptance Criteria
- **AC-01** (→ ST-O2): Given the Settings root renders; When the Privacy & Display group is shown; Then three rows present in order: Hide amounts (Off), Biometric lock (On), App lock timeout with NEW pill (Immediate)
- **2.5 note (unhappy paths):** N/A — ST-O2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (ST-O2):** The overview SHALL group Privacy & Display rows: Hide amounts, Biometric lock, App lock timeout (NEW).
- **Scene (three rows):** Hide amounts, Biometric lock, App lock timeout render with values.
- **Scene (NEW pill):** App lock timeout carries the NEW pill.
- **Scene (chevron):** each row navigates or expands per its defined behavior.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Privacy & Display group rows in Settings · Overview; no schema change.
- **4.4 Dependents:** components cited by FCM: S1 Settings Overview Row · S2 Settings Group Header · E20 Badge (NEW).
- **4.5 Clients of contract:** the locked design file for Settings · Overview is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-154 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From Settings the user reads the overview rows with current values and taps a row to open its subscreen; returning shows the updated value.
**Starting state (5.2):** Settings root; shell contract active; overview grouped rows rendered.
**Finished (5.3):** Every row shows its current value + chevron; navigation round-trip updates values.
**Alternates (5.4):** Direct subscreen entry via deep link still renders with back to overview.
**Branch rule (5.5):** Row selection maps to exactly one subscreen.
**Error paths (5.7–5.10):** Subscreen load failure → retry; overview chrome intact.
**Boundaries (5.8):** Values at defaults; counts (3 active etc.) render; zero-value rows defined.
**States (5.11):** loading / populated / error.
**End states (5.18):** value-read; or subscreen-entered; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- ST-O2 → **TC-ST-O2** (LOCAL, planned): three rows present in order: Hide amounts (Off), Biometric lock (On), App lock timeout with NEW pill (Immediate)

## 8. Test Cases
### TC-ST-O2 (AC-01)
**Given** the Settings root renders.
**When** the Privacy & Display group is shown.
**Then** three rows present in order: Hide amounts (Off), Biometric lock (On), App lock timeout with NEW pill (Immediate).
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-154-privacy-display-group-rows.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need privacy & display group rows so that overview behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Settings · Overview — locked design: `frontend/confirmed/settings/settings_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-154 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-154-privacy-display-group-rows.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH14-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
