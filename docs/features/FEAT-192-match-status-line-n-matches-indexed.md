---
id: FEAT-192
title: Match status line (N matches + INDEXED)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 29883150d717e6e61c0e9cd09a5f2982e581bfee84649cb0abcf6575a61d9420
---
# Feature: Match status line (N matches + INDEXED)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-192):** Deliver Match status line (N matches + INDEXED) for Search · Results exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Search · Results.
## 2. Acceptance Criteria
- **AC-01** (→ SE-R1): Given a query matches items; When results render; Then status line reads N matches found across active ledger & watch with INDEXED chip
- **2.5 note (unhappy paths):** N/A — SE-R1 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (SE-R1):** Results SHALL show a match status line with total count and INDEXED chip.
- **Scene (status line):** status line reads N matches found across active ledger & watch with INDEXED chip.
- **Scene (live count):** N updates when the query or scope changes.
- **Scene (zero matches):** zero-match query shows the defined empty result state, not a stale N.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Match status line (N matches + INDEXED) in Search · Results; no schema change.
- **4.4 Dependents:** components cited by FCM: E20 Badge (INDEXED chip).
- **4.5 Clients of contract:** the locked design file for Search · Results is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-192 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** The user runs a query and reads the match status line with total count and INDEXED chip above the results.
**Starting state (5.2):** Query submitted with at least one match across active ledger and watch.
**Finished (5.3):** Status line reads N matches found across active ledger & watch with INDEXED chip; N equals the rendered result count.
**Alternates (5.4):** Scope change recomputes N for the active entity.
**Branch rule (5.5):** Matches > 0 → status line + results; matches = 0 → defined empty-result state (no stale N).
**Error paths (5.7–5.10):** Index unavailable → defined error state with retry; never a silent zero.
**Boundaries (5.8):** N = 1 reads singular match phrasing per design; large N renders fully (no truncation without ellipsis rule).
**States (5.11):** counted / zero-result / error.
**End states (5.18):** status-shown-with-results; or empty-result; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- SE-R1 → **TC-SE-R1** (LOCAL, planned): status line reads N matches found across active ledger & watch with INDEXED chip

## 8. Test Cases
### TC-SE-R1 (AC-01)
**Given** a query matches items.
**When** results render.
**Then** status line reads N matches found across active ledger & watch with INDEXED chip.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-192-match-status-line-n-matches-indexed.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need match status line (n matches + indexed) so that results behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Search · Results — locked design: `frontend/confirmed/search/search_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-192 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-192-match-status-line-n-matches-indexed.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH17-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
