---
id: FEAT-006
title: Rating Watch alert card
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 5bc8694553225dfd7c5c28dc03224587fb9b9064a6625f37ccbcfbacf9766089
---
# Feature: Rating Watch alert card
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-006):** Deliver Rating Watch alert card for Watchlist · alerts exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · alerts.
## 2. Acceptance Criteria
- **AC-01** (→ WL-B1): Given a critical rating-watch alert exists; When watchlist opens; Then the card shows severity Critical and the advisory body
- **2.5 note (unhappy paths):** N/A — WL-B1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-B1):** The app SHALL surface critical rating-watch alerts as an alert card with severity and advisory text.
- **Scene (severity chip):** alert card shows the severity chip paired with text (never color-only).
- **Scene (advisory body wrap):** long advisory body wraps without clipping; action row stays reachable.
- **Scene (zero alerts):** with zero alerts the card is hidden entirely (not an empty box).
- **Scene (count sync):** card visibility matches the ALERTS count in the stat strip.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Rating Watch alert card in Watchlist · alerts; no schema change.
- **4.4 Dependents:** components cited by FCM: KIT27 Rating Watch alert card · KIT19 Severity chip · E11 Banner · E8 Buttons.
- **4.5 Clients of contract:** the locked design file for Watchlist · alerts is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-006 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the watchlist the user sees an alert card, taps Read Advisory to open the detail, and returns with the card updated.
**Starting state (5.2):** Alert exists for a watched/held bond; ALERTS count > 0.
**Finished (5.3):** Advisory read or dismissed; ALERTS count updated exactly once.
**Alternates (5.4):** Dismiss removes the card without opening detail.
**Branch rule (5.5):** Read Advisory → detail view; Dismiss → immediate removal.
**Error paths (5.7–5.10):** Detail load failure shows retry on the card; dismiss failure restores the card with a message.
**Boundaries (5.8):** Zero alerts hides the card; one alert renders; many stack newest-first per area order.
**States (5.11):** unread / read / dismissed / detail-open / error.
**End states (5.18):** read-returned; or dismissed-removed; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-B1 → **TC-WL-B1** (LOCAL, planned): the card shows severity Critical and the advisory body

## 8. Test Cases
### TC-WL-B1 (AC-01)
**Given** a critical rating-watch alert exists.
**When** watchlist opens.
**Then** the card shows severity Critical and the advisory body.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-006-rating-watch-alert-card.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need rating watch alert card so that alerts behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · alerts — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-006 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-006-rating-watch-alert-card.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH3-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
