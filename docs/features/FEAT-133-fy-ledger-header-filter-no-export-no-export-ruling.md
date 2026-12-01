---
id: FEAT-133
title: FY ledger header + Filter (no export — NO-EXPORT ruling)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: e18a3aaf897a2098dca4310def1a2830e2c6dc570f75e9ce4afe2802a0345ec8
---
# Feature: FY ledger header + Filter (no export — NO-EXPORT ruling)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-133):** Deliver FY ledger header + Filter (no export — NO-EXPORT ruling) for Dashboard · Returns History (02) exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Dashboard · Returns History (02).
## 2. Acceptance Criteria
- **AC-01** (→ DB-R3): Given the Ledger view; When it is rendered; Then header row shows FY 2026–27 Ledger on the left and a Filter button on the right; NO CSV or export button exists in the header or anywhere on the board
- **2.5 note (unhappy paths):** N/A — DB-R3 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (DB-R3):** The Ledger view SHALL show the FY ledger header with a Filter action only — NO CSV/export button (no-export ruling 2026-11-30: export forbidden app-wide; backup = Google Drive via Google auth only).
- **Scene (FY header):** header shows FY 2026–27 Ledger with Filter action.
- **Scene (no CSV):** NO CSV/export button exists anywhere (no-export ruling) — presence is a defect.
- **Scene (filter):** Filter narrows the month set per its options; clear restores.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of FY ledger header + Filter (no export — NO-EXPORT ruling) in Dashboard · Returns History (02); no schema change.
- **4.4 Dependents:** components cited by FCM: D5 Section Header + actions · E8 Buttons.
- **4.5 Clients of contract:** the locked design file for Dashboard · Returns History (02) is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-133 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From Returns History (Ledger sub-view) the user reads the KPI pair, uses Filter, and scans monthly consolidated rows (month / interest / TDS / Due|Paid) newest-first — no company names.
**Starting state (5.2):** Ledger sub-view active (default under Returns History).
**Finished (5.3):** KPI totals match the visible rows; every row is month-consolidated without company text; newest month first.
**Alternates (5.4):** Filter applies to the month set; CSV is NOT present (no-export ruling).
**Branch rule (5.5):** Chip/tab chrome unchanged; Filter narrows rows per its defined options.
**Error paths (5.7–5.10):** Zero months → empty ledger state; load failure → retry; KPI zero-format defined.
**Boundaries (5.8):** 0/1/many months; Due vs Paid at boundary months; amounts at 0.
**States (5.11):** loading / empty / populated / filtered / error.
**End states (5.18):** rows-scanned; or filtered; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- DB-R3 → **TC-DB-R3** (LOCAL, planned): header row shows FY 2026–27 Ledger on the left and a Filter button on the right; NO CSV or export button exists in the header or anywhere on the board

## 8. Test Cases
### TC-DB-R3 (AC-01)
**Given** the Ledger view.
**When** it is rendered.
**Then** header row shows FY 2026–27 Ledger on the left and a Filter button on the right; NO CSV or export button exists in the header or anywhere on the board.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-133-fy-ledger-header-filter-no-export-no-export-ruling.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need fy ledger header + filter (no export — no-export ruling) so that returns history (02) behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Dashboard · Returns History (02) — locked design: `frontend/confirmed/dashboard/dashboard_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-133 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-133-fy-ledger-header-filter-no-export-no-export-ruling.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH12-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
