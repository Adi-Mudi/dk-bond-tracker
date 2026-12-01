---
id: FEAT-222
title: Universal elements contract (E1–E22)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: bb7a265ecb3ca157e56cb73598aec95f930c1f62fe6ef796bad7764be877dc51
---
# Feature: Universal elements contract (E1–E22)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-222):** Deliver Universal elements contract (E1–E22) for Essentials · Design system exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Essentials · Design system.
## 2. Acceptance Criteria
- **AC-01** (→ ES-1): Given any page builds a shared element; When the element is instantiated; Then it matches the E-id contract from app_essentials § Elements (E1–E22); page-specific look is forbidden for shared elements
- **2.5 note (unhappy paths):** N/A — ES-1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (ES-1):** The design system SHALL define 22 universal elements (E1–E22) as the shared contract: Top App Bar, Bottom Nav, buttons, inputs, toggles, pills, badges, avatar, etc. — reused on ≥2 pages with identical look/behaviour (props in, callbacks out, no store coupling).
- **Scene (contract):** any page instantiating a shared element matches its E-id contract from app_essentials § Elements (E1–E22) — props in, callbacks out, no store coupling.
- **Scene (identical look):** the same E-id renders identically on every page that uses it (reused on >=2 pages).
- **Scene (must-not):** page-specific look for a shared element = blocker.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Universal elements contract (E1–E22) in Essentials · Design system; no schema change.
- **4.4 Dependents:** components cited by FCM: E1–E22 (the contract itself).
- **4.5 Clients of contract:** the locked design file for Essentials · Design system is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-222 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The designer or builder consults the design-system contract (element E-id, kit registry id, gallery specimen, reuse-map side, or DS binding) and applies it on a page with zero invented duplicates.
**Starting state (5.2):** Design-system asset 4248452823204668669 published; app_essentials and app_components registries available.
**Finished (5.3):** The shared element or component matches its contract (E1–E22 or KIT id) with identical look/behaviour across >=2 pages; gallery specimens render with Nordic tokens and rule annotations; every FCM citation resolves to Section A or B; locked pages carry the DS binding.
**Alternates (5.4):** Page-specific needs are classified in reuse-map Section B (page-only) instead of being forced into the shared kit.
**Branch rule (5.5):** Shared need → contract/kit lookup; page-only need → Section B; gallery is the visual reference either way.
**Error paths (5.7–5.10):** Missing registry entry → designer adds it to the kit before page work; a contract mismatch on a page is a blocker.
**Boundaries (5.8):** 22 universal elements (E1–E22); 40 kit types; zero page-specific looks for shared elements.
**States (5.11):** contract-applied / gallery-open / mismatch-blocked.
**End states (5.18):** element-conformant; or classified-page-only; or blocker-raised.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- ES-1 → **TC-ES-1** (LOCAL, planned): it matches the E-id contract from app_essentials § Elements (E1–E22); page-specific look is forbidden for shared elements

## 8. Test Cases
### TC-ES-1 (AC-01)
**Given** any page builds a shared element.
**When** the element is instantiated.
**Then** it matches the E-id contract from app_essentials § Elements (E1–E22); page-specific look is forbidden for shared elements.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-222-universal-elements-contract-e1-e22.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need universal elements contract (e1–e22) so that design system behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Essentials · Design system — locked design: `frontend/confirmed/essentials/elements_gallery.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-222 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-222-universal-elements-contract-e1-e22.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH20 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
