# Control map — database controls → standard → evidence

| Control | Standard | Evidence |
|---|---|---|
| Classification | ISO/IEC 27001 A.5.12 | `classification.csv` |
| Deletion / no trace | A.8.10 · NIST SP 800-88 | P5 §1, DBC-43, `test_p5_storage.py` (remove leaves no trace) |
| Backup | A.8.13 · ISO 22301 | P5 §6, DBC-44, `test_p5_storage.py` (verified restore) |
| Cryptography at rest | A.8.24 · OWASP MASVS-STORAGE | Android file-based encryption, private storage (DBC-42); backup encrypted before upload |
| Logging / audit trail | A.8.15 | `change_log`, `instrument_change` (append-only, B11) |
| Integrity | ISO/IEC 25012 | CHECK / FK / triggers; startup `quick_check` + `foreign_key_check` |
| Hardening | OWASP DB cheat sheet | `trusted_schema = OFF`, `foreign_keys = ON`, app id check (P5 §2) |
| Change control | IEEE 828 | `inputs_baseline.md` §6, ADR-0005, Liquibase changelog + drift check |
