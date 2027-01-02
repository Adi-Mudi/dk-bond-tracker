# Acuité engine

Gives by company and ISIN: rating with outlook and date, listing, kind of bond.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=acuite`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `gateways/approved-hosts.json`.
4. Save a new sample in `apps/backend/tests/fixtures/acuite/`, run
   `pytest apps/backend/tests -k acuite`, and set `last_checked`.

## Known behaviour

- The website writes `latest-intrument`, without the second `s`. This is correct.
- Its table gives no coupon and no maturity.
- The page `latest-intrument` is slow on some days: 7 to 27 seconds on 2026-12-25. A Fetch waits at most
  5 seconds more when all other websites are ready. Then it goes out without Acuité and the log says "no answer in time, left out". Nothing to repair here: run the test again later.
