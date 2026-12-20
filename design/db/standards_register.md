# Standards register — how this design maps to the checklist register D1–D41

| Register | Used in this design | Where |
|---|---|---|
| D1 DAMA-DMBOK2 | modelling, governance, quality, reference data | conceptual, L0–L6, governance/ |
| D2 ISO/IEC 27001/27002 | classification, deletion, backup, logging, cryptography | governance/control-map.md |
| D3 GDPR / EDPB | minimisation, storage limitation, by design, erasure, DPIA check | inputs §9 |
| D4 ISO/IEC 25012 | data quality | governance/quality-rules.md |
| D5 ISO/IEC 11179 | naming, value domains, definitions | conventions.md, dictionary.md |
| D6 SQL:2011 temporal | **not used**: history is kept in append-only tables (B11) | L3 |
| D7 NIST SP 800-88 | clear / cryptographic erase | inputs §9, retention-and-erasure.md |
| D8 OWASP DB / MASVS | hardening, mobile storage | P5 |
| D9 CIS Benchmark | **n/a**: no CIS benchmark exists for embedded SQLite | — |
| D10 Engine documentation (SQLite) | STRICT, pragmas, WAL, ALTER procedure | P0, P5, P7 |
| D11 AWS SaaS Lens | **n/a**: no tenancy (ADR-0004) | — |
| D12 Percona / GitLab / Crunchy | **n/a**: no server or failover | — |
| D13 Flutter on-device store docs | **n/a as chosen**: the engine owns SQLite; the UI does not store data (conventions §1) | — |
| D14 Fowler & Sadalage | versioned, forward-only migrations | P6, migration-plan.md |
| D15 Migration linter | **confirmed with an alternative** (2026-12-11): `test_p9_lint.py` + `liquibase validate` (CI) + `build_changelog.py --check` + `config_audit.py --check`; paid Liquibase policy checks not used | `schema-lock.md` §5 |
| D16 ISO 22301 / NIST 800-34 | RPO / RTO, restore test | inputs §14, P5 §6 |
| D17 IEEE 828 / 1028 / ISO 20246 | baselines, change control, reviews | inputs §6, DESIGN_JOURNEY reviews |
| D18 ISO 3166 / 4217 / 639 / 8601 | ISO 8601 dates; INR only; ISIN ISO 6166 | inputs §11 |
| D19 Google SRE | **n/a**: no service to monitor; the startup check is the health signal | operations/runbooks.md |
| D20 ISO 42010 / 12207 / 31000 / Stage-Gate | gates, risk register | DESIGN_JOURNEY, inputs §13 |
| D21 Liquibase documentation | formatted SQL changelog | P6 |
| D22 GitLab migration guides | **partly**: lock/backfill rules are not needed on a single-user file | — |
| D23 Use The Index, Luke | index design measured | P3 |
| D24 Hoberman / Karwin | anti-patterns avoided (no EAV, no polymorphic links) | L3 |
| D25 Codd/Fagin, Elmasri & Navathe, Connolly & Begg | normal forms, ER mapping, physical steps 3–8 | L3, P0–P7 |
| D26 ISO 29148 / 29119 / IEEE 1012 / BABOK | requirement quality, traceability, tests, CRUD | inputs §4, L5, coverage/ |
| D27 EIA-649 / SemVer | versioned baselines and tags | tags, inputs v1.0 |
| D28 ISO 20889 / 27001 controls | **n/a**: no de-identified copies; single owner | — |
| D29 OWASP cheat sheets | parameterised SQL, secrets out of the DB | P5 §4 |
| D30 RFC 9562 / UAX #15 / IANA tz / RFC 3339 | ULID (not UUIDv7, ADR-0002); IANA Asia/Kolkata; RFC 3339 on the wire | conventions.md |
| D31 drawDB documentation | ERD tool | conventions §6 |
| D32 DB unit-test tools | Python unittest instead of pgTAP (SQLite) | tests/ |
| D33 Ambler / Disciplined Agile / Evans DDD | Path B choice, ubiquitous language | inputs §1, glossary |
| D34 ITIL / DORA / FinOps / NIST 800-57 | change, capacity, cost (no running cost), key handling (Keystore) | inputs §10 |
| D35 IDEF1X / Chen / Barker / crow's foot (IE) / UML 2.5.1 | model levels, crow's-foot cardinality and participation in the ERDs, CRUD matrix, state machines | erd/, coverage/crud-matrix.csv, coverage/state-models.md |
| D36 Batini–Ceri–Navathe / Teorey / Silverston & Hay / Bernstein 3NF / Abbott / Business Rules Manifesto / sqlstyle.guide / Kimball (history) / Specification by Example | noun–verb entity discovery, view merge, 3NF synthesis, rules written as statements, naming style, history tables, spec examples as tests | conceptual_design.md, coverage/business-rules.csv, conventions.md, coverage/history-and-audit.md, tests/test_p8 |
| D37 ISO/IEC 25010:2023 / ISO 9241-210 | performance, reliability, integrity and testability targets (NFR) | inputs §7, §14 |
| D38 ISO/IEC/IEEE 15289 / MADR 4.0 / RACI / MoSCoW / IEEE 1044 / CODEOWNERS | life-cycle records, ADR format, owner roles, priority order, finding records | DESIGN_JOURNEY, adr/, governance/access-roles.md, inputs §5, checklist_audit/ |
| D39 OpenAPI 3.1 / JSON Schema 2020-12 / RFC 4180 / BCP 47 / W3C PROV-O / IEEE 754 | contract fields mapped to columns, CSV registers, provenance (`source_snapshot`, `field_sources`), no floats for money | coverage/field_register.csv, coverage/*.csv, P1, conventions.md |
| D40 Android Room docs / Android offline-first | on-device schema version, atomic migration, recovery (we use our own runner `migrate.py`, not Room) | tools/db-changelog/migrate.py, ADR-0005, operations/backup-and-restore.md |
| D41 SLSA v1.2 / FIPS 180-4 / Twelve-Factor / OWASP Proactive Controls / Fowler PoEAA / BCBS 239 / WP248 | SHA-256 lock records and changelog checksums, one schema in dev and CI, rules enforced in DB and engine, transactions, DPIA screening | locks/, tools/db-changelog/build_changelog.py, .github/workflows/db-migrate.yml, governance/ |

The citations listed here earlier without a D-entry (ISO/IEC 25010, MoSCoW, W3C PROV-O, MADR 4.0, ISO/IEC/IEEE 15289, Barker / crow's foot) now map to D35–D39 in the updated checklist (1,222 checkpoints).

"To check" entries: none (D15 confirmed at Schema Lock).
