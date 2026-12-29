# Shared parts — DK Bond Alert

| | |
|---|---|
| Version | 0.1.4 · 2026-12-28 |
| Status | approved by the Developer, 2026-12-20 (FE-D-11) |
| Source | `docs/reviews/fe-design/shared-components.proposed.json`; change that file first, then this page |

A shared part is built once and used on two or more pages. This is the only list that counts; the older lists (22 in app_essentials, 40 in app_components, 25 in the inventory) stay as history.

**35 shared parts, 10 of them built first.**

| # | Part | Used on | Variants | Built first | Old numbers (essentials · components · inventory) | Note |
|---|---|---|---|---|---|---|
| 1 | AppTopBar | every page | root | yes | E1 · – · E1, W12, G6 | built together with GlassTitle, SyncStatus and CountBadge, which sit inside it (FE-D-15) |
| 2 | AppBottomBar | every page | — | yes | E2 · 34 · E2 |  |
| 3 | AppButton | every page | primary, secondary, outline, text, destructive | yes | E8 · 10, 11, 12, 13 · E8, B6 |  |
| 4 | AppIconButton | every page | — | yes | E15 · 14 · E15 |  |
| 5 | AppTextField | Watchlist, Portfolio, Goals, Search | text, money, note, read-only; label, helper and error text are part of it | yes | E9 · 1, 2, 6, 7, 8, 40 · E9 |  |
| 6 | SegmentedTabs | Dashboard, Portfolio, Watchlist, Goals, Settings (option row) | with counts; as option row (S4) | yes | E3 · 33 · KIT33, E3 |  |
| 7 | StatusPill | Dashboard, Portfolio, Watchlist, Goals, Search, Alerts | danger, due, paid, scheduled, matured | yes | E13 · 18, 19 · E13, KIT19 |  |
| 8 | AppCard | every page | plain, danger, danger with a coloured edge, tappable, with a grey title band (CardBand, FE-D-40) | yes | – · 26 · W1, D4, F3 | built: `apps/frontend/lib/core/widgets/app_card.dart`; every outer card of every page uses it and no page draws its own (FE-D-39, AF-A14) |
| 9 | MessageBanner | every page | info, warning, error with Try again | yes | E11 · 30, 31 · E11, KIT31, S9 |  |
| 10 | EmptyState | every page with a list | — | yes | E12 · 32 · E12, Q9 |  |
| 11 | BackBar | Alerts, Settings, Portfolio, Dashboard, Watchlist | with or without ⋮ menu |  | – · – · AL-SUB, D12 |  |
| 12 | SyncStatus | every page (in AppTopBar) | coming soon, never, syncing, fresh, old, very old, failed |  | – · – · FA1 |  |
| 13 | AddButton | Dashboard, Portfolio, Watchlist, Goals | Add Bond, New goal |  | – · 15 · FAB |  |
| 14 | DateField | Watchlist, Portfolio, Goals | — |  | – · 3 · F17 |  |
| 15 | SelectField | Watchlist, Portfolio | — |  | – · 4 · F15 |  |
| 16 | ChoiceChips | Watchlist, Portfolio | with or without free text |  | – · 5, 25 · F18, F20 |  |
| 17 | AppSwitch | Settings, Portfolio | two-value (10 % / 0 %) |  | E18 · – · E18 |  |
| 18 | ReadOut | Watchlist, Goals, Portfolio | — |  | – · 9 · KIT9, G4 |  |
| 19 | FilterChips | Dashboard, Portfolio, Watchlist, Alerts, Search | with counts |  | – · – · F1, D2, A1 | built: `apps/frontend/lib/core/widgets/filter_chips.dart` (FE-D-42) |
| 20 | TagChip | Watchlist, Portfolio, Search, Settings | tag, rating, auto / you enter, locked, coming soon |  | – · 17, 20, 21, 22 · W6, Q-YLD |  |
| 21 | CountBadge | every page (bell, tabs) | hidden at zero |  | E20 · 24 · E20 |  |
| 22 | InitialsAvatar | no page since 2026-12-25; the round DK sign is part of GlassTitle (FE-D-15) | — |  | E22 · – · E22 |  |
| 23 | SettingRow | Settings, About | label, value, arrow or outside link |  | – · – · S1, B3 |  |
| 24 | ActionStack | Dashboard (Holding Detail), Alerts (Advisory detail) | main action above a second one |  | – · – · D14, A4 |  |
| 25 | StatCell | Dashboard, Watchlist, Goals, Portfolio | — |  | E4 · 28 · E4, D1 |  |
| 26 | ThinDivider | every page | — |  | E19 · – · E19 |  |
| 27 | ProgressRail | Goals, Portfolio, Search | — |  | E14 · – · E14 |  |
| 28 | AppBottomSheet | Watchlist, Portfolio, More | — |  | – · 35 · F13 |  |
| 29 | AppDialog | Watchlist, About | — |  | – · 36 · KIT36, B5, W16, W18 |  |
| 30 | OverflowMenu | Watchlist, Goals | — |  | E10 · 37 · E10 |  |
| 31 | FetchState | Watchlist, Search | found, checking, offline, not found |  | – · 39 · – |  |
| 32 | AlertCard | Alerts, Watchlist | one line, with advice |  | – · 27 · KIT27, A2 |  |
| 33 | ToTopButton | Watchlist, Portfolio, Goals (long lists) | — |  | – · – · W14, G11 | asked for by WL-H3 and PF-A3, but not drawn inside a phone frame; the TOP button on the boards belongs to the board |
| 34 | ListSkeleton | every list | card, row |  | – · – · – |  |
| 35 | AppSnackbar | every page | with Undo |  | – · – · – |  |

## Not shared

These stay in the folder of their own page.

| Old numbers (essentials · components) | Why |
|---|---|
| E5, E6, E7 · – | only on Goals; stay in the Goals folder (app_essentials scope note) |
| E16 · – | only on Watchlist (Add Bond, the old tick "Secured"); no longer used since the box Security (FE-D-26) |
| E17 · 23 | only in the broker comparison, a later version (WL-D6) |
| E21 · – | a phone has no mouse pointer; help is a text line |
| – · 16, 29 | only on Watchlist; stay in the Watchlist folder |
| – · 38 | navigation logic, not a component (docs/planning/app-navigation.yaml) |
