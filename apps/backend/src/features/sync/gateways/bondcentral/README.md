# Bond Central engine

Bond Central is the free public bond website of the association of the online bond platforms, started by SEBI in 2025.
It is the backup of NSDL India Bond Info. Gives by ISIN: company, face value, coupon, payment cycle, start, maturity,
secured, one rating, the word "Unrated", listing.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | link, field names, headers, speed limit, test bond | the link or a field name changed |
| `fetch.py` | the one page that is asked | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=bondcentral`. It names the page or the field that fails.
2. `layout_changed: <name>`: open the website, find the new name, and correct it under `fields` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/bondcentral/` and run `pytest apps/backend/tests -k bondcentral`.
5. Set `last_checked` to the day of the check.

## Known behaviour

- Not every bond is there: of 30 bonds chosen by chance on 2026-12-25, 18 gave data, 10 gave 404 "No securities found".
- For some bonds the website itself fails with 500, each time again. Nothing to repair here.
- It names one rating agency for a bond, also when two agencies rate it. The other engines give the second one.
- A government bond is not there.
- The engine tells its real name in `User-Agent`. No permission is written on the website and no ban either.
