# Database Requirements Coverage — Report

- Date: **2026-12-09**
- Path: B (with requirements) · Checklist: `tools/checklists/design/05_database.json` v1.0.0, subtab **Requirements Coverage**
- Fix task: B2c (coverage registers) · Branch: `db-design-scratch` · Status: **PARTIAL — 3 of 8 coverage files present; 9 rulings open**

## 1. Sources pinned for this run

| Source | Version | Date | Path |
| --- | --- | --- | --- |
| Contract (OpenAPI 3.1) | v0.2.9 — 50 operations / 41 paths | 2026-12-08 | `contracts/openapi.yaml` + `contracts/schemas/*.json` (14 files) |
| Global RTM | v1.1 (draft) — 250 requirements / 250 bindings | 2026-11-30 | `docs/requirements/dk_bond_tracker_global_rtm_20261130.json` |
| Global PRD | v1.1 (draft) | 2026-11-30 (base) | `docs/requirements/dk_bond_tracker_global_prd_20261130.json` |
| Conceptual ERD | Stage-2 checkpoint, sha `dba2002faf5fad96` — 11 tables / 5 relations / 22 enums | 2026-12-09 | `.IDE_Plans/db_stage2_erd/checkpoint_20261209_stage2_erd.json` (must move to `design/db/erd/` — blocker B2) |

## 2. Files in `design/db/coverage/` (this fix)

| File | Rows (excl. header) | Status |
| --- | --- | --- |
| `crud-matrix.csv` | 11 (one per entity) | DONE |
| `field-mapping.csv` | 477 | DONE |
| `coverage-report.md` | this file | DONE |
| `data-requirements-inventory.csv` | — | PENDING (not in fix B2c) |
| `state-models` / `business-rules` / `history-and-audit` / `gap-log` | — | PENDING (not in fix B2c) |

Both CSVs: UTF-8, comma separator, one header row, stable ID column, parse clean (0 errors).

## 3. CRUD matrix counts (`crud-matrix.csv`)

- Entities: **11** — Bond, BondMaster, PaymentLedgerEntry, BondChangeHistory, Goal, Alert, AppPrefs, SyncState, UpdateState, AlertFeedState, FeedbackOutboxEntry.
- Cells cite `contracts/openapi.yaml` operationIds (44 of 50 ops referenced; 0 unknown tokens).

| Letter | Entities with ≥ 1 op | Count |
| --- | --- | --- |
| C | all 11 (system-created singletons and audit rows noted in `notes`) | **11 / 11** |
| R | all except FeedbackOutboxEntry | **10 / 11** |
| U | all except BondChangeHistory (append-only) | **10 / 11** |
| D | Bond, PaymentLedgerEntry (cascade only), Alert (feed clear) | **3 / 11** |

Every blank cell carries a recorded rule in the `notes` column (checklist CRUD 5.4): immutable ledger, append-only history, singleton rows never deleted, reference cache never deleted (INV-D9), archive-not-delete for goals (Q-DELETE).

The 6 operations not cited: `applyLookup` (OP-4 pending), `testEmailAlert` (no entity write), `startGmailConnect` / `oauthCallback` / `disconnectGmail` (token lives in the OS Keystore, not this DB), `getHealth` (system probe).

## 4. Field mapping counts (`field-mapping.csv`)

Columns: `schema_file, property, parent_entity, rtm_id, comment_refs`.

- Total property rows: **477** = 278 from the 14 files in `contracts/schemas/` + 199 inline object properties in `contracts/openapi.yaml` (request bodies and 2xx response bodies; HTTP headers and `shared-conventions.json` scalar `$defs` excluded — they carry no object properties).
- Every row has a home: entity-backed **302**, `read-model (derived)` 129, `transport envelope` 39, `app metadata (not stored)` 7 → **477 / 477 = 100 % field-home coverage**, 0 orphans.
- Rows carrying an RTM id inside the schema comment: **225 / 477 = 47.2 %** (96 distinct RTM ids referenced).
- Rows carrying any requirement-style comment ref (FEAT- / SEC- / IF- / RTM): 241 / 477 = 50.5 % (113 distinct refs).
- Rows with no comment ref at all: 236 — these trace through the RTM row of their parent entity, not through a per-field comment (recorded, not a gap).

