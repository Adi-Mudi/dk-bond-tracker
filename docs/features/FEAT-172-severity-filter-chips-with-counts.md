---
id: FEAT-172
title: Severity filter chips with counts
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 3fdaa74cd3be45ca0e87084f350db02378695a8a6f1239a44d626e815acf80b5
---
# Feature: Severity filter chips with counts
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-172):** Deliver Severity filter chips with counts for Alerts · Filter exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Alerts · Filter.
## 2. Acceptance Criteria
- **AC-01** (→ AL-F1): Given empty state; When it renders; Then chips show ALL (0) DANGER (0) MISMATCH (0) PAYOUTS (0), ALL active
- **AC-02** (→ AL-F1): Given active list; When it renders; Then chips show ALL (8) DANGER (1) MISMATCH (3) PAYOUTS (4); tapping a chip filters the feed to that severity
- **2.5 note (unhappy paths):** N/A — AL-F1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AL-F1):** The alerts list and empty states SHALL show severity filter chips with live counts: ALL, DANGER, MISMATCH, PAYOUTS — ALL active by default.
- **Scene (counts):** chip counts All/Danger/Mismatch/Payouts match the feed exactly.
- **Scene (filter):** tapping a chip filters the feed; ALL restores.
- **Scene (empty filter):** zero matches shows empty-filter recovery (ALL chip).
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Severity filter chips with counts in Alerts · Filter; no schema change.
- **4.4 Dependents:** components cited by FCM: A1 Severity Filter Chip (count).
- **4.5 Clients of contract:** the locked design file for Alerts · Filter is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-172 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the alerts page the user reads filter chips (ALL/DANGER/MISMATCH/PAYOUTS with counts), scans one-line severity cards ordered Danger > Mismatch > reminders with danger-level red outlines, and taps Dismiss or Open per card.
**Starting state (5.2):** Alerts page; feed loaded or empty; one-line cards only — NO stats strip (AL-L1).
**Finished (5.3):** Filtered feed matches the active chip; dismiss removes a card (count updates) or open leads onward; empty feed shows the quiet No alerts zero state with helper and chips at (0).
**Alternates (5.4):** Chip filters the feed; Open on a reviewable card enters the advisory detail (ADVISORY path).
**Branch rule (5.5):** Chip selection filters; card action by severity — Dismiss on danger, Open on reviewable.
**Error paths (5.7–5.10):** Load failure → retry; dismiss failure → card restored with the defined message.
**Boundaries (5.8):** 0 alerts → quiet zero (No alerts + helper, chips (0)); 1 → single line; many → stacked with severity order preserved.
**States (5.11):** loading / empty-quiet / populated / filtered / error.
**End states (5.18):** dismissed; or opened; or filtered-view; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AL-F1 → **TC-AL-F1** (LOCAL, planned): chips show ALL (0) DANGER (0) MISMATCH (0) PAYOUTS (0), ALL active | THEN: chips show ALL (8) DANGER (1) MISMATCH (3) PAYOUTS (4); tapping a chip filters the feed to that severity

## 8. Test Cases
### TC-AL-F1 (AC-01)
**Given** empty state.
**When** it renders.
**Then** chips show ALL (0) DANGER (0) MISMATCH (0) PAYOUTS (0), ALL active.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-AL-F1 (AC-02)
**Given** active list.
**When** it renders.
**Then** chips show ALL (8) DANGER (1) MISMATCH (3) PAYOUTS (4); tapping a chip filters the feed to that severity.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-172-severity-filter-chips-with-counts.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need severity filter chips with counts so that filter behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Alerts · Filter — locked design: `frontend/confirmed/alerts/alerts_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-172 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-172-severity-filter-chips-with-counts.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH16-R3 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
