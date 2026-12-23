# CRISIL engine

Gives by company and ISIN: coupon, start, maturity, rating with outlook and date.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=crisil`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/crisil/`, run
   `pytest apps/backend/tests -k crisil`, and set `last_checked`.

## Known behaviour

- The company list is searched by name; each own document holds a table of bonds with their ISIN. The engine starts with
  the newest and goes back until it finds the bond, at most `limits.documents` documents.
- An empty answer means that CRISIL does not know the name.
- Documents of trusts carry the name of the company too. The engine takes the document named after the company.
- A document can be 1.5 MB.
- The older search (`cmd=CR`) misses many companies. Do not go back to it.
- The website refuses AI assistants in its robots.txt. An assistant must not run the live check. The general rules allow
  both pages that the app uses (read on 2026-12-23).
