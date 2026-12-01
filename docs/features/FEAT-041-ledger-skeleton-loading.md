---
id: FEAT-041
title: Ledger skeleton loading
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: c05e1c747865127275300315984f5baab05a3b399fda629e5cda934a49bc9118
---
# Feature: Ledger skeleton loading
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-041):** Deliver Ledger skeleton loading for Watchlist · states/scroll/shell exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · states/scroll/shell.
## 2. Acceptance Criteria
- **AC-01** (→ WL-H1): Given refresh or first load runs; When the ledger renders; Then grey skeleton cards matching W1 layout appear until data lands
- **2.5 note (unhappy paths):** N/A — WL-H1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-H1):** The ledger SHALL show company-card-shaped skeletons while loading — never a spinner.
- **Scene (skeleton):** ledger skeleton shows while data loads — no layout jump on resolve.
- **Scene (resolve):** skeleton swaps to content in one commit; no flash of empty.
- **Scene (slow):** skeleton persists for the whole load; never a blank white gap.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Ledger skeleton loading in Watchlist · states/scroll/shell; no schema change.
- **4.4 Dependents:** components cited by FCM: W10 Ledger Skeleton.
- **4.5 Clients of contract:** the locked design file for Watchlist · states/scroll/shell is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-041 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the watchlist the user sees the integrated company-first ledger with header counts, status pills, and rows in priority order; a row tap opens its actions/detail.
**Starting state (5.2):** Watchlist page with ≥1 holding; header invested total and counts computed from data.
**Finished (5.3):** Cards render merged by company with 4-tier pills; header counts match the underlying rows exactly.
**Alternates (5.4):** Held rows render with the HELD label and guarded actions; watch rows expose Move/Details.
**Branch rule (5.5):** Status filter chips filter the list; row actions differ by kind (held/watch/matured).
**Error paths (5.7–5.10):** Zero holdings shows the empty state with Add first bond CTA; load failure shows retry.
**Boundaries (5.8):** Zero / one / many holdings; counts at 0 render as 0; matured rows dimmed last.
**States (5.11):** loading / empty / populated / filtered / error.
**End states (5.18):** row-action completed; or filtered view; or empty-with-CTA.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-H1 → **TC-WL-H1** (LOCAL, planned): grey skeleton cards matching W1 layout appear until data lands

## 8. Test Cases
### TC-WL-H1 (AC-01)
**Given** refresh or first load runs.
**When** the ledger renders.
**Then** grey skeleton cards matching W1 layout appear until data lands.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-041-ledger-skeleton-loading.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need ledger skeleton loading so that states/scroll/shell behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · states/scroll/shell — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-041 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-041-ledger-skeleton-loading.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH6-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
