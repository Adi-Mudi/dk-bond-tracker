---
id: FEAT-127
title: Holding card anatomy
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: bf70c3a6a36015ba2f56df60ab9a5ea752c807e78af6b715cd70b01a3a490e2f
---
# Feature: Holding card anatomy
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-127):** Deliver Holding card anatomy for Dashboard · Overview (01) exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Dashboard · Overview (01).
## 2. Acceptance Criteria
- **AC-01** (→ DB-O4): Given the Dashboard root; When the holding list renders; Then every card shows: company name, 4-tier status pill, INE… • instrument line, then Invested ₹ and either Recd ₹ (received), Maturity/Next date (active), or Settled date (matured) — identical anatomy for all cards
- **2.5 note (unhappy paths):** N/A — DB-O4 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (DB-O4):** Each holding card in the overview list SHALL show name, status pill, ISIN and instrument line, and one amounts row (Invested + Recd/date).
- **Scene (anatomy):** every card shows name, ISIN line, status pill, invested + amounts/date row.
- **Scene (long name):** long names truncate; layout never breaks.
- **Scene (mask):** card amounts honor hide-amounts toggle.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Holding card anatomy in Dashboard · Overview (01); no schema change.
- **4.4 Dependents:** components cited by FCM: D4 Holding Card (overview) · E13 Status Pill.
- **4.5 Clients of contract:** the locked design file for Dashboard · Overview (01) is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-127 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the dashboard root the user reads the KPI pair, scans filter chips and the On-going summary bar, and opens a holding card or filters the list.
**Starting state (5.2):** Dashboard root (default tab); holdings data loaded or empty.
**Finished (5.3):** KPI values, chip counts, summary bar, and cards all match the underlying data; mask honored.
**Alternates (5.4):** Filter chip narrows the list; card tap opens Holding Detail (FEAT-130/FEAT-131 area).
**Branch rule (5.5):** Chip selection filters cards; status tier determines order (FEAT-129).
**Error paths (5.7–5.10):** Zero holdings → empty state with CTA; load failure → retry; KPI shows defined zero format.
**Boundaries (5.8):** 0/1/many holdings; counts at 0; KPI at zero; long names truncate.
**States (5.11):** loading / empty / populated / filtered / error.
**End states (5.18):** view-scanned; or filtered; or detail-opened; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- DB-O4 → **TC-DB-O4** (LOCAL, planned): every card shows: company name, 4-tier status pill, INE… • instrument line, then Invested ₹ and either Recd ₹ (received), Maturity/Next date (active), or Settled date (matured) — identical anatomy for all cards

## 8. Test Cases
### TC-DB-O4 (AC-01)
**Given** the Dashboard root.
**When** the holding list renders.
**Then** every card shows: company name, 4-tier status pill, INE… • instrument line, then Invested ₹ and either Recd ₹ (received), Maturity/Next date (active), or Settled date (matured) — identical anatomy for all cards.
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-127-holding-card-anatomy.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need holding card anatomy so that overview (01) behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Dashboard · Overview (01) — locked design: `frontend/confirmed/dashboard/dashboard_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-127 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-127-holding-card-anatomy.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH11-R2 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
