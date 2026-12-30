# Version 1 change batch — DK Bond Alert

| | |
|---|---|
| Version | 0.4.1 · 2026-12-20 |
| Status | collected from the Developer's answers of 2026-12-20; applied in one batch to the requirements, the contract and the database |
| Detail | `docs/planning/front-end-gaps-report.html` |

## Change 1: the company rule on the Watchlist and in the Portfolio (DBC-01)

The Developer, 2026-12-20: one company, one active bond; this core rule stands above everything. On the Watchlist the same ISIN at different brokers is allowed, but only one may be bought. When the bond is already in the Portfolio, it is not allowed on the Watchlist.

**New rule text:** "A company SHALL have at most ONE bought bond that is not finished. While the company has no bought bond, the Watchlist SHALL accept the same ISIN once per broker. While the company has a bought bond that is not finished, the Watchlist SHALL refuse every bond of this company, from any broker and by any way of input."

| # | Situation | Result |
|---|---|---|
| 1 | Company is new | allowed on the Watchlist |
| 2 | Same ISIN, another broker, nothing bought | allowed on the Watchlist |
| 3 | Same ISIN, same broker again | refused |
| 4 | Another ISIN of the same company, nothing bought | refused |
| 5 | Buying one of the brokers' entries | allowed, once |
| 6 | Buying a second one while the first is not finished | refused |
| 7 | Adding any bond of a company that is in the Portfolio | refused |
| 8 | The other brokers' entries when one is bought | removed in the same step; only the bought one is recorded |
| 9 | The bought bond is finished (matured or exited) | the company is free again (DBC-02) |

**Confirmed by the Developer, 2026-12-20. Written into (change 1 done, not yet audited):** core rules DBC-01, DBC-02, DBC-03, DBC-10 and their tests; PRD, RTM and Watchlist requirements WL-C4, WL-D6, WL-D7; contract `createBond`, `moveBond` and their error texts; database trigger `tr_bond_position_bi_b1_one_active`, a new check on `holding`, the rename trigger, their tests, and a separate database report; domain model, glossary, test plan, user docs plan, traceability, coverage lists; the Add Bond message.

## Other changes

**State on 2026-12-20:** changes 2 to 13 and 15 are written into the PRD, the RTM, the core rules, the contract (0.5.0), the security design, the feature list and the traceability list (not yet audited). The Developer confirmed on 2026-12-20: Maturing starts 90 days before maturity; one label at a time, Danger always before Maturing.

| # | Change | Source |
|---|---|---|
| 2 | The app name is "DK Bond Alert" wherever the user sees it | FE-D-08 |
| 3 | Rating alert card and suggested broker names in version 1 (WL-B1, WL-B2, WL-C13) | FE-S-17 |
| 4 | Compare-brokers card: a later version (WL-D6, WL-D7) | FE-S-17 |
| 5 | Link to goal in version 1, on Move to Portfolio or later in the Portfolio; never changed once set (WL-E2, WL-E3) | FE-S-18 |
| 6 | "View history" and "Edit target" are shown with a COMING SOON label (WL-F2). Replaced in part on 2026-12-26: "Edit target" works | FE-S-07 |
| 7 | Four state names: Danger with its reason, Maturing, On-going, Matured (PF-H3, PF-H4, PF-P2); the Portfolio filter is "Maturing / Matured" | FE-S-20 |
| 8 | Removed from the app and never shown: the ten texts marked "remove this text" in `docs/reviews/fe-design/screen-texts.proposed.json` (changes AB-P3) | FE-S-13 |
| 9 | Screenshots allowed; the recent-apps preview hidden on Android 13 and newer (SEC-12) | FE-S-23 |
| 10 | Smallest text 11, from one shared design values file | FE-S-11, FE-D-01 |
| 11 | Google Drive backup (encrypted on the phone, opened by the same Google account, optional password as extra lock, at most once a day, three copies, restore only after a new installation; `design/security/backup-encryption.json`) and email alerts stay in version 1; 16 pages confirmed (`design/frontend/stitch/confirmed/backup/`, `design/frontend/stitch/confirmed/email-alerts/`); other undrawn pages are COMING SOON | FE-S-19 |
| 12 | Tap on "auto" shows the source and the day | FE-S-21 |
| 13 | Complete payout schedule: upcoming payouts only (DB-C5) | FE-S-09 |
| 15 | "Depository Mismatch Alerts" removed; two alert switches (ST-N2, ST-O1, ST-O3, ST-X4) | FE-S-24 |
| 14 | Empty, loading and error pages are drawn (`design/frontend/stitch/confirmed/page-states/`) | FE-S-01 |
