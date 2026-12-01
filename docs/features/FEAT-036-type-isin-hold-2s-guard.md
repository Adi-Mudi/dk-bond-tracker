---
id: FEAT-036
title: Type-ISIN + hold-2s guard
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: b3434dd164ef0c27e832a4b8f4d7cb335085a4ce60e2358fc083aa9608e59427
---
# Feature: Type-ISIN + hold-2s guard
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-036):** Deliver Type-ISIN + hold-2s guard for Watchlist · Remove flow exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · Remove flow.
## 2. Acceptance Criteria
- **AC-01** (→ WL-F3): Given the guarded dialog; When wrong ISIN is typed or hold is too short; Then removal is blocked; correct ISIN plus 2s hold removes only the watch entry
- **2.5 note (unhappy paths):** N/A — WL-F3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-F3):** Remove SHALL require typing the full ISIN and holding confirm for two seconds; held positions are never deleted here.
- **Scene (type gate):** delete step requires typing the exact ISIN; mismatch aborts with error.
- **Scene (hold 2s):** hold-2s confirm completes only after the full 2-second press; early release aborts.
- **Scene (wrong input):** any wrong character aborts the chain; record intact.
- **Scene (fast tap):** fast repeated taps do not double-confirm.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Type-ISIN + hold-2s guard in Watchlist · Remove flow; no schema change.
- **4.4 Dependents:** components cited by FCM: KIT36 Guarded remove dialog · W4 Hold-2s Confirm · E9 Text Input.
- **4.5 Clients of contract:** the locked design file for Watchlist · Remove flow is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-036 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From a row the user opens overflow, walks the guarded delete chain (confirm → type ISIN → hold), and the record is removed with counts updated.
**Starting state (5.2):** Target record exists; user on the watchlist row with overflow access.
**Finished (5.3):** Record deleted exactly once; list counts decrement; return to list with no ghost row.
**Alternates (5.4):** Held rows block deletion with the guarded message; Cancel at any step aborts with zero change.
**Branch rule (5.5):** Each step gates the next (exact ISIN match, hold-2s confirm); wrong input aborts the chain.
**Error paths (5.7–5.10):** Wrong ISIN shows the mismatch error and aborts; app close mid-chain leaves the record intact (no partial delete).
**Boundaries (5.8):** Chain is exactly 4 steps; held records never deleted (must-not).
**States (5.11):** idle / sheet-open / step-1..4 / aborted / completed / error.
**End states (5.18):** deleted-and-counts-updated; or aborted-unchanged; or blocked-held.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-F3 → **TC-WL-F3** (LOCAL, planned): removal is blocked; correct ISIN plus 2s hold removes only the watch entry

## 8. Test Cases
### TC-WL-F3 (AC-01)
**Given** the guarded dialog.
**When** wrong ISIN is typed or hold is too short.
**Then** removal is blocked; correct ISIN plus 2s hold removes only the watch entry.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-036-type-isin-hold-2s-guard.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need type-isin + hold-2s guard so that remove flow behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · Remove flow — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-036 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-036-type-isin-hold-2s-guard.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH6-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
