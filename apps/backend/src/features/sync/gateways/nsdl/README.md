# NSDL engine

Gives by ISIN: company, description, face value, coupon, maturity, kind. It also knows government bonds.

| File | Holds | Change it when |
|---|---|---|
| `source.json` | link, field names, month codes, amount words, test bond | a link, a field name or a code changed |
| `fetch.py` | the one search page | the search works in another way |
| `read.py` | how the description becomes facts | NSDL writes the description in another way |

## Repair

1. Run `make source-check SOURCE=nsdl`. It names the page or the field that fails.
2. Correct the name under `fields` or the link under `pages` in `source.json`.
3. Save a new sample in `apps/backend/tests/fixtures/nsdl/`, run `pytest apps/backend/tests -k nsdl`,
   and set `last_checked`.

## Known behaviour

- The facts are inside one line of text: `10.04 BD 07JU27 FVRS10LAC` is coupon, maturity, face value.
- `JN` is January and `JU` is June (measured on 4,701 bonds, 2026-12-23). Old government bonds use `JN` for June too,
  so their date stays empty unless the day is 31.
- The date after `LOA UPTO` is the letter of allotment, not the maturity.
- Securitised bonds (`15` at places 8 and 9 of the ISIN) and security receipts (`18`) carry the **issue** date in the
  name. The engine gives no maturity for them (`named_by_issue_date`).
- A code such as `ARG25SP81` is a series name, not a date.
- Measured on 46,000 debt securities on 2026-12-23: the date agrees with the ISIN list for 98.8 % of the dates read.
