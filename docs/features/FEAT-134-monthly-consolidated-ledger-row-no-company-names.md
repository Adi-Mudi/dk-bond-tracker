---
id: FEAT-134
title: Monthly consolidated ledger row (no company names)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 60bd361822d098e449f46e94af4bbc328d7d533ef15b73ae369abf1654e38db9
---
# Feature: Monthly consolidated ledger row (no company names)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-134):** Deliver Monthly consolidated ledger row (no company names) for Dashboard · Returns History (02) exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Dashboard · Returns History (02).
## 2. Acceptance Criteria
- **AC-01** (→ DB-R4): Given the Ledger view; When the month list renders; Then each row shows only: month (e.g. Dec 2026), Interest received ₹ 32,800, TDS -₹ 3,280 — zero company/issuer text anywhere in the ledger list
- **AC-02** (→ DB-R4): Given the source design is scanned; When company-name tokens are searched in the ledger section; Then no HDFC/Tata/Muthoot/Piramal/L&T occurrences exist in ledger rows; companies appear only in Cashflow month detail (DB-C4) and Holding Detail (DB-D2)
- **2.5 note (unhappy paths):** N/A — DB-R4 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (DB-R4):** Ledger rows SHALL be monthly consolidated entries WITHOUT any company names — month, interest received, TDS, status only (Q6/Q9 ruling).
- **Scene (no companies):** each row shows month + interest + TDS only — zero company/issuer text.
- **Scene (amounts):** Interest received and TDS per month render with ₹ formatting.
- **Scene (scan):** a full scan of the ledger finds no issuer names (must-not).
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Monthly consolidated ledger row (no company names) in Dashboard · Returns History (02); no schema change.
- **4.4 Dependents:** components cited by FCM: D6 Ledger Month Row.
- **4.5 Clients of contract:** the locked design file for Dashboard · Returns History (02) is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-134 row).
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
- AC-02: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- DB-R4 → **TC-DB-R4** (LOCAL, planned): each row shows only: month (e.g. Dec 2026), Interest received ₹ 32,800, TDS -₹ 3,280 — zero company/issuer text anywhere in the ledger list

## 8. Test Cases
### TC-DB-R4 (AC-01)
**Given** the Ledger view.
**When** the month list renders.
**Then** each row shows only: month (e.g. Dec 2026), Interest received ₹ 32,800, TDS -₹ 3,280 — zero company/issuer text anywhere in the ledger list.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.
### TC-DB-R4 (AC-02)
**Given** the source design is scanned.
**When** company-name tokens are searched in the ledger section.
**Then** no HDFC/Tata/Muthoot/Piramal/L&T occurrences exist in ledger rows; companies appear only in Cashflow month detail (DB-C4) and Holding Detail (DB-D2).
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-134-monthly-consolidated-ledger-row-no-company-names.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need monthly consolidated ledger row (no company names) so that returns history (02) behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Dashboard · Returns History (02) — locked design: `frontend/confirmed/dashboard/dashboard_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-134 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-134-monthly-consolidated-ledger-row-no-company-names.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH12-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
