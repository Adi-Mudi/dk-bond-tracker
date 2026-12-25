# ICRA engine

Gives by company only: rating with outlook.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | links, field names, headers, speed limit, test bond | a link or a field name changed |
| `fetch.py` | which pages are asked, in which order | a page was added or removed |
| `read.py` | how an answer becomes bond facts | the website was rebuilt |

## Repair

1. Run `make source-check SOURCE=icra`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. A new web address must also be added to `APPROVED_HOSTS` in `gateways/client.py`.
4. Save a new sample in `apps/backend/tests/fixtures/icra/`, run
   `pytest apps/backend/tests -k icra`, and set `last_checked`.

## Known behaviour

- The rating belongs to a kind of borrowing, not to one bond. The facts hold no ISIN and no date for that reason.
- `bond_words` in `source.json` names the kinds that count as bonds, best first.
- An unknown name gives an empty list. A company without a bond rating is `not found`.
