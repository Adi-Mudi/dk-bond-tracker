# Database Inputs — Path B Receipt (v1.0)

- Path: **B — with requirements** · Recorded: **2026-12-09** · Branch: `db-design-scratch`
- Trigger (checklist 1.2): requirements phase already ran (global PRD + RTM) · contract-bound work that forbids schema guessing (OpenAPI v0.2.9) · canonical 5-stage sequence in force.
- Working model file location (12.5): `.IDE_Plans/db_stage2_erd/checkpoint_20261209_stage2_erd.json` → target home `design/db/erd/` (move pending, blocker B2).

## 1. Input artifact register (2.15 — version, date, location)

| # | Artifact | Version | Date | Path |
| --- | --- | --- | --- | --- |
| A1 | Global RTM (250 requirements, 250 test bindings, 0 uncovered) | v1.1 (draft) | 2026-11-30 | `docs/requirements/dk_bond_tracker_global_rtm_20261130.json` |
| A2 | Global PRD & Requirements (250 requirements, 271 acceptance criteria, 18 PRD items) | v1.1 (draft) | 2026-11-30 (base; changelog through 2026-12-01) | `docs/requirements/dk_bond_tracker_global_prd_20261130.json` |
| A3 | Layer-1 contract — OpenAPI 3.1 (50 operations / 41 paths / 14 schemas) | v0.2.9 | 2026-12-08 | `contracts/openapi.yaml` + `contracts/schemas/*.json` |
| A4 | Conceptual ERD checkpoint (11 entities / 5 relations / 22 enums, sha `dba2002faf5fad96`) | Stage-2 | 2026-12-09 | `.IDE_Plans/db_stage2_erd/checkpoint_20261209_stage2_erd.json` |

Register notes: A1/A2 sit at `draft` under the developer's ONGOING requirements ruling; A4 is gitignored in `.IDE_Plans/` and must be re-homed to `design/db/erd/`. Domain Model drifts DRIFT-01..07 vs A1/A3 are open (blocker B3 — contract wins).

## 2. Four stakeholder roles (2.22 — name or explicit n/a)

| Role | Name | Source |
| --- | --- | --- |
| Business | Developer (product owner) | `contracts/openapi.yaml` `info.contact` |
| Engineering | PM (design) + Developer (approvals) | `contracts/openapi.yaml` `info.contact.x-role` |
| Analytics | n/a — single-user on-device app; no analytics consumer recorded | Path B 2.22 (reason recorded) |
| Compliance | n/a — no PHI/PCI/GDPR class recorded; PII = `email_address` only, classification still open (blocker B5) | Path B 2.4 / 10.x |

## 3. Top-10 queries the model must answer (6.1 — all from openapi list ops)

Cursor + limit pagination on every list op; ingest path = write ops that populate the rows.

| # | Query | Operation | Ingest path (writes) |
| --- | --- | --- | --- |
| 1 | Watchlist / holdings list, sorted + filtered | `GET /bonds` (`getBonds`) | `createBond`, `moveBond`, `deleteWatchBond`, `refreshWatchlist` |
| 2 | Dashboard summary (totals, badges, next payout) | `GET /` (`getDashboard`) | derived from all entity writes |
| 3 | One holding: detail, facts, receipts | `GET /bonds/{bondId}/detail` (`getBondDetail`) | `createBond`, `updateBond`, `refreshBondFacts`, `createPayment` |
| 4 | Payment ledger for one bond, by month | `GET /bonds/{bondId}/payments` (`getPayments`) | `createPayment`, `updatePayment`, `refreshWatchlist` (schedule rows) |
| 5 | Cashflow matrix across all held bonds | `GET /portfolio/cashflow` (`getCashflowMatrix`) | `createPayment`, `updatePayment`, `moveBond` |
| 6 | Goals list with health + pace | `GET /goals` (`getGoals`) | `createGoal`, `updateGoal`, `archiveGoal` |
| 7 | Alerts feed, unread first | `GET /alerts` (`getAlerts`) | `refreshWatchlist`, `refreshBondFacts`, `triggerSync`, `dismissAlert`, `markAllAlertsRead`, `clearAlerts` |
| 8 | Multi-entity search + exact-ISIN direct fetch | `GET /search` (`searchEntities`) | reads every entity write path |
| 9 | Issuer/instrument facts browse | `GET /facts` (`browseFacts`) | `refreshWatchlist`, `refreshBondFacts` (BondMaster) |
| 10 | Change history of one bond position | `GET /bonds/{bondId}/history` (`getBondHistory`) | `updateBond`, `moveBond`, `setListingStatus`, `createPayment`, `updatePayment` (append-only) |

## 4. Backup RPO / RTO placeholder (7.4)

| Item | Target | Status |
| --- | --- | --- |
| RPO (max data loss) | `<to be set>` | **PENDING — Drive backup/restore held behind SEC-P7** (dated ruling 2026-12-08, FEAT-163 / IF-EXT-002: Drive is the ONLY backup path) |
| RTO (recover within) | `<to be set>` | **PENDING — same SEC-P7 hold**; interim reality: on-device SQLite only, restore lands when the encryption spec is signed |
| Interim signal | `AppPrefs.snapshotStatus` + `lastBackupAt` | readable on `GET /prefs` today; no automated snapshot yet |

## 5. Output line (12.1)

> Database inputs — path: B, entities 11, top queries 10, scale single-user on-device SQLite, compliance none recorded (PII = email_address, classification pending) — recorded and sourced.

## 6. Owner sign-off (12.4 / 12.8)

- Prepared: 2026-12-09 — OpenCode lane, fix task B2c (coverage registers + this receipt).
- **Owner sign-off: Developer — date: ____________** (signature baselines `design/db/inputs` v1.0; after this, Select/Conceptual consume it and any change = new version).

## 7. Still open on this receipt (owner + due date required before Select)

| Item | Owner | Due |
| --- | --- | --- |
| 9 open rulings (Q-SYNC-1, Q-DEL-1, Q-DER-1, Q-ALERT-DEL-1, OP-2..OP-6) | Developer | before Stage 3 |
| Workload class + latency/throughput targets (2.19 / 6.3) | PM → Developer | before Stage 3 |
| Retention per data class + legal basis (3.4 / 7.2) | Developer | before Stage 3 |
| PII classification of `email_address` (blocker B5) | Developer | before Stage 3 |
| Domain Model drift reconciliation DRIFT-01..07 (blocker B3) | PM | before Stage 3 |
| ERD re-home to `design/db/erd/` + SVG export (blocker B2) | PM | before Stage 3 |
