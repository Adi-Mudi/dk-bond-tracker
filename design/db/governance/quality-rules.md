# Data quality rules (ISO/IEC 25012)

| Characteristic | Rule | Target | Enforced by |
|---|---|---|---|
| Accuracy | official facts only from fetch; highest priority source wins; disagreeing rating kept | 100 % | engine merge (B10), `field_sources`, `dissenting_rating` |
| Accuracy | money exact in paise; TDS ≤ 10 % of interest | 100 % | CHECK (B8) |
| Completeness | user-required values present | 100 % | NOT NULL + non-blank CHECKs |
| Completeness | official facts may be empty until fetched | shown as "not known" | DBC-39 |
| Consistency | every value in its domain; links valid; business rules B1–B16 | 100 % | 204 CHECKs, 14 FKs, 58 triggers; `foreign_key_check` at start |
| Currentness | age of facts and of the last backup visible | always shown | `last_fetched_at`, `fetch_run`, `last_backup_at` |
| Uniqueness | one active ISIN per company; one payment per month; one reminder per month | 100 % | B1 triggers, UNIQUE |

Measured by: 73 automated tests (`design/db/physical/tests/`). Owner: Developer (data steward).
