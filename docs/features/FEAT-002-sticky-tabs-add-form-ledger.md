---
id: FEAT-002
title: Sticky tabs (ADD FORM \| LEDGER)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: c4873f877d08391cd51d9498fa4b0db867a11c9dcc6aa8710d5ac661b8545560
---
# Feature: Sticky tabs (ADD FORM \| LEDGER)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-002):** Deliver Sticky tabs (ADD FORM \| LEDGER) for App shell (all pages) exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for App shell (all pages).
## 2. Acceptance Criteria
- **AC-01** (→ WL-A2): Given watchlist with data; When content is scrolled; Then tabs stay pinned and counts match ledger totals
- **2.5 note (unhappy paths):** N/A — WL-A2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-A2):** Watchlist SHALL show sticky ADD FORM and LEDGER tabs with live counts.
- **Scene (sticky):** tabs pin under the top bar while content scrolls; tab row never scrolls away.
- **Scene (zero items):** ADD FORM (0) and LEDGER (0) show zero counts without layout jump.
- **Scene (switch):** switching tabs preserves each tab scroll position and form draft state.
- **Scene (live count):** saving a bond increments the LEDGER count in the same render.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Sticky tabs (ADD FORM \| LEDGER) in App shell (all pages); no schema change.
- **4.4 Dependents:** components cited by FCM: KIT33 Segmented control (tabs).
- **4.5 Clients of contract:** the locked design file for App shell (all pages) is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-002 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the locked App shell (all pages) entry state, the user sees Sticky tabs (ADD FORM \| LEDGER) rendered per the locked design and completes the area's primary task.
**Starting state (5.2):** App shell per app_frame contract; user on the App shell (all pages) screen.
**Finished (5.3):** All AC-xx for FEAT-002 pass against the locked design.
**Alternates (5.4):** Back navigation returns to parent with state preserved (per area flow).
**Branch rule (5.5):** Active tab/filter selection determines which view renders.
**Error paths (5.7–5.10):** per mapped requirements — see AC list; every error state offers a way back.
**5.7 N/A note:** no failure-mode AC in WL-A2 — see 2.5 note.
**Boundaries (5.8):** zero / one / many data rows per locked empty-state and list designs.
**States (5.11):** idle, loading, empty, error, success — as defined in locked App shell (all pages) frames.
**End states (5.18):** completed view, cancelled/back, error-with-retry — per locked design.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-A2 → **TC-WL-A2** (LOCAL, planned): tabs stay pinned and counts match ledger totals

## 8. Test Cases
### TC-WL-A2 (AC-01)
**Given** watchlist with data.
**When** content is scrolled.
**Then** tabs stay pinned and counts match ledger totals.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-002-sticky-tabs-add-form-ledger.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need sticky tabs (add form \| ledger) so that app shell (all pages) behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** App shell (all pages) — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-002 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-002-sticky-tabs-add-form-ledger.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-11-30 (AGY BATCH2-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
