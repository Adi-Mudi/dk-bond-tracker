# Control map — database controls → standard → evidence

| Control | Standard | Evidence |
|---|---|---|
| Classification | ISO/IEC 27001 A.5.12 | `classification.csv` |
| Deletion / no trace | A.8.10 · NIST SP 800-88 | P5 §1, DBC-43, `test_p5_storage.py` (remove leaves no trace) |
| Backup | A.8.13 · ISO 22301 | P5 §6, DBC-44, `test_p5_storage.py` (verified restore) |
| Cryptography at rest | A.8.24 · OWASP MASVS-STORAGE | Android file-based encryption, private storage (DBC-42); backup encrypted before upload |
| Logging / audit trail | A.8.15 | `change_log`, `instrument_change` (append-only, B11; both live as long as the owner keeps the bond, DBC-32) |
| Integrity | ISO/IEC 25012 | CHECK / FK / triggers; startup `quick_check` + `foreign_key_check` |
| Hardening | OWASP DB cheat sheet | `trusted_schema = OFF`, `foreign_keys = ON`, app id check (P5 §2) |
| Change control | IEEE 828 | `inputs_baseline.md` §6, ADR-0005, Liquibase changelog + drift check |
| Injection | OWASP SQL Injection Prevention · D29 | **engine rule:** every SQL statement uses bound parameters (`?`); table, column and sort names never come from input — sorts and filters are chosen from a fixed allow-list in the repository layer (S9-9.8) |
| Audit integrity | A.8.15 · NIST SP 800-92 | B11 triggers refuse UPDATE/DELETE on `instrument_change` (DELETE while the bond is on the Watchlist or in the Portfolio, CR-041) and on `change_log` (except with its position, B6). SQLite has no separate insert-only role and the single engine writer could in theory bypass a trigger by dropping it; this is accepted for a one-owner app. Off-device integrity: the backup carries a SHA-256 checked on restore (P5 §6) (S9-11.4) |

## GDPR practice and Statement of Applicability (S9-13.5)

| Control / article | Applies? | How it is met or why not |
|---|---|---|
| GDPR Art. 5 (minimisation, storage limitation) | yes, as practice | two personal fields only; retention table above |
| Art. 25 (by design and default) | yes, as practice | email alerts off by default; amounts hidden option; encrypted backup |
| Art. 30 (record of processing) | yes, as practice | `retention-and-erasure.md` (record of processing) |
| Art. 32 (security of processing) | yes | rows above (encryption, sandbox, app lock, integrity) |
| Art. 33/34 (breach notice), Art. 28 (processors), Art. 35 (DPIA) | N/A — personal use, no controller other than the owner | breach response, processors and DPIA decision in `retention-and-erasure.md` |
| PCI DSS | N/A | no card data |
| HIPAA / health data | N/A | no health data |

Checklist cover: S9-1.x–S9-13.x are answered in these governance files, `inputs/inputs_baseline.md` §9 and `handover.md`.