Rows per entity: Bond 121 · PaymentLedgerEntry 56 · Goal 41 · AppPrefs 37 · BondMaster 13 · Alert 10 · UpdateState 11 · SyncState 5 · BondChangeHistory 6 · FeedbackOutboxEntry 2 · **AlertFeedState 0**.

- **AlertFeedState has no contract field** (ERD note: freebuff G1) — its 3 fields (`id`, `feed_cleared_through`, `updated_at`) are served only by the `/alerts/clear` watermark semantics. Contract gap → tracked in the pending list below.
- `FeedbackOutboxEntry` fields come from the inline `POST /feedback` body (`message`, `route`); the 202 carries no body (outbox semantics live in code).
- `BondChangeHistory` fields come from the inline `GET /bonds/{bondId}/history` items.

## 5. Coverage percentages (checklist 11.13)

| Metric | Done ÷ total | % |
| --- | --- | --- |
| Field home (every contract field mapped to an entity or a declared derived/envelope bucket) | 477 ÷ 477 | **100 %** |
| Entities with contract fields present | 10 ÷ 11 | **90.9 %** (AlertFeedState pending) |
| Requirements covered by the RTM | 250 ÷ 250 | **100 %** |
| Contract operations placed in the CRUD matrix | 44 ÷ 50 | **88 %** (6 excluded with reasons, §3) |
| Fields carrying their own RTM id in the comment | 225 ÷ 477 | 47.2 % (informational — not a gate) |
| Coverage files present (checklist 2.1) | 3 ÷ 8 | 37.5 % (B2 remainder) |

## 6. Pending list — the 9 open rulings (block Stage 3)

No ruling below is decided by this fix; each blocks Stage 3 (pure-conceptual split + logical schema). Owner: Developer. Due date: before Stage 3 start.

| # | ID | Question | Impact if wrong |
| --- | --- | --- | --- |
| 1 | Q-SYNC-1 | Two sync clocks (`prefs.autoFetchLastSyncedAt` vs `SyncState.lastFetched`) — one clock or two? | SyncState / AppPrefs columns merge or split |
| 2 | Q-DEL-1 | "Duplicate ACTIVE ISIN" — physical delete only, or an `is_active` flag? | Bond delete path + uniqueness rule (WL-D6) |
| 3 | Q-DER-1 | Derived Goal fields (`totalMonths`, `health`, `paceText`, `completedMonths`) — persist or recompute at read? | Goal entity size + write path |
| 4 | Q-ALERT-DEL-1 | Alerts when the bond is deleted — cascade, null-out, or retention-only? | Alert ↔ Bond delete rule |
| 5 | OP-2 | `RecentSearch` — add entity + contract field, or drop as device-local? | New entity or nothing |
| 6 | OP-3 | `systemInformation` — store on AppPrefs or derive at read? | AppPrefs column count |
| 7 | OP-4 | `LookupAppliedMarker` — persist or session-only? | `/watch/lookup/applied` write target |
| 8 | OP-5 | Idempotency replay store — DB entity or memory-only? | Possible 12th entity |
| 9 | OP-6 | Aux-spec entities (Payout / Liquidity / PV / TDS) — confirm exclusion (recommended) or schedule later? | Entity count stays 11 or grows |

Ruling format: each ruling is answered with `CONFIRMED` + why; the answer lands as a new decision item, never by editing the ERD in place.

## 7. Other parked items (not rulings)

- Drive backup/restore ops — deferred behind **SEC-P7**, dated ruling 2026-12-08 (FEAT-163 / IF-EXT-002).
- Domain Model drifts DRIFT-01..07 vs RTM/contract — contract wins (blocker B3).
- ERD checkpoint still in gitignored `.IDE_Plans/` — move to `design/db/erd/` + SVG export (blocker B2 remainder).

## 8. Re-run triggers (checklist 2.6)

Re-run this coverage set on: every new feature, every approved change request touching data, every Feature Spec version change, and every contract minor/major bump.
