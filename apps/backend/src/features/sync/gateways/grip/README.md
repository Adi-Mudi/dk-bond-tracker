# Grip engine

Grip is a seller of bonds with a directory of bonds. A gap filler, asked after the rating agencies.
Gives by ISIN: company, face value, coupon, payment cycle, start, maturity, ratings without a day.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | the page that is asked | a page was added or removed |
| `read.py` | how a page becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=grip`. It names the page or the field that fails.
2. `layout_changed: <name>`: open the website, find the new name, and correct it under `fields` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/grip/` without names of people, and run
   `pytest apps/backend/tests/test_feat009_sellers.py`.
5. Set `last_checked` to the day of the check.

## Known behaviour

- The link needs only the ISIN; the website sends us on to the full name of the page.
- A bond it does not know gives 404 "Page Not Found".
- It stands after the rating agencies and only fills gaps: its rating can be old. For INE04UP07162 it said BBB while the rating was C.
- The page says when its data was last updated: 14 Jul 2026 on the day of the check.
- Its terms of use forbid robots; its robots.txt allows the pages. The Developer knows this and ordered the engine on 2026-12-25. The engine tells its real name in `User-Agent`.
