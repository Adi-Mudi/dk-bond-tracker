# Data quality rules (ISO/IEC 25012)

| Characteristic | Rule | Target | Enforced by |
|---|---|---|---|
| Accuracy | official facts only from fetch; highest priority source wins; disagreeing rating kept | 100 % | engine merge (B10), `field_sources`, `instrument_rating`, one row for each sentence |
| Accuracy | money exact in paise; TDS ≤ 10 % of interest | 100 % | CHECK (B8) |
| Completeness | user-required values present | 100 % | NOT NULL + non-blank CHECKs |
| Completeness | official facts may be empty until fetched | shown as "not known" | DBC-39 |
| Consistency | every value in its domain; links valid; business rules B1–B18 | 100 % | 250 CHECKs, 16 FKs, 64 triggers; `foreign_key_check` at start |
| Currentness | age of facts and of the last backup visible | always shown | `last_fetched_at`, `fetch_run`, `last_backup_at` |
| Uniqueness | one bought bond per company, one watched entry per ISIN and broker; one payment per month; one reminder per month | 100 % | B1 triggers, UNIQUE |

Measured by: all automated tests in `tests/integration/` (run on every change in CI). Owner: Developer (data steward).

**When a rule fails (S9-10.3):** nothing is quarantined, because a bad write is refused whole (CHECK, FK or trigger → the transaction rolls back) and the engine returns the contract error (L4 §5a), so the owner fixes the input on the screen. A failed fetch keeps the last good facts, writes `fetch_run` = failed and raises a fetch-failed alert. A failed startup check (`quick_check`, `foreign_key_check`) stops the app with the restore offer (`operations/runbooks.md`). Issue owner: the Developer; fix by the next release.

**First real-data profile (S9-10.4):** at build step 8 (first real use, inputs §17 O6) the Developer runs a profile of the owner's data: null rate per column, value ranges and patterns against the CHECK rules, row counts against `entities.csv`. It becomes the quality baseline (`handover.md` G6).

**Scorecard substitute (S9-10.5):** a 30-day trend dashboard needs a server, which this app does not have. Instead: the startup integrity checks run on every open, the screens show the age of facts and of the last backup, and the full test suite runs before every release; any failure is a release blocker.
