---
id: FEAT-181
title: Advisory card (red outline + pill + body)
version: 1.0.0
status: approved
author: PM (generated from global PRD/FI/FCM/locked designs)
reviewer: AGY CLI (primary), opencode CLI (secondary)
date: 2026-11-30
content-hash: 1a15b572cb3d77ba330c27598f5f6fa3c75c9820f25c938824d1194231597475
---
# Feature: Advisory card (red outline + pill + body)
## 1. Goal & Non-Goals
**Goal (FEAT code FEAT-181):** Deliver Advisory card (red outline + pill + body) for Alerts · Detail exactly as locked in the confirmed design, so a stranger can tell when it is done.
**Non-goals:**
- No backend/schema change (design-contract feature; backend preserved per migration plan).
- No theme variants (Nordic Mist Light only, Q12).
- No export/share surfaces (no-export ruling).
- No functionality beyond the locked design and mapped requirements.
**Stranger test:** Done = every AC below passes against the locked design file for Alerts · Detail.
## 2. Acceptance Criteria
- **AC-01** (→ AL-D2): Given a Rating Mismatch advisory opens; When it renders; Then card has 2px #9C3B44 outline; pill Rating Mismatch on #FCE8E6/#9C3B44; timestamp Mon 24 Oct; title Piramal Capital 10.25% NCD; body CRISIL placed instrument on rating mismatch watch…
- **2.5 note (unhappy paths):** N/A — AL-D2 is ui_review with no failure mode in PRD AC; failure handling lives in mapped failure requirements elsewhere.

## 3. Edge Cases
Testable scenes for THIS feature (from mapped requirements + locked contract):
- **Scene (AL-D2):** The advisory detail SHALL show a single-card review: red outline, severity pill (danger red pair), day-word timestamp, title, body.
- **Scene (red card):** advisory card has 2px #9C3B44 outline.
- **Scene (pill):** severity pill uses danger red pair (#FCE8E6/#9C3B44).
- **Scene (timestamp+body):** day-word timestamp + body text render; body wraps without clipping.
- **Must-not:** must not introduce export surfaces, theme switchers, or factory-reset controls.
- **Blockers:** any deviation from locked design = blocker. Accepted risks: none recorded.

## 4. Impact Notes
- **4.1 Operation → tables:** none — UI/contract feature; no table writes.
- **4.2 Table → operations:** none.
- **4.3 Name exactly what changes:** visual/behavioural conformance of Advisory card (red outline + pill + body) in Alerts · Detail; no schema change.
- **4.4 Dependents:** components cited by FCM: A3 Advisory Detail Card · E13 Status Pill (danger red pair).
- **4.5 Clients of contract:** the locked design file for Alerts · Detail is the contract client (Flutter implementation reads it).
- **4.7 Dependency grid:** see global feature-component map (feature FEAT-181 row).
- **4.9 Breaking-change test:** not breaking — additive UI conformance; no field/endpoint/param removed (confirm: no existing API touched).
- **4.18 Data migration:** not applicable — no schema change.
- **4.34 Decision:** accept as design-contract work; recorded 2026-11-30.

## 5. Full Path Coverage
**Happy path (5.1):** From the alerts list the user opens an advisory detail (back sub-bar below the standard bar), reads the red-outline card (pill + timestamp + title + body), and taps Open bond or Dismiss, returning to the list.
**Starting state (5.2):** Advisory exists; entered via Open from the one-line list.
**Finished (5.3):** Detail rendered; action completes (bond opened or alert dismissed); list state preserved on return.
**Alternates (5.4):** Back sub-bar returns to the list without acting.
**Branch rule (5.5):** Open bond → bond detail; Dismiss → remove + return.
**Error paths (5.7–5.10):** Load failure → retry; action failure → defined error with retry.
**Boundaries (5.8):** Zero advisories → list empty state; long body wraps without clipping.
**States (5.11):** loading / populated / error.
**End states (5.18):** bond-opened; or dismissed-and-returned; or back-returned; or error-with-retry.

## 6. Binary Pass or Fail
- AC-01: PASS iff the observable Then-clause is true against the locked design; else FAIL.

## 7. Criterion Maps to Test
- AL-D2 → **TC-AL-D2** (LOCAL, planned): card has 2px #9C3B44 outline; pill Rating Mismatch on #FCE8E6/#9C3B44; timestamp Mon 24 Oct; title Piramal Capital 10.25% NCD; body CRISIL placed instrument on rating mismatch watch…

## 8. Test Cases
### TC-AL-D2 (AC-01)
**Given** a Rating Mismatch advisory opens.
**When** it renders.
**Then** card has 2px #9C3B44 outline; pill Rating Mismatch on #FCE8E6/#9C3B44; timestamp Mon 24 Oct; title Piramal Capital 10.25% NCD; body CRISIL placed instrument on rating mismatch watch….
**Steps:** 1. Arrange the Given state. 2. Perform the When action once. 3. Assert the Then outcome. 4. Reset state.

## 9. Blocking Review
- Reviewer: AGY CLI (primary) + opencode CLI (secondary, model MiMo-V2.6-Flash).
- Status: **approved** → see `FEAT-181-advisory-card-red-outline-pill-body.checklist.md`.
- No build starts until checklist = all pass.

## 10. No Unknowns Before Code
- Open questions: none — requirements sourced from locked design + global PRD (no NEEDS CLARIFICATION markers).
- Assumptions: none; content is verbatim-derived. Decision log: spec generated from global PRD/FI/FCM/locked designs 2026-11-30.

## 11. Problem & Four-Layer Outline
**Problem (11.1):** Users of DK Bond Tracker need advisory card (red outline + pill + body) so that detail behaves exactly as locked in the confirmed design, without asking clarifying questions at build time.
**Front end (11.2):** Alerts · Detail — locked design: `frontend/confirmed/alerts/alerts_all_sections.html`.
**Contract (11.3):** none — no new endpoint; Flutter reads existing backend JSON API unchanged.
**Database (11.4):** none — no table read/write added by this UI contract feature.
**Back end (11.5):** none — implementation is presentation-layer only against existing routes.

## 12. Launch Notes
- Analytics: none (design-contract feature; no new telemetry).
- Success metric: checklist pass rate 100% for FEAT-181 before Flutter build of this feature (checked at approval — pass).
- Rollout: implemented inside Flutter shell build; kill-switch = revert commit; owner: PM.
- Post-launch review: at Flutter MVP release (owner: PM; date set at release planning).

## 13. Approval Checklist
- HC.1–HC.13: see `FEAT-181-advisory-card-red-outline-pill-body.checklist.md` (filled by AGY + opencode review).
- Reviewer: AGY (primary) / opencode MiMo (secondary). Approval date: **2026-12-01 (AGY BATCH16-R3 AGREE, zero findings)**.
- Version: 1.0.0. Status: approved. Content-hash: **authoritative value in the metadata header above** (sha256 of this body).
- **Version history:**
  - v1.0.0 | 2026-11-30 | PM (generated) | initial spec authored from global PRD/FI/FCM/locked designs
  - v1.0.0 | 2026-12-01 | AGY (reviewer) | 13-point checklist validation — approved, zero open findings
