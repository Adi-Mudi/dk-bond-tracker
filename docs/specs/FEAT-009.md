# FEAT-009 ISIN lookup + Fetch

| | |
|---|---|
| Feature | FEAT-009 ISIN lookup + Fetch |
| Spec version | 0.2.0 |
| Status | Draft |
| Template | 1.0.0 |
| User story | As the owner, I want to type a bond's ISIN and tap Fetch, so that the add form fills with the bond's official facts without my typing them. |
| Page and design | Watchlist · `frontend/confirmed/watchlist/` · E9 Text input, W3 Multi-Broker Compare + Radio, E8 Buttons |
| Contract | `createBond` POST /bonds, `lookupIsin` GET /watch/lookup — `contracts/openapi.yaml` |
| Tables | `data_source` R, `issuer_company` CU, `bond_instrument` CU, `fetch_run` C, `source_snapshot` C, `instrument_change` C — `design/db/schema.sql` |
| Glossary terms | ISIN, Fetch, Data Source, Bond Instrument, Issuer Company, Fetch Run, Source Snapshot, Instrument Change |
| NFR | NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003, NFR-UX-006 |
| Security | SEC-01, SEC-03, SEC-05, SEC-09, SEC-12, SEC-14, SEC-15, SEC-16, SEC-18, SEC-20 |
| Interface | IR-001, IR-002, IR-003 |
| Constraints | DC-001, DC-005, DC-010, DC-011, DC-014, DC-019, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude), checked section by section by the PM before review; AGY and OpenCode review |
| Outline approval | PROVISIONAL — Adi-Mudi (Developer), 2026-12-19; final signature at step 6.2 |
| Content hash | 42edd835a041a1477fa845c0ff1c98beb64f3df3d65c8ea8fce89ca44d9a5cad |

## 1. Goal and non-goals

- **Problem:** The owner today copies each bond's issuer, type, listing status and maturity by hand from depository web pages, which takes minutes per bond and lets typing errors into the ledger.
- **Goal:** After the owner enters a valid 12-character ISIN and taps Fetch, the add form shows that bond's official facts from the public data sources, or a Not Found or Offline state with Retry, and the fetched facts cannot be edited.
- **Non-goals:**
  1. Saving the bond to the watchlist — FEAT-021 Source Note + Save + chips.
  2. Search by company name or other text — the Search page (FEAT-188 Search field with clear X + Cancel).
  3. The duplicate-ISIN banner — FEAT-011 Duplicate-ISIN error banner.
  4. Fetching on a schedule or at engine start — FEAT-238 Auto-fetch on the owner's setting (COMING SOON, DBC-12: manual fetch only).
  5. Browsing the depository list — FEAT-029 Browse NSDL Depository List (COMING SOON).
  6. Editing the fetched official facts — they are read-only (DBC-28).
  7. Exporting or sharing anything (DC-011).

## 2. Acceptance criteria

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 3. Edge cases

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 4. Business rules and dependencies

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 5. Paths

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 6. Flow edges

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 7. Roles and data

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 8. Test cases

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 9. Open questions, assumptions and decisions

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 10. Review record

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 11. Four-layer outline

- **Front end:** page Watchlist, locked board `frontend/confirmed/watchlist/`; components E9 Text input, W3 Multi-Broker Compare + Radio, E8 Buttons; states — E9: default · focused · filled · invalid · disabled; edge: long text truncates; W3: default · loading (if async) · empty · error+retry; edge: long text wrap, missing value; E8: default · pressed · focused · disabled; edge: long label ellipsis, missing value.
- **Contract:** `createBond` POST /bonds, request: Idempotency-Key (header, required); body {isin*, company, name, amount, watchState*, expectedYieldPercent, qty, broker, sourceNote} → 201, 400, 401, 409, 413, 415, 422, 500; `lookupIsin` GET /watch/lookup, request: isin (query, required) → 200, 400, 401, 429, 500, 502 (* = required) — linked, never copied: `contracts/openapi.yaml`.
- **Database:** `data_source` R, `issuer_company` CU, `bond_instrument` CU, `fetch_run` C, `source_snapshot` C, `instrument_change` C; all existing tables of the locked schema (`design/db/schema.sql`); migration: no.
- **Back end:** controller → service `watchlist_service` → repository; each write is one transaction (NFR-CAP-002); authorization: the nonce guard (SEC-15) before routing, then the service rules. Outside call: Source gateways.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.csv`).
- **Security:** SEC-01, SEC-03, SEC-05, SEC-09, SEC-12, SEC-14, SEC-15, SEC-16, SEC-18, SEC-20.
- **Non-functional:** NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003, NFR-UX-006; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-010, DC-011, DC-014, DC-019, DC-023.
- **Domain entities:** Data Source, Issuer Company, Bond Instrument, Fetch Run, Source Snapshot, Instrument Change.
- **Observability:** `request_summary` per operation; the outbound-call events of the gateway (`design/backend/errors-logs/errors-detail.json` event catalog); no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.

## 12. Impact and launch

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 13. Approval and version history

- **Outline approval (pass 1):** header, §1 and §11 approved PROVISIONAL on 2026-12-19 for the Developer (product owner and tech lead), recorded by the PM (Claude) under the Developer's delegation; final signature at step 6.2.
- **Approval of the whole spec:** pending — after pass 2 and its review (§10).
- **Version history:**
  1. 0.1.0 · 2026-12-19 · scaffold from the locked sources (gen_feature_spec.py 1.0.0).
  2. 0.2.0 · 2026-12-19 · pass 1 written (user story, §1) and the outline approved PROVISIONAL — the pilot spec of template 1.0.0.
