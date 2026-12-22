# Developer decisions on the front-end gaps report (2026-12-17)

| Point | Decision |
|---|---|
| FE-S-02 | The number beside the dots is only an illustration. When hidden, amounts are fully hidden (SE-R6) |
| FE-S-03 | The global top bar (DK Bond Tracker, sync, eye, bell, avatar) is final for every page, Goals included (AF-A2, DB-A1, GL-04, ST-A1) |
| FE-D-02 | No export of anything; verify again in all documents |
| FE-D-03 | One theme now; more themes coming soon (ST-X8) |
| FE-D-04 | Cleared: the layout page is the global standard, page content differs. Developer asked for an explanation of the point |
| FE-D-05 | Navigation diagram: one YAML file as the source, shown in HTML (Developer asked if this is good) |
| FE-D-06 | Finish the checkpoints first; the Developer seals after that |
| FE-D-08 | BLOCKER: app icon and app name must be discussed and locked before implementation, after all checkpoints |
| FE-D-09 | Proceed: 12 characters, not digits, in every document except the locked front-end design |
| FE-B-01 | On hold |
| FE-B-02 | Proceed: spoken names (AF-A12), phone font size up to 200 % (AF-A13), in-app text size option coming soon (ST-X7) |

## Applied
- Requirements: PRD 1.2.0 (260 requirements), RTM 1.3.0, README, glossary; AF-A2, DB-A1, GL-04, ST-A1, ST-A2, AB-A2, SE-R6 reworded; AF-A12, AF-A13, ST-X7, ST-X8 new.
- No export: IR-01…04 and AND-04 superseded, DOC-01 and UI-07 amended.
- Contract CR-API-06 and integration catalog: wording only. Database CR-012: coverage only (docs/reviews/db-changes/). Back end CR-BE-L-04: plans and coverage regenerated, BE-GO-12.
- Navigation: docs/planning/app-navigation.yaml is the source, app-navigation.html is made from it by make_navigation.py.
- All lock records renewed, PROVISIONAL; no file in apps/frontend/ or design/frontend/ changed.

## Still open for the Developer
FE-S-01 (after part 8), FE-S-05 (menu behind More), FE-S-06 (Share prospectus), FE-S-08 (app start and locked app), FE-S-09 (complete payout schedule), FE-S-10 (Browse NSDL button), FE-S-11 (very small texts), FE-S-12 (edge of input fields), FE-S-13 (texts that are not true), FE-S-14 (technical words), FE-S-15 (a saved payment cannot be corrected), FE-S-17 (later parts on Watchlist), FE-S-18 (Goals without linked bonds), FE-S-19 (small pages), FE-S-20 (two names for a state), FE-S-21 (source and date of facts), FE-S-22 (one line hard to read), FE-S-23 (screenshots), FE-D-11 (one list of shared parts), FE-D-12 (older text with an internet server), FE-D-13 (old links in helper files), FE-D-10 (links from outside), FE-S-07 (View history and Edit target lead nowhere), FE-D-01 (token file), FE-D-07 (label on the Goals board), FE-D-08 (blocker: app icon and name).
