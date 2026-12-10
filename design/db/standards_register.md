# Standards register — how this design maps to the checklist register D1–D34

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
| D15 Migration linter | **To check**: Liquibase policy checks are not run yet (no sqlite-jdbc); the drift guard covers schema equality | inputs §17 O1 |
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

Checklist citations that have **no D-entry** in the checklist's own register: a checklist-side gap, recorded here so every citation resolves.

| Citation | Used in this design | Where |
|---|---|---|
| ISO/IEC 25010 | performance and reliability targets (NFR) | inputs §7, §14 |
| MoSCoW | priority order | inputs §5 |
| W3C PROV-O | ingest provenance: `source_snapshot` (source, fetched_at), `field_sources` | P1, conceptual |
| MADR 4.0 | ADR format (context, options, decision, consequences) | adr/ |
| ISO/IEC/IEEE 15289 | content of the life-cycle records (stage records, baselines) | DESIGN_JOURNEY |
| Barker / crow's-foot notation | cardinality and optionality in the ERDs | erd/ |

"To check" entries: **D15** only, to be confirmed before Schema Lock (batch 11).
