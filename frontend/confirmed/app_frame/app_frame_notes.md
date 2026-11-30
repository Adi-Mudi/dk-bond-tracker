# Static Layout — App Frame (LOCKED 2026-11-24)

## Grounding (read before design, per developer)
1. `APP_SKELETON.md` §1 — Android frame: top app bar 56px (app name left, notifications right), one bottom nav (5 destinations), FAB 56px right:16/bottom:104, **excluded**: drawer / duplicate tab bars / second FAB style. Flutter mapping: `Scaffold + NavigationBar + FloatingActionButton(endFloat)`.
2. `DESIGN.md` §5 — grid 4/8, mobile padding 16px, touch ≥48px, contrast ≥4.5:1, status never color-only, mobile = summary-first cards.
3. Old-app captures (removed2026-11-28 — old framework cleared) — destination set was: Dashboard, Portfolio, Watchlist, Goals, More (+ Alerts/Settings secondary).
4. Chrome audit of the two locked pages — found the mismatch this frame resolves (dashboard: title-in-bar, no sync; portfolio: no avatar).

## Contract (canonical — supersedes per-page chrome drift)
- Top bar: brand left; **sync → bell → avatar** right; no titles/search/verified-badge in the bar.
- Search lives in page content.
- Bottom nav: 5 items, active = page indicator.
- FAB: 56px `#2456E6`, right 16 / bottom 104, Add Bond, identical everywhere.
- Dynamic zone: only zone that changes per page.
- Flutter build (F3/F4) reads this contract as the chrome source of truth.

## Alignment sequencing (developer: "go one by one")
Pages align to this frame as they are visited in the page-by-page pass; dashboard bar alignment deferred (its Stitch source is stale vs the amnesty-era lock — see PM report 2026-11-24, options a/b/c; dashboard artwork untouched for now).

## Stitch
- Board screen: `398d626c974b459cbff5523b1534a50d` (project `17110477162175329772`), HTML-only export.

## RELOCK round (2026-11-30, developer "design log approved, import all")

- **Nordic Mist shell spec** replaced the dark contract (chain 3022714201790711516 → 0db6e36a89c84e9b940076b6f4b6aa4f; import md5 c1e152fad1a14dfdca5eb59b8ce4e797; dark v1 archived canvas_archive/3022714201790711516.html).
- **Research basis:** M3 top app bar (≤2 trailing icons + avatar, left title) · 3–5 bottom destinations · 48dp targets · lower-third FAB.
- **Sync status upgrade (developer):** sync FIRST in cluster (Sync → eye-off → Bell → Avatar); sync = web fetch with always-visible relative last-fetched time (just now / 2h ago / yesterday / 24h ago); states Synced/Syncing/Success accent + FAILURE red #9C3B44 until next successful fetch; sync state legend on spec; contract row 1 updated.
- **Other changes:** eye-off added to contract (hide-amounts ruling) · FAB #2456E6 → #28595B (coords unchanged) · single theme Q12 (Zero Theme Switcher) · NO export.
- **Follow-ups:** (1) page top-bars need sync-first sweep to match contract; (2) portfolio mobile parity (2 dark files).
