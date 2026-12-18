# Problem — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.0 · 2026-12-18 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer (sponsor and product owner) |
| Sources | `design/architecture/architecture-design.json` (problem_value, inputs.team, inputs.budget); `design/backend/inputs/inputs.json` (scope, milestones) |

## The problem

Bond investors in India track their holdings and monthly payouts in spreadsheets and on broker pages. These do not combine issuer facts, ratings and payouts in one place, and they do not work offline.

- **Who has it:** one private investor, the owner. The owner is also the only user of the app.
- **What it costs today:** each payout and rating is checked by hand in a spreadsheet and on several websites. A missed payout or a lower rating can go unnoticed (TR-08).
- **The outcome wanted:** one private, offline view of holdings, upcoming payouts, goals and rating changes, with facts gathered from public sources, without handing personal finance data to a service.

## Numbers

| | Value | Source |
|---|---|---|
| Sponsor and product owner | the Developer, one person | architecture design, inputs.team |
| Team | 1 person, plus 2 AI auditors (AGY, OpenCode) as reviewers | same |
| Budget | 0 per month: no servers, no paid services; the reference phone if a new one is needed | inputs.budget; Test Plan §15.3 |
| Target date | engine working code 2027-01-31; the version 1 release date is **open** (open-questions OQ-01) | back-end inputs, milestones |

## Platform

Android only. The minimum Android version is set in the non-functional design (NFR-CMP-001: API 24; the final floor is decided in HO-NFR-01). The checklist expects web as well; the web app was dropped by the Developer's platform decision, so there is no browser set (deployment design: "a web front end — dropped by platform scope").

## Regulations

| Regulation | Applies? | Reason | Source |
|---|---|---|---|
| GDPR | no, applied as good practice | the user and the phone are in India; its principles (minimisation, storage limit, privacy by design) are followed | `design/db/inputs/inputs_baseline.md` §9 |
| India DPDP Act 2023 | no | personal or domestic use is exempt (Sec. 3(c)(i)) | security design, regulation_check |
| European Accessibility Act | no | not placed on the EU market; WCAG 2.2 AA is adopted voluntarily | nfr design, legal |
| EU Cyber Resilience Act | no | not a commercial product on the EU market; re-check if the APK is ever distributed commercially | security design |
| India RPwD Act 2016 | no | binds government services | nfr design, legal |
| Sector rules (SEBI, RBI) | no | the app gives no advice and executes no trades; it reads public facts only | security design, regulation_check |
