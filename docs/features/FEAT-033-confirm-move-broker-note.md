---
id: FEAT-033
title: Confirm Move + broker note
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: bbc112a08bf10ae8857698eba69056f87ba86be675ffd6abcc66f3fc2a928f66
---
# Feature: Confirm Move + broker note
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-033):** Deliver Confirm Move + broker note for Watchlist · Move to Portfolio exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Watchlist · Move to Portfolio.
## 2. Acceptance Criteria
- **AC-01** (→ WL-E4): Given a valid move form; When Confirm is tapped; Then the row becomes HELD/On-going and carries the broker note
- **2.5 note (unhappy paths):** N/A — WL-E4 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (WL-E4):** Confirm Move SHALL create a held position with a broker record note.
- **Scene (confirm):** confirm modal restates the move outcome before commit.
- **Scene (broker note):** broker note persists on the converted record.
- **Scene (abort):** backing out of confirm performs no move.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Confirm Move + broker note in Watchlist · Move to Portfolio; no schema change.
- **4.4 Dependents:** components cited by FCM: E8 Buttons · KIT31 Callout note (broker record note).
- **4.5 Clients of contract:** the locked design file for Watchlist · Move to Portfolio is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-033 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the page entry state the user opens the Add Bond/Move form, fills valid values, saves, and returns with the record visible.
**Starting state (5.2):** Form hidden until FAB or ADD FORM tab; prior list state intact.
**Finished (5.3):** Saved record appears in the list; counts update; form resets.
**Alternates (5.4):** Cancel/Back collapses the form with entered values preserved per area rule.
**Branch rule (5.5):** FAB + opens Add Bond; ADD FORM tab reveals the same form; Move form opens from row actions.
**Error paths (5.7–5.10):** Validation failure shows inline error under the field; ISIN duplicate shows the duplicate banner; network/save failure shows retry message — form values kept.
**Boundaries (5.8):** Empty required fields block save; ISIN 12 chars; numeric fields reject non-numeric input where readonly.
**States (5.11):** hidden / open / partially filled / validation-error / saving / saved / collapsed.
**End states (5.18):** saved-and-listed; or collapsed-with-draft; or error-with-values-kept.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- WL-E4 → **TC-WL-E4** (LOCAL, planned): the row becomes HELD/On-going and carries the broker note

## 8. Test Cases
### TC-WL-E4 (AC-01)
**Given** a valid move form.
**When** Confirm is tapped.
**Then** the row becomes HELD/On-going and carries the broker note.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-033-confirm-move-broker-note.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need confirm move + broker note so that move to portfolio behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Watchlist · Move to Portfolio — locked design: `frontend/confirmed/watchlist/watchlist_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-033 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-033-confirm-move-broker-note.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH5-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
