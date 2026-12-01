---
id: FEAT-072
title: Monthly → target exclusivity (rule)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 02466450346fb320ab1a7b62d56c136d3cd15f5eff7734869364d70203040519
---
# Feature: Monthly → target exclusivity (rule)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-072):** Deliver Monthly → target exclusivity (rule) for Goals exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Goals.
## 2. Acceptance Criteria
- **AC-01** (→ GL-25): Given create or edit form with amount ₹50,000 and dates spanning 22 months; When the amount is entered; Then target auto-derives as ₹11,00,000 read-only; the form never offers a target input
- **2.5 note (unhappy paths):** N/A — GL-25 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (GL-25):** The form SHALL take ONLY the monthly amount; target SHALL derive automatically as Amount x months (read-only) — the old target-OR-monthly dual entry is removed with the locked form.
- **Scene (monthly only):** form takes ONLY the monthly amount.
- **Scene (target derives):** target = Amount x months, read-only.
- **Scene (must-not):** the old target-OR-monthly exclusive input pattern must not exist.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Monthly → target exclusivity (rule) in Goals; no schema change.
- **4.4 Dependents:** components cited by FCM: G5 Create Form + G4 Auto Readout Card.
- **4.5 Clients of contract:** the locked design file for Goals is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-072 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The derivation rule holds: invested and returns auto-track from portfolio sources, and the form takes only the monthly amount with target derived.
**Starting state (5.2):** Portfolio data present (or empty); goal form or detail rendered under the rules.
**Finished (5.3):** Invested derives from purchase dates, returns from bond interest (both never typed); target = Amount x months read-only; reading surfaces show no target; negative months signal takes precedence.
**Alternates (5.4):** Empty portfolio → zero derived values with defined placeholders; rule still holds.
**Branch rule (5.5):** Monthly input → derived target; any attempt at manual entry has no control (must-not).
**Error paths (5.7–5.10):** Derivation source missing → zeros with defined empty treatment; never user-typed fallback.
**Boundaries (5.8):** Zero investment months show ₹0 invested; returns show even with zero investment.
**States (5.11):** derived / zero-derived / source-updating.
**End states (5.18):** values-derived; or form-saved; or blocker-raised (manual control found).

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- GL-25 → **TC-GL-25** (LOCAL, planned): target auto-derives as ₹11,00,000 read-only; the form never offers a target input

## 8. Test Cases
### TC-GL-25 (AC-01)
**Given** create or edit form with amount ₹50,000 and dates spanning 22 months.
**When** the amount is entered.
**Then** target auto-derives as ₹11,00,000 read-only; the form never offers a target input.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-072-monthly-target-exclusivity-rule.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need monthly → target exclusivity (rule) so that goals behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Goals — locked design: `frontend/confirmed/goals/goals_single_page_base.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-072 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-072-monthly-target-exclusivity-rule.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH23 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
