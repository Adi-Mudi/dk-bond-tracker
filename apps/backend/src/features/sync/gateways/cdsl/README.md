# CDSL engine

Gives by ISIN: company, name, series, secured, face value, coupon, payment cycle, start, maturity, listing.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=cdsl`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/cdsl/`, run
   `pytest apps/backend/tests -k cdsl`, and set `last_checked`.

## Known behaviour

- Built and tested with saved pages of 2026-12-15. The live check is run by the Developer.
- The website refuses AI assistants in its robots.txt. An assistant must not run the live check.
- Every value has its own label name in the page. The names are under `fields` in `source.json`.
