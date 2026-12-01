---
id: FEAT-211
title: Offline-by-design footer
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: a1310d2283937315794afdf8259dc2f4dedb6ba2317b250d60e1d953e47b3897
---
# Feature: Offline-by-design footer
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-211):** Deliver Offline-by-design footer for About · Provenance exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for About · Provenance.
## 2. Acceptance Criteria
- **AC-01** (→ AB-P3): Given About content view; When footer renders; Then shield callout: Offline by design — data never leaves your device.
- **2.5 note (unhappy paths):** N/A — AB-P3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AB-P3):** Provenance SHALL end with the offline-by-design footer.
- **Scene (footer):** shield callout reads Offline by design — data never leaves your device.
- **Scene (placement):** footer ends the provenance list after the four rows.
- **Scene (always visible):** footer renders without scrolling tricks on standard viewports.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Offline-by-design footer in About · Provenance; no schema change.
- **4.4 Dependents:** components cited by FCM: E11 Banner (info footer).
- **4.5 Clients of contract:** the locked design file for About · Provenance is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-211 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user reads the About content: version header with Verified Stable pill, four provenance hairline rows, and the offline-by-design footer.
**Starting state (5.2):** About content view rendered (post first-open identity).
**Finished (5.3):** Version 1.0.4-dev + Verified Stable pill (#28614E/#E6F4EA); rows in order Release notes (v1.0.4 ›), Source code (github.com/dk-bond-tracker, external icon), Feedback & Desk SLA (24 banking hours ›), License (MIT Community ›) each >=48px; footer shield callout Offline by design — data never leaves your device.
**Alternates (5.4):** Release notes row opens the notes view; Source code opens externally.
**Branch rule (5.5):** Row tap → its destination; footer is terminal (no navigation).
**Error paths (5.7–5.10):** External link failure → defined browser error; provenance rows themselves are local content.
**Boundaries (5.8):** Long values wrap; rows never overlap; footer always reachable by scroll.
**States (5.11):** rendered / row-opening / external-launch.
**End states (5.18):** row-opened; or external-launched; or content-scrolled-to-footer.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AB-P3 → **TC-AB-P3** (LOCAL, planned): shield callout: Offline by design — data never leaves your device.

## 8. Test Cases
### TC-AB-P3 (AC-01)
**Given** About content view.
**When** footer renders.
**Then** shield callout: Offline by design — data never leaves your device..
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-211-offline-by-design-footer.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need offline-by-design footer so that provenance behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** About · Provenance — locked design: `frontend/confirmed/about/about_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-211 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-211-offline-by-design-footer.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH19 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
