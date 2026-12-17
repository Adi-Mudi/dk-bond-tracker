# Quarterly review view — SLOs, error budgets and releases

Version 0.1.0-dev.2+space-table-added · 2026-12-17 · owner: the Developer · audience: the owner (status) and the Developer (SLO review)

Built each quarter from the daily summary (daily-summary.md), the shell log (HO-OBS-04) and the GitHub Releases list; kept with the quarterly review record. Next review 2027-03-31.

## SLO table (one row per SLO in observability/slo/*.yaml)

| SLO | Target | Window | Good / valid this window | Budget remaining (events and %) | Burn rate 1 d / 7 d | Status |
|---|---|---|---|---|---|---|
| critical-path-availability | 99.9 % | 28 d | | | | OK / AT RISK / SPENT |
| read-latency | 95 % ≤ 200 ms | 28 d | | | | |
| write-latency | 95 % ≤ 300 ms | 28 d | | | | |
| cold-start | 95 % ≤ 3.5 s | 28 d | | | | |
| engine-start | 99 % | 28 d | | | | |
| lookup-within-deadline | 99 % | 28 d | | | | |
| identity-success | 95 % | 30 d | | | | |
| feedback-sent | 99 % | 28 d | | | | |

## Releases in the quarter (deploy markers)

| Release (tag) | Installed on | Crash / ANR records (previous_exit) | New error fingerprints | Device-pass result | Rolled forward by |
|---|---|---|---|---|---|

## Space (log budget 5 MB / 7 days: engine 4 MB + shell 1 MB)

| Month | Engine log bytes / day (log.pipeline bytes, average and max) | Rotations | Drops | Shell file size at the pull | Share of the cap |
|---|---|---|---|---|---|

## Owner's status line

One sentence for the owner: "The app stayed within its targets this quarter" or which target was missed and what the fix release changed.

## Housekeeping

A column or view that nobody used in two reviews in a row is removed at the next review.
