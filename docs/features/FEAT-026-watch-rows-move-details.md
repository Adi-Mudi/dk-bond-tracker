---
id: FEAT-026
title: [WATCH] rows (Move + Details)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 88f024ef44d919446e176ea727d71d0357971acedb9bccecbcda21389e980b32
---
# Feature: [WATCH] rows (Move + Details)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-026):** Deliver [WATCH] rows (Move + Details) for Watchlist · integrated ledger exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · integrated ledger.
## 2. Acceptance Criteria
- **AC-01** (→ WL-D5): Given a watch entry; When the row renders; Then meta and yield show; Move opens the form; Details opens the detail screen
- **2.5 note (unhappy paths):** N/A — WL-D5 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-D5):** Watch rows SHALL show broker, cycle/date/structure meta, yield, and Move to Portfolio plus Details actions.
- **Scene (WATCH label):** watch rows show the WATCH label with Move + Details actions.
- **Scene (Move):** Move opens the conversion form pre-filled with the row context.
- **Scene (Details):** Details opens the row detail view; back returns to the same list position.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of [WATCH] rows (Move + Details) in Watchlist · integrated ledger; no schema change.
- **4.4 Dependents:** components cited by FCM: W2 Nested Row (HELD/WATCH) (kind=watch) · E8 Buttons · W12 Detail Header (E1 back-variant, opens on Details).
- **4.5 Clients of contract:** the locked design file for Watchlist · integrated ledger is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-026 row).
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
- WL-D5 → **TC-WL-D5** (LOCAL, planned): meta and yield show; Move opens the form; Details opens the detail screen

## 8. Test Cases
### TC-WL-D5 (AC-01)
**Given** a watch entry.
**When** the row renders.
**Then** meta and yield show; Move opens the form; Details opens the detail screen.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-026-watch-rows-move-details.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need [watch] rows (move + details) so that integrated ledger behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · integrated ledger — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-026 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-026-watch-rows-move-details.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH5-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
