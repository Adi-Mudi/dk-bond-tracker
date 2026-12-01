---
id: FEAT-210
title: Provenance hairline rows (notes/source/feedback/license)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 7c7fd3f5ac686f21a45ab05b1a04ff994cbfe73b63a83bb02cc4dd884a53c3ea
---
# Feature: Provenance hairline rows (notes/source/feedback/license)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-210):** Deliver Provenance hairline rows (notes/source/feedback/license) for About · Provenance exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for About · Provenance.
## 2. Acceptance Criteria
- **AC-01** (→ AB-P2): Given About content view; When rows render; Then four thin hairline rows with label + value + chevron/external icon in order: Release notes, Source code, Feedback & Desk SLA, License; each row ≥48px tappable
- **2.5 note (unhappy paths):** N/A — AB-P2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AB-P2):** Provenance SHALL be hairline rows: Release notes (v1.0.4 ›), Source code (github.com/dk-bond-tracker, external icon), Feedback & Desk SLA (24 banking hours ›), License (MIT Community ›).
- **Scene (row order):** Release notes (v1.0.4 ›), Source code (github.com/dk-bond-tracker, external icon), Feedback & Desk SLA (24 banking hours ›), License (MIT Community ›).
- **Scene (touch target):** each row >=48px tappable with label + value + chevron/external icon.
- **Scene (external):** Source code opens externally with the external icon shown.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Provenance hairline rows (notes/source/feedback/license) in About · Provenance; no schema change.
- **4.4 Dependents:** components cited by FCM: B3 Provenance Row · E15 IconButton (open_in_new).
- **4.5 Clients of contract:** the locked design file for About · Provenance is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-210 row).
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
- AB-P2 → **TC-AB-P2** (LOCAL, planned): four thin hairline rows with label + value + chevron/external icon in order: Release notes, Source code, Feedback & Desk SLA, License; each row ≥48px tappable

## 8. Test Cases
### TC-AB-P2 (AC-01)
**Given** About content view.
**When** rows render.
**Then** four thin hairline rows with label + value + chevron/external icon in order: Release notes, Source code, Feedback & Desk SLA, License; each row ≥48px tappable.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-210-provenance-hairline-rows-notes-source-feedback-license.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need provenance hairline rows (notes/source/feedback/license) so that provenance behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** About · Provenance — locked design: `frontend/confirmed/about/about_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-210 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-210-provenance-hairline-rows-notes-source-feedback-license.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH19 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
