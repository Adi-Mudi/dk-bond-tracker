# Assumptions and constraints — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.0 · 2026-12-18 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer |
| Sources | `design/backend/inputs/inputs.json` (assumptions A1–A6); `problem.md`; `docs/planning/test-plan.md` §2 |

## Assumptions

An assumption is believed true but not yet proven. Each has an owner and a date by which it is confirmed or replaced by a decision.

| ID | Assumption | Owner | Confirm by | How it is confirmed |
|---|---|---|---|---|
| A1 | The phone's SQLite is version 3.37 or newer (the engine checks at start). | back end | first engine start on the reference phone | start-up check (HO-NFR-03) |
| A2 | One engine process is the only writer to the database. | back end | first engine code | L3 test of the single writer (NFR-CAP-002) |
| A3 | The phone's clock gives the local date ("today"). | Developer | Design Gate | owner confirms |
| A4 | Bonds are held in whole units. | Developer | Design Gate | owner confirms (DBC-33) |
| A5 | The Flutter app is the only client of the engine and ships in the same APK. | Developer | Design Gate | owner confirms |
| A6 | The 11 public data sites stay reachable without sign-in; a format change is handled by the source gateway. | back end | before each release | the live check of every source (Test Plan §9.20) |

The back-end inputs set 2026-12-20 as the date for A1–A6. Where an assumption can only be proven by running code, its date here is the first moment it can be checked; the Design Gate (step 6.1) is the latest date for the others.

## Constraints

| Constraint | Value | Source |
|---|---|---|
| Budget | 0 per month, no paid service | `problem.md` |
| Team | 1 person, 2 AI auditors | `problem.md` |
| Platform | Android only, one phone, no server, no web app | `problem.md` |
| Data | stays on the phone; no export; Google Drive backup in version 1 but held until its encryption is designed (SEC-P7) | security design; owner ruling OD-3 |
| Front end | the locked design in `frontend/confirmed/` is not changed; requirements and other documents follow it | owner ruling, 2026-12-08 and 2026-12-17 |
