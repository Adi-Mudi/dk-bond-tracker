# CARE engine

Gives by company only: rating with outlook and date.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=care`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/care/`, run
   `pytest apps/backend/tests -k care`, and set `last_checked`.

## Known behaviour

- The rating belongs to the company, not to one bond. The facts hold no ISIN for that reason.
- The website was rebuilt in 2026. The old address no longer works.
