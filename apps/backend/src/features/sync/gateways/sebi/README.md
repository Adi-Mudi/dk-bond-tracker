# SEBI engine

Gives news: orders and circulars with title, link and date. No facts of one bond.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=sebi`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/sebi/`, run
   `pytest apps/backend/tests -k sebi`, and set `last_checked`.

## Known behaviour

- Most items carry a date without a time.
- `names_company` is true when a news item names the company of the bond.
