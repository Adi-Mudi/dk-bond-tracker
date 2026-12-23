# NSDL India Bond Info engine

Gives by ISIN: company, face value, coupon, payment cycle, payment day, start, maturity, secured, ratings, listing.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | the order of the pages | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=indiabondinfo`. It names the page or the field that fails.
2. `layout_changed: <path>`: open the website, find the new name, and correct it under `fields` in `source.json`.
3. `status 404`: the link moved. Correct `path` under `pages`.
4. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
5. Save a new sample in `apps/backend/tests/fixtures/indiabondinfo/` and run
   `pytest apps/backend/tests -k indiabondinfo`.
6. Set `last_checked` to the day of the check.

## Known behaviour

- An unknown bond: the issuer page answers 200 with empty values, the other pages 400 "No Record Found".
- A government bond has no detail pages here.
- The website drops the connection when it is asked too fast.
