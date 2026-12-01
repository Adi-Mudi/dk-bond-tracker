---
id: FEAT-034
title: 4-step buried delete
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 640fe57dd8fcd9000c2d4d80268b58d8ce1cb72d3f604d3db6b5d6aa72bc5b92
---
# Feature: 4-step buried delete
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-034):** Deliver 4-step buried delete for Watchlist · Remove flow exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · Remove flow.
## 2. Acceptance Criteria
- **AC-01** (→ WL-F1): Given any watch card; When inspected; Then no on-card delete exists; the four-step chain is reachable
- **2.5 note (unhappy paths):** N/A — WL-F1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-F1):** Delete SHALL be buried: Details, overflow menu, bottom sheet, guarded dialog — never on-card.
- **Scene (4-step chain):** delete requires exactly 4 steps in order; skipping is impossible.
- **Scene (type ISIN):** wrong typed ISIN aborts with mismatch error; record intact.
- **Scene (held):** held records never delete — guard message shown.
- **Scene (mid-chain abort):** closing mid-chain leaves the record fully intact (no partial delete).
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of 4-step buried delete in Watchlist · Remove flow; no schema change.
- **4.4 Dependents:** components cited by FCM: W12 Detail Header (chain start) · E10 Overflow menu ⋮ · KIT36 Guarded remove dialog · W4 Hold-2s Confirm.
- **4.5 Clients of contract:** the locked design file for Watchlist · Remove flow is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-034 row).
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
- WL-F1 → **TC-WL-F1** (LOCAL, planned): no on-card delete exists; the four-step chain is reachable

## 8. Test Cases
### TC-WL-F1 (AC-01)
**Given** any watch card.
**When** inspected.
**Then** no on-card delete exists; the four-step chain is reachable.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-034-4-step-buried-delete.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need 4-step buried delete so that remove flow behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · Remove flow — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-034 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-034-4-step-buried-delete.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH5-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
