# BSE engine

Gives by ISIN: company, bond name, face value, listing.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=bse`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/bse/`, run
   `pytest apps/backend/tests -k bse`, and set `last_checked`.

## Known behaviour

- One answer holds all active debt securities (about 5,500). It is kept in memory for 12 hours.
- The website refuses a request without its own page as `Referer`.
- It gives no coupon, maturity or rating.
