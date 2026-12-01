---
id: FEAT-117
title: ₹ / date / grouping rules
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: d0537b30307febab2f2d972bafa255cc9b4f0b9a615aa562d002828e0cf3b8a4
---
# Feature: ₹ / date / grouping rules
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-117):** Deliver ₹ / date / grouping rules for Portfolio · Cross-cutting exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Portfolio · Cross-cutting.
## 2. Acceptance Criteria
- **AC-01** (→ PF-X4): Given any amount/date rendered; When inspected; Then ₹1,00,000 grouping and 15 Nov 2024 format throughout
- **2.5 note (unhappy paths):** N/A — PF-X4 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (PF-X4):** Amounts SHALL use ₹ with Indian digit grouping; dates SHALL use DD Mon YYYY.
- **Scene (month boundary):** date grouping at month edges follows the FY/month rule exactly.
- **Scene (midnight):** records dated midnight group into the correct bucket.
- **Scene (timezone):** grouping uses the defined timezone rule; no off-by-one-day drift.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of ₹ / date / grouping rules in Portfolio · Cross-cutting; no schema change.
- **4.4 Dependents:** components cited by FCM: data formatting rules (no UI component).
- **4.5 Clients of contract:** the locked design file for Portfolio · Cross-cutting is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-117 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The operation completes against the existing backend contract with defined timing/atomicity; the client observes the defined result exactly once.
**Starting state (5.2):** Existing API/schema unchanged (additive-only unless the spec marks breaking); caller holds required inputs.
**Finished (5.3):** Result matches the contract; no double-post; response within the defined bound; state consistent client+server.
**Alternates (5.4):** Offline path follows the defined local-first/fallback rule; idempotent retry never duplicates.
**Branch rule (5.5):** Success → committed result; failure → defined error copy + retry; offline → defined fallback.
**Error paths (5.7–5.10):** Timeout/error shows the spec error copy and a retry action; never a silent failure; internals never leak.
**Boundaries (5.8):** Response time, grouping boundaries, and scope limits per the mapped requirement.
**States (5.11):** idle / in-flight / success / error / offline.
**End states (5.18):** committed-result; or error-with-retry; or offline-queued/defined-fallback.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- PF-X4 → **TC-PF-X4** (LOCAL, planned): ₹1,00,000 grouping and 15 Nov 2024 format throughout

## 8. Test Cases
### TC-PF-X4 (AC-01)
**Given** any amount/date rendered.
**When** inspected.
**Then** ₹1,00,000 grouping and 15 Nov 2024 format throughout.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-117-date-grouping-rules.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need ₹ / date / grouping rules so that cross-cutting behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Portfolio · Cross-cutting — locked design: `frontend/confirmed/portfolio/portfolio_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-117 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-117-date-grouping-rules.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH10 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
