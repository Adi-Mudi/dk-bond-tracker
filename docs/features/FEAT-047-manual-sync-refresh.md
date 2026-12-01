---
id: FEAT-047
title: Manual sync / refresh
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 71d3a57a9de7bc891fa3978654c0664adbc195ba8bd068b81dae09d286de7048
---
# Feature: Manual sync / refresh
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-047):** Deliver Manual sync / refresh for Watchlist · states/scroll/shell exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · states/scroll/shell.
## 2. Acceptance Criteria
- **AC-01** (→ WL-H7): Given any watchlist screen; When sync tapped; Then icon spins until done/error; within cooldown a wait message shows

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-H7):** Manual sync SHALL spin until refresh completes or errors and respect the refresh cooldown (429).
- **Scene (trigger):** manual sync shows activity then refreshes data in place.
- **Scene (no dupes):** repeated sync never duplicates rows.
- **Scene (failure):** failure shows red state per FEAT-220 until a later success.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Manual sync / refresh in Watchlist · states/scroll/shell; no schema change.
- **4.4 Dependents:** components cited by FCM: E1 Top App Bar · E15 IconButton.
- **4.5 Clients of contract:** the locked design file for Watchlist · states/scroll/shell is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-047 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** User triggers manual sync; the sync control shows activity; data refreshes in place with updated values and last-fetched time.
**Starting state (5.2):** Any screen with the shell top bar; existing data loaded or empty.
**Finished (5.3):** Data reloaded; sync control returns to synced state with fresh relative time; no duplicate rows.
**Alternates (5.4):** Auto-fetch (coming soon) is separate — manual sync is the only active refresh path.
**Branch rule (5.5):** Success → accent + just now; failure → red failure state per FEAT-220.
**Error paths (5.7–5.10):** Sync failure shows the red failure state until a later success; network offline shows retry.
**Boundaries (5.8):** Rapid repeated sync taps coalesce — one in-flight request, no queue pileup.
**States (5.11):** idle / syncing / success / failure.
**End states (5.18):** synced-fresh; or failure-red-awaiting-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-H7 → **TC-WL-H7** (LOCAL, planned): icon spins until done/error; within cooldown a wait message shows

## 8. Test Cases
### TC-WL-H7 (AC-01)
**Given** any watchlist screen.
**When** sync tapped.
**Then** icon spins until done/error; within cooldown a wait message shows.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-047-manual-sync-refresh.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need manual sync / refresh so that states/scroll/shell behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · states/scroll/shell — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-047 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-047-manual-sync-refresh.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH7-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
