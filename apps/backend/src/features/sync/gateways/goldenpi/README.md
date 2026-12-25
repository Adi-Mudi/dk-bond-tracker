# GoldenPi engine

GoldenPi is a seller of bonds with a page for about 1,900 bonds. A gap filler, asked after the rating agencies.
Gives by ISIN: company, coupon, payment cycle, secured, one rating without a day.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | the page that is asked | a page was added or removed |
| `read.py` | how a page becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=goldenpi`. It names the page or the field that fails.
2. `layout_changed: <name>`: open the website, find the new name, and correct it under `fields` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/goldenpi/` without names of people, and run
   `pytest apps/backend/tests/test_feat009_sellers.py`.
5. Set `last_checked` to the day of the check.

## Known behaviour

- The link needs only the ISIN.
- A bond it does not know gives a page with "This bond is Invalid".
- It keeps bonds that have ended: for INE721A08CC0 it was the only website with a rating.
- The rating has no day, so a dated rating of another website is preferred.
- Its terms of use were not read, because robots.txt closes that page to robots; the bond pages are open. The Developer knows this and ordered the engine on 2026-12-25. The engine tells its real name in `User-Agent`.
