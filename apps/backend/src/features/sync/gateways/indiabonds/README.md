# India Bonds engine

India Bonds is a seller of bonds with a page for nearly every listed bond. Third choice after NSDL India Bond Info and Bond Central.
Gives by ISIN: company, face value, coupon, payment cycle, maturity, secured, listing, the rating of each agency with its day.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | the search and the bond page | a page was added or removed |
| `read.py` | how a page becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=indiabonds`. It names the page or the field that fails.
2. `layout_changed: <name>`: open the website, find the new name, and correct it under `fields` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/indiabonds/` without names of people, and run
   `pytest apps/backend/tests/test_feat009_sellers.py`.
5. Set `last_checked` to the day of the check.

## Known behaviour

- Two calls: the search gives the name of the page, then the page itself.
- The top box can show "-" as the rating while the block of the agency below shows C. The engine reads the blocks of all agencies.
- "Not listed" on the page is not trusted: the listing is `unknown`.
- One bond is free, then the website asks for an account ("To see more details about the bond … Login"). The engine
  keeps the cookies as a browser does, names this page `sign-in page` in the log and leaves the website alone for
  a day. Do not delete the cookies to get past it: that would go around the login of the website.
- The sign-in page shows sample data of another company (Tata Motors, AAA). It must never be read as a bond.
- It never says that a bond is unrated: a missing rating here is no proof.
- Its terms of use forbid robots; its robots.txt allows the pages. The Developer knows this and ordered the engine on 2026-12-25. The engine tells its real name in `User-Agent`.
