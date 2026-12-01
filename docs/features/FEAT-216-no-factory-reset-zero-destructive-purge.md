---
id: FEAT-216
title: No factory reset (zero destructive purge)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 13ed322aa47c4633a210de85b96dcaea26db78649ae27686b5122c5447dccd50
---
# Feature: No factory reset (zero destructive purge)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-216):** Deliver No factory reset (zero destructive purge) for About · Cross-cutting exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for About · Cross-cutting.
## 2. Acceptance Criteria
- **AC-01** (→ AB-X2): Given the design is scanned; When destructive controls are searched; Then no factory reset / clear-all exists; footer badge reads ZERO DESTRUCTIVE PURGE
- **2.5 note (unhappy paths):** N/A — AB-X2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AB-X2):** About SHALL NOT offer factory reset / destructive purge (developer ruling).
- **Scene (no purge):** no factory reset / clear-all control exists on any about screen.
- **Scene (badge):** footer badge reads ZERO DESTRUCTIVE PURGE.
- **Scene (must-not):** introducing a destructive purge control = blocker.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of No factory reset (zero destructive purge) in About · Cross-cutting; no schema change.
- **4.4 Dependents:** components cited by FCM: exclusion rule (no UI component).
- **4.5 Clients of contract:** the locked design file for About · Cross-cutting is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-216 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user opens any about screen and the design-constraint holds: single Nordic theme, zero destructive purge, zero export/CSV surfaces.
**Starting state (5.2):** About area rendered from locked frames; no theme state to set (single theme only).
**Finished (5.3):** Constraint verified on every about frame — palette, no-purge badge, and no-export scan all pass; backup stays Google Drive via Google auth only (Settings).
**Alternates (5.4):** Cross-cutting rule applies identically on identity, provenance, and update-modal surfaces.
**Branch rule (5.5):** Each about screen either conforms or blocks — there is no alternate theme or export branch.
**Error paths (5.7–5.10):** A violated constraint (theme picker, purge control, CSV/export button) is a blocker reported before sign-off.
**Boundaries (5.8):** Scan covers all about frames; footer badge reads ZERO DESTRUCTIVE PURGE.
**States (5.11):** conforming / blocker-found.
**End states (5.18):** verified-conforming; or blocker-raised.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AB-X2 → **TC-AB-X2** (LOCAL, planned): no factory reset / clear-all exists; footer badge reads ZERO DESTRUCTIVE PURGE

## 8. Test Cases
### TC-AB-X2 (AC-01)
**Given** the design is scanned.
**When** destructive controls are searched.
**Then** no factory reset / clear-all exists; footer badge reads ZERO DESTRUCTIVE PURGE.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-216-no-factory-reset-zero-destructive-purge.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need no factory reset (zero destructive purge) so that cross-cutting behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** About · Cross-cutting — locked design: `frontend/confirmed/about/about_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-216 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-216-no-factory-reset-zero-destructive-purge.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH20 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
