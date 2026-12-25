# EZBond engine

EZBond is a seller of bonds with a page for about 1,700 bonds. A gap filler, asked after the rating agencies.
Gives by ISIN: company, face value, coupon, payment cycle, start, maturity, secured, listing, one rating with its day.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | the list of pages and the bond page | a page was added or removed |
| `read.py` | how a page becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=ezbond`. It names the page or the field that fails.
2. `layout_changed: <name>`: open the website, find the new name, and correct it under `fields` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/ezbond/` without names of people, and run
   `pytest apps/backend/tests/test_feat009_sellers.py`.
5. Set `last_checked` to the day of the check.

## Known behaviour

- The list of all pages (`sitemap.xml`) is read once a day and kept in memory. A bond that is not in the list is not found.
- The website answers 429 after about 6 quick pages, so the engine asks at most 6 pages a minute.
- It stands after the rating agencies and only fills gaps: its rating can be old. For INE04UP07162 it said BBB while the rating was C.
- Its terms of use forbid scraping; its robots.txt allows the pages, but not `/api/`. The Developer knows this and ordered the engine on 2026-12-25. The engine tells its real name in `User-Agent`.
