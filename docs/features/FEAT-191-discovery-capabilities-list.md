---
id: FEAT-191
title: Discovery Capabilities list
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 21924db2381ee15695f5441987fbb8cbd9c8eed74f8b7b759db553daddd9a3b7
---
# Feature: Discovery Capabilities list
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-191):** Deliver Discovery Capabilities list for Search · First open exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · First open.
## 2. Acceptance Criteria
- **AC-01** (→ SE-E2): Given the user opens search; When capabilities render; Then three rows: 12# 12-digit ISIN lookup — Instant NSDL/CDSL fetch & depository master sync; Depository Covenants — Coupon schedules, CRISIL/ICRA rating revisions; Financial Goals — Map payouts directly into targeted retirement pools
- **2.5 note (unhappy paths):** N/A — SE-E2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-E2):** First open SHALL list Discovery Capabilities: 12-digit ISIN lookup, Depository Covenants, Financial Goals with subtitles.
- **Scene (three rows):** 12# 12-digit ISIN lookup — Instant NSDL/CDSL fetch & depository master sync; Depository Covenants — Coupon schedules, CRISIL/ICRA rating revisions; Financial Goals — Map payouts directly into targeted retirement pools.
- **Scene (order):** the three capability rows keep the listed order.
- **Scene (first open only):** capabilities render on first open with the zero state, not after results appear.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Discovery Capabilities list in Search · First open; no schema change.
- **4.4 Dependents:** components cited by FCM: Q3 Discovery Capability Row.
- **4.5 Clients of contract:** the locked design file for Search · First open is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-191 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** On first open the user reads the Discovery Capabilities list with its three titled rows.
**Starting state (5.2):** Search first open; capabilities section visible alongside the zero state.
**Finished (5.3):** Three rows rendered in order: 12# 12-digit ISIN lookup — Instant NSDL/CDSL fetch & depository master sync; Depository Covenants — Coupon schedules, CRISIL/ICRA rating revisions; Financial Goals — Map payouts directly into targeted retirement pools.
**Alternates (5.4):** After results appear the capabilities list is replaced by results (first-open only).
**Branch rule (5.5):** First open → capabilities; query entered → results take over.
**Error paths (5.7–5.10):** Capabilities are static content — no network dependency, no error state.
**Boundaries (5.8):** Long subtitles wrap without clipping; row order never reorders.
**States (5.11):** first-open / superseded-by-results.
**End states (5.18):** capabilities-shown; or superseded-by-results.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-E2 → **TC-SE-E2** (LOCAL, planned): three rows: 12# 12-digit ISIN lookup — Instant NSDL/CDSL fetch & depository master sync; Depository Covenants — Coupon schedules, CRISIL/ICRA rating revisions; Financial Goals — Map payouts directly into targeted retirement pools

## 8. Test Cases
### TC-SE-E2 (AC-01)
**Given** the user opens search.
**When** capabilities render.
**Then** three rows: 12# 12-digit ISIN lookup — Instant NSDL/CDSL fetch & depository master sync; Depository Covenants — Coupon schedules, CRISIL/ICRA rating revisions; Financial Goals — Map payouts directly into targeted retirement pools.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-191-discovery-capabilities-list.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need discovery capabilities list so that first open behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · First open — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-191 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-191-discovery-capabilities-list.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
