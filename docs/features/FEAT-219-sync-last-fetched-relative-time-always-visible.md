---
id: FEAT-219
title: Sync last-fetched relative time (always visible)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 28f105f52d2c77a9e694206bfdbd5818873b23d86f96cd6094718a27e6c6847e
---
# Feature: Sync last-fetched relative time (always visible)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-219):** Deliver Sync last-fetched relative time (always visible) for App frame · Contract exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for App frame · Contract.
## 2. Acceptance Criteria
- **AC-01** (→ AF-A3): Given any screen; When top bar renders; Then sync control shows its last-fetched age in slate 11px beside or under the icon; label updates to just now after each successful fetch
- **2.5 note (unhappy paths):** N/A — AF-A3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AF-A3):** Sync SHALL be a web-fetch control with an always-visible relative last-fetched time label (day words: just now / 2h ago / yesterday / 24h ago — never bare 'today').
- **Scene (never fetched):** before any fetch the label shows a defined initial value (e.g. "never synced"), not blank.
- **Scene (label ladder):** after fetch label = just now; at 2h = 2h ago; crossing midnight = yesterday; at 24h = 24h ago; the word "today" alone never renders.
- **Scene (post-fetch update):** successful fetch resets the label to just now in the same render.
- **Scene (label overflow):** long labels never push Bell/Avatar out of the 56px bar (truncation rule: label ellipsizes, icons keep order).
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Sync last-fetched relative time (always visible) in App frame · Contract; no schema change.
- **4.4 Dependents:** components cited by FCM: FA1 Sync Status Control (time label slot).
- **4.5 Clients of contract:** the locked design file for App frame · Contract is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-219 row).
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
**5.7 N/A note:** no failure-mode AC in AF-A3 — see 2.5 note.
**Boundaries (5.8):** Cluster icons at badge 0 / 2 / 99+; FAB present/hidden states.
**States (5.11):** bar states: synced / syncing / failure-red; content states independent of chrome.
**End states (5.18):** destination reached; or back to parent; or content-error with shell intact.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AF-A3 → **TC-AF-A3** (LOCAL, planned): sync control shows its last-fetched age in slate 11px beside or under the icon; label updates to just now after each successful fetch

## 8. Test Cases
### TC-AF-A3 (AC-01)
**Given** any screen.
**When** top bar renders.
**Then** sync control shows its last-fetched age in slate 11px beside or under the icon; label updates to just now after each successful fetch.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-219-sync-last-fetched-relative-time-always-visible.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need sync last-fetched relative time (always visible) so that contract behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** App frame · Contract — locked design: `frontend/confirmed/app_frame/static_layout.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-219 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-219-sync-last-fetched-relative-time-always-visible.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-11-30 (AGY FINAL AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
