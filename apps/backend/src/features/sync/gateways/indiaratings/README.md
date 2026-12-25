# India Ratings engine

Gives by company and ISIN: coupon, start, maturity, rating with outlook and date.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=indiaratings`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/indiaratings/`, run
   `pytest apps/backend/tests -k indiaratings`, and set `last_checked`.

## Known behaviour

- Search, then the list of press releases, then the newest releases that hold the ISIN (`limits` in `source.json`).
- One company can have two entries, a current and a former name. Both are asked.
- An unknown name gives an empty list.
