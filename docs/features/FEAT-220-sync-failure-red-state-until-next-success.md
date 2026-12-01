---
id: FEAT-220
title: Sync failure red state (until next success)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: a813cc3d2a419079cb63557c57f57d351402602c556cd9cd2f3dbda394355a58
---
# Feature: Sync failure red state (until next success)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-220):** Deliver Sync failure red state (until next success) for App frame · Contract exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for App frame · Contract.
## 2. Acceptance Criteria
- **AC-01** (→ AF-A5): Given a fetch fails or crashes; When state evaluates; Then sync icon and time label render #9C3B44 with a warning dot, showing last successful age (e.g. 24h ago) or Failed; remains red until a successful fetch resets it to accent

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AF-A5):** Sync SHALL turn RED (#9C3B44) on failure/stale — icon AND label with warning dot — and stay red until the next successful fetch (developer: if it crashed, red until user fetch succeeds).
- **Scene (persistence):** red failure state survives app restart and stays #9C3B44 until a successful fetch.
- **Scene (network loss mid-fetch):** fetch in flight when network drops → state = failure (red + age), no partial accent flash.
- **Scene (recovery):** next successful fetch returns icon+label to accent #28595B and label to just now — exactly once, no stuck red.
- **Scene (must-not):** must not auto-clear red without a successful fetch; must not show red on a healthy synced state.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Sync failure red state (until next success) in App frame · Contract; no schema change.
- **4.4 Dependents:** components cited by FCM: FA1 Sync Status Control (failure variant #9C3B44).
- **4.5 Clients of contract:** the locked design file for App frame · Contract is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-220 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From any screen with the app shell mounted, the bar/nav/FAB render per contract and the user reaches their destination.
**Starting state (5.2):** Flutter shell built from static_layout.html; any of the 5 destinations active.
**Finished (5.3):** Cluster/nav/FAB match contract (sync-first, 5-dest, teal FAB) with zero deviations.
**Alternates (5.4):** Back from an inner screen returns to the parent destination with state preserved (content-zone navigation).
**Branch rule (5.5):** Bottom-nav selection switches destination; More opens the secondary sheet.
**Error paths (5.7–5.10):** Shell chrome renders even when content errors — content error states never alter bar/nav order.
**Boundaries (5.8):** Cluster icons at badge 0 / 2 / 99+; FAB present/hidden states.
**States (5.11):** bar states: synced / syncing / failure-red; content states independent of chrome.
**End states (5.18):** destination reached; or back to parent; or content-error with shell intact.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AF-A5 → **TC-AF-A5** (LOCAL, planned): sync icon and time label render #9C3B44 with a warning dot, showing last successful age (e.g. 24h ago) or Failed; remains red until a successful fetch resets it to accent

## 8. Test Cases
### TC-AF-A5 (AC-01)
**Given** a fetch fails or crashes.
**When** state evaluates.
**Then** sync icon and time label render #9C3B44 with a warning dot, showing last successful age (e.g. 24h ago) or Failed; remains red until a successful fetch resets it to accent.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-220-sync-failure-red-state-until-next-success.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need sync failure red state (until next success) so that contract behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** App frame · Contract — locked design: `frontend/confirmed/app_frame/static_layout.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-220 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-220-sync-failure-red-state-until-next-success.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-11-30 (AGY FINAL AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
