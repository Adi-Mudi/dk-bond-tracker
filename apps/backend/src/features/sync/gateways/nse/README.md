# NSE engine

Gives by ISIN: coupon, payment cycle, payment day, start, maturity, listing, kind, the rating of each agency with its day.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=nse`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/nse/`, run
   `pytest apps/backend/tests -k nse`, and set `last_checked`.

## Known behaviour

- One daily file holds all securities (about 10,600). The report list names the newest file.
- The file is kept in memory for 12 hours, so only the first lookup downloads it.
- `RESET` as the rate means a changing coupon: the coupon stays empty.
- `Permitted` means traded on NSE but not listed there: the listing is `unknown`.
- The website moved from `nseindia.com` to `nseindia.in`.
- The rating list (`/api/corporate-credit-rating`) names every rating told to NSE for the ISIN. The newest row of each
  agency counts; on the same day the weaker grade counts. A withdrawn or suspended rating does not count, and it ends
  the older ratings of the same agency on every website.
- The daily file and the rating list may fail alone: the other one still gives its facts, and the failure is logged.
- The terms of use of NSE forbid automatic reading. The Developer knows this and ordered it on 2026-12-25.
