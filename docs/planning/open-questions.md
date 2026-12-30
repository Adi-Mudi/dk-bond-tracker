# Open questions — DK Bond Tracker

| | |
|---|---|
| Version | 0.2.6 · 2026-12-20 |
| Owner | the Developer decides; Claude keeps this list current |
| Rule | an item open at the end of the requirements steps (step 4.3) has an owner and a date before the Design Gate; it is never extended without a recorded decision (`requirements-plan.md` §11) |

| ID | Question | Why it matters | Owner | Decide by | Details |
|---|---|---|---|---|---|
| OQ-01 | **Decided 2026-12-20:** version 1 is released on 1 February 2027 | the problem statement and the effort plan need a target date | Developer | Design Gate | engine working code is planned for 2027-01-31 (back-end inputs, milestones) |
| OQ-02 | **Decided 2026-12-20:** everything in version 1 stays Must | the checklist caps Must at about 60 % of the effort; today 291 of 308 are Must | Developer | requirements baseline (4.3) | `requirements-plan.md` §7 |
| OQ-03 | **Answered 2026-12-20:** the front-end points | they change requirements and tests, for example FE-S-18 (link to goal), FE-S-15 (correcting a payment), FE-S-13 (untrue texts), FE-S-23 (screenshots) | Developer | before the front-end lock (step 3.1, batch 13) | `docs/planning/front-end-gaps-report.html`; `docs/reviews/fe-design/developer-list.json` |
| OQ-04 | **Decided 2026-12-20:** app name "DK Bond Alert" and the app icon | was a blocker before implementation (FE-D-08) | Developer | after all checks, before the Design Gate | icon in `design/frontend/stitch/confirmed/app-icon/`; FE-D-08 in `docs/planning/front-end-gaps-report.html` |
| OQ-05 | **Decided 2026-12-20:** the official Android emulator (Android 9 and the newest version); the last check on the Developer's own phone (Android 10, read from the phone 2026-12-20) | speed and device tests need it | Developer | before the first test on a phone | HO-NFR-04, Test Plan TP-02 |
| OQ-06 | **Default taken 2026-12-20 (PROVISIONAL):** an internal test build with the release settings and readable logs is measured | only a debuggable build's log can be read | Developer | final signature (6.2) | OD-OBS-1 |
| OQ-07 | **Decided 2026-12-20:** the backup is always encrypted on the phone; the same Google account opens it; a password is an optional extra lock | Google Drive backup is in version 1 | Developer | done; the design is audited before 6.2 | `design/security/backup-encryption.json`; SEC-P7, ARCH-R-01 |
| OQ-08 | **Decided 2026-12-20:** Android 9 (API 28) is the lowest version | compatibility tests and the build | Developer | first build | HO-NFR-01 |
| OQ-09 | **Default taken 2026-12-20 (PROVISIONAL):** Prism, free and open source, run on the contract file | the separate mock server | Developer | first app code | HO-CT-16 |
| OQ-10 | **Decided 2026-12-20:** no paid outside check; the project is open source, own free checks and the two auditors, anyone can contribute | the budget is zero | Developer | before 1.0.0 | R-05, SEC-P4 |
| OQ-11 | **Decided 2026-12-20:** A4 follows the approved rule DBC-33 (whole units); A3 and A5 are technical defaults of the design (PROVISIONAL) | they shape the data rules | Developer | Design Gate | `assumptions.md` |
| OQ-12 | **Default taken 2026-12-20 (PROVISIONAL):** working days, estimated by Claude, approved by the Developer | a feature enters a release slice only with a size; a slice is at most 5 working days per feature | Developer | before the first release slice is planned | `feature-inventory.csv` column Size; `handoff-record.md` §8 |
| OQ-13 | **Default taken 2026-12-20 (PROVISIONAL):** a feature works when the Developer has checked and accepted it; the feedback of users on GitHub comes after that | the checklist asks a goal and a measure for every Must feature | Developer | with OQ-02 (MoSCoW), before the requirements baseline (4.3) | `feature-inventory.csv` column Success measure; `problem.md` |
