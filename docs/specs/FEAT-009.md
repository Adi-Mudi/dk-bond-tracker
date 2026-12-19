# FEAT-009 ISIN lookup + Fetch

| | |
|---|---|
| Feature | FEAT-009 ISIN lookup + Fetch |
| Spec version | 0.3.1 |
| Status | Draft |
| Template | 1.0.0 |
| User story | As the owner, I want to type a bond's ISIN and tap Fetch, so that the add form fills with the bond's fetched facts without my typing them. |
| Page and design | Watchlist · `frontend/confirmed/watchlist/` · E9 Text input, W3 Multi-Broker Compare + Radio, E8 Buttons |
| Contract | `createBond` POST /bonds, `lookupIsin` GET /watch/lookup — `contracts/openapi.yaml` |
| Tables | `data_source` R, `issuer_company` CU, `bond_instrument` CU, `fetch_run` C, `source_snapshot` C, `instrument_change` C — `design/db/schema.sql` |
| Glossary terms | ISIN, Fetch, Data Source, Bond Instrument, Issuer Company, Fetch Run, Source Snapshot, Instrument Change |
| NFR | NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003, NFR-UX-006 |
| Security | SEC-01, SEC-03, SEC-05, SEC-09, SEC-12, SEC-14, SEC-15, SEC-16, SEC-18, SEC-20 |
| Interface | IR-001, IR-002, IR-003, IR-011 |
| Constraints | DC-001, DC-005, DC-010, DC-011, DC-014, DC-019, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude), checked section by section by the PM before review; AGY and OpenCode review |
| Outline approval | PROVISIONAL — Adi-Mudi (Developer), 2026-12-19; final signature at step 6.2 |
| Content hash | aa3fbbe9171d7867ccb03e238005fc36264a039917601ba9c302e977bdd937c7 |

## 1. Goal and non-goals

- **Problem:** The owner today copies each bond's issuer, type, listing status and maturity by hand from depository web pages, which takes minutes per bond and lets typing errors into the ledger.
- **Goal:** After the owner enters a valid 12-character ISIN and taps Fetch, the add form shows that bond's fetched facts from the public data sources, or a Not Found or Offline state with Retry, and the official bond facts among them cannot be edited.
- **Non-goals:**
  1. Saving the bond to the watchlist — FEAT-021 Source Note + Save + chips.
  2. Search by company name or other text — the Search page (FEAT-188 Search field with clear X + Cancel).
  3. The duplicate-ISIN banner — FEAT-011 Duplicate-ISIN error banner.
  4. Fetching on a schedule or at engine start — FEAT-238 Auto-fetch on the owner's setting (COMING SOON, DBC-12: manual fetch only).
  5. Browsing the depository list — FEAT-029 Browse NSDL Depository List (COMING SOON).
  6. Editing the official bond facts — they are read-only (DBC-28).
  7. Exporting or sharing anything (DC-011).

## 2. Acceptance criteria

### Terms used in the criteria

- **Valid ISIN:** the typed value, after spaces are removed and letters are turned to capitals, is 12 characters and matches `^[A-Z]{2}[A-Z0-9]{9}\d$` (contract `Isin`).
- **Fetch deadline:** 30 seconds from the tap (ADR-BE-0004 user fetch deadline).
- **Fetched facts:** what a lookup returns (contract `lookup.json`): Company, Rating, Agency, Issuer type, Listing status and Maturity date; Coupon, Face value, Payout cycle, Secured and Interest credit day when the source has them.
- **Official bond facts:** the fetched facts that come only from the depository and are read-only — Face value, Coupon, Payout cycle, Maturity date, Rating and Listing status (contract `createBond`, DBC-28). Company is a fetched identity field, not an official bond fact; the save request carries it.

### Functional requirements

- **FEAT-009.FR-001** When the owner taps Fetch with a valid ISIN, the app shall send one lookup and show the state "Checking" until the answer arrives (WL-C2, WL-C3).
- **FEAT-009.FR-002** When a source returns the bond, the app shall fill the fetched facts, mark each with the auto chip and show the ISIN as a locked chip (WL-C5, WL-C7).
- **FEAT-009.FR-003** If no source knows the ISIN, then the app shall show "Not Found" and leave the fetched facts empty (WL-C3).
- **FEAT-009.FR-004** If no source answers within the fetch deadline, then the app shall show "Offline", keep every fact already on the form and offer Retry (WL-C3, WL-X1).
- **FEAT-009.FR-005** If the typed value is not a valid ISIN, then the app shall send no lookup and shall show the field message (WL-C2).
- **FEAT-009.FR-006** While a source's wait time is running, the app shall show the wait message with the seconds left and send no lookup (SEC-18, DS-05).

### Acceptance criteria

1. **FEAT-009.AC-1 Found** (FR-001, FR-002) — Given the add form is open, the phone is online and a source knows INE601U07238, when the owner types " ine601u07238 " and taps Fetch, then within the fetch deadline the state reads "Found (NSDL/BSE)", the ISIN reads INE601U07238 in a locked chip, and each fetched fact the source returned shows with the auto chip.
2. **FEAT-009.AC-2 Not Found** (FR-003) — Given the phone is online and no source knows the valid ISIN INE000A00001, when the owner taps Fetch, then within the fetch deadline the state reads "Not Found", every fetched fact is empty and the ISIN field keeps INE000A00001 and stays editable.
3. **FEAT-009.AC-3 Offline** (FR-004) — Given the phone is in airplane mode and the form shows facts from an earlier Fetch, when the owner taps Fetch for a valid ISIN, then within the fetch deadline the state reads "Offline", the banner reads "Could not reach the depository. What you typed is kept." with a Retry button, and every fact shown before stays shown.
4. **FEAT-009.AC-4 Retry** (FR-004, FR-001) — Given the state is "Offline" and the source answers again, when the owner taps Retry, then exactly one lookup is sent and, within the fetch deadline, the state reads "Found (NSDL/BSE)" with the returned facts shown, or "Not Found".
5. **FEAT-009.AC-5 Not a valid ISIN** (FR-005) — Given the ISIN field holds "INE601U0723" (11 characters), when the owner taps Fetch, then no lookup is sent and the field shows "Enter the 12-character ISIN, for example INE601U07238."
6. **FEAT-009.AC-6 One lookup at a time** (FR-001) — Given the state reads "Checking", when the owner taps Fetch again, then no second lookup is sent and the state stays "Checking" until the first answer.
7. **FEAT-009.AC-7 Wait time** (FR-006) — Given the engine answered the last Fetch with 429 and Retry-After 45, when the owner looks at the form, then it reads "The depository asked us to wait. Try again in 45 seconds." and Fetch sends no lookup until the 45 seconds have passed.

### Cross-cutting criteria (security, accessibility, privacy, audit, performance)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-009.XC-1 | SEC-01 | Given any Fetch, when the facts appear, then they came from the engine's `lookupIsin` answer — the screen never reads `bonds.db` itself (checked by the import-boundary check). |
| FEAT-009.XC-2 | SEC-03, SEC-12 | Given hide amounts is on, when the facts show, then Face value is masked; given any state, when the owner takes a screenshot, then the capture is blocked. |
| FEAT-009.XC-3 | SEC-05, SEC-20 | Given a source answers a page of an unexpected shape or larger than its size cap, when the lookup runs, then nothing from that page is shown and the state reads "Offline" with the banner "Could not reach the depository. What you typed is kept." and Retry. |
| FEAT-009.XC-4 | SEC-09 | Given any failed lookup, when the banner shows, then its text holds no address, file path, stack trace or SQL. |
| FEAT-009.XC-5 | SEC-14 | Given a Fetch, when the engine calls a source, then the call is HTTPS with TLS 1.2 or newer; a plain-HTTP source address is refused. |
| FEAT-009.XC-6 | SEC-15 | Given a lookup request without the per-start nonce, when it reaches the engine, then the answer is 401 and no source is called. |
| FEAT-009.XC-7 | SEC-16 | Given the state "Found", when the owner tries to change an official bond fact (Face value, Coupon, Payout cycle, Maturity date, Rating, Listing status), then the field cannot be edited, and a save request that carries one of them is refused with 400 (contract `createBond`, additionalProperties false). |
| FEAT-009.XC-8 | SEC-18 | Given a lookup request whose `isin` breaks the contract pattern (the app check bypassed), when it reaches the engine, then the answer is 400 and no source is called. |
| FEAT-009.XC-9 | NFR-UX-006, IR-011 | Given TalkBack is on, when the state changes, then TalkBack reads the new state text once; the ISIN field is read as "ISIN, text field" and Fetch as "Fetch, button"; focus moves ISIN field → Fetch → state → first fact. |
| FEAT-009.XC-10 | NFR-UX-001, NFR-UX-002, NFR-UX-003 | Given the form, when measured, then Fetch and Retry are at least 48 × 48 dp, every state text meets WCAG 2.2 AA contrast, and at 200 % text no label is cut off or overlaps. |
| FEAT-009.XC-11 | NFR-UX-006 (keyboard, motion) | Given a hardware keyboard, when the owner presses Tab, then focus reaches the ISIN field, Fetch and Retry in that order and Enter presses the focused button; given Android "Remove animations" is on, when the state reads "Checking", then its indicator does not move. |
| FEAT-009.XC-12 | privacy | none — the lookup handles no personal data (no PII in §11); it asks for no consent and keeps nothing to delete. |
| FEAT-009.XC-13 | audit (NFR-OBS-003) | Given any lookup, when it ends, then the engine writes one `request_summary` line (operationId, status, code, durationMs) and one `outbound_call` line per source call, none holding the ISIN (query values are scrubbed, NFR-OBS-003); no analytics event exists (ADR-OBS-0001). |
| FEAT-009.XC-14 | performance (NFR-PERF-003) | Given any Fetch, when it is measured, then every answer — Found, Not Found or Offline — arrives within the 30-second fetch deadline, in 100 % of runs. |

### Criteria that do not apply

- **Copy and localisation:** the app is English only (Test Plan §9.5); there is no right-to-left layout. The texts above are the exact English copy.
- **Defaults:** the ISIN field is empty and no state is shown when the form opens.
- **Lists:** none — the feature shows no list.
- **Notifications:** none — a lookup raises no alert and sends no e-mail.
- **Destructive actions:** none — a lookup deletes and overwrites nothing; it stores nothing (contract `lookupIsin`: nothing is saved by this call).
- **Event-driven system behaviour:** written in EARS as FR-001 to FR-006 above.

## 3. Edge cases

Each scene is testable; its mark is **Blocker** (must pass before release), **Accepted risk** (known, owner named) or **Not applicable** (with the reason).

| # | Kind | Scene | Expected | Mark |
|---|---|---|---|---|
| 1 | Empty | The form opens with an empty ISIN field and the owner taps Fetch. | No lookup is sent; the field shows "Enter the 12-character ISIN, for example INE601U07238." | Blocker |
| 2 | Duplicate | The owner fetches INE601U07238, which is already on the watchlist under the same broker. | The answer carries the duplicate flag; the duplicate banner is FEAT-011's job — this feature still shows the facts. | Blocker |
| 3 | Permission | A request reaches the engine without the per-start nonce. | 401; no source is called (XC-6). There is no other role. | Blocker |
| 4 | Outside-call failure | The source answers 502 three times in a row within one Fetch. | State "Offline" with the AC-3 banner within the fetch deadline. | Blocker |
| 5 | Concurrency | The owner double-taps Fetch within 200 ms. | One lookup is sent (AC-6). | Blocker |
| 6 | Boundary values | The owner types 11, 12 and 13 characters. | 11 and 13: the AC-5 field message, no lookup; 12 valid: lookup sent. | Blocker |
| 7 | Malformed data | The source answers a page without the expected fields. | Nothing from it is shown; state "Offline" (XC-3). | Blocker |
| 8 | Timing and interruption | The owner leaves the form while the state reads "Checking". | The lookup ends at the deadline; nothing is stored (the lookup saves nothing); on return the form shows what was typed. | Blocker |
| 9 | Special characters | The owner pastes "INE601U07238 " with a trailing space, or "ine601u07238", or an emoji. | Spaces removed and capitals applied; the emoji makes the value invalid and shows the AC-5 message. | Blocker |
| 10 | Three kinds of empty | The source returns the bond with Rating null, Agency absent and Coupon an empty string. | Each of those facts shows "—" without the auto chip; the other facts show with it. | Blocker |
| 11 | Time | The source's maturity date is 29 Feb 2028, and a Fetch runs at 23:59:59 IST. | The date shows "29 Feb 2028" (DD Mon YYYY, WL-X4); the time of day changes nothing. | Blocker |
| 12 | Must-not rules | — | The app must not retry a 400 or 401; must not send a second lookup while "Checking"; must not fetch at engine start (DBC-12); must not let the owner edit an official bond fact (DBC-28). | Blocker |
| 13 | Blockers versus accepted risks | A source changes its page layout. | The lookup fails as malformed (row 7) until the gateway is updated. | Accepted risk — owner: the Developer; a changed layout is not retried (integration-detail S8-L2-3.11) and the gateway is fixed in a new release |
| 14 | State check | Each of: before Fetch, "Checking", "Found", "Not Found", "Offline", wait time. | Each state has its text from §2 and its Fetch button state: enabled, disabled, enabled, enabled, enabled with Retry, disabled until the wait ends. | Blocker |
| 15 | Network loss mid-action | The network drops after the request left the phone and before the answer. | Nothing was stored, so a retry is safe and creates no duplicate; on reconnect the owner taps Retry (AC-4). | Blocker |
| 16 | Scale limits | The owner fetches 30 different ISINs within one minute. | The source token bucket (30 calls per minute, DS-05) holds the 31st; the wait message of AC-7 shows. | Blocker |
| 17 | Role change mid-session | — | Not applicable — one owner, one role, no role can change. | Not applicable |
| 18 | Partial success | NSDL answers and BSE times out within one Fetch. | The state reads "Found (NSDL/BSE)"; the facts NSDL returned show with the auto chip and the facts only BSE would have given show "—". | Blocker |
| 19 | Combined conditions | Airplane mode is switched on while "Checking" for an ISIN that is also a duplicate. | State "Offline" with the AC-3 banner; no duplicate banner (the answer never came); nothing stored. | Blocker |
| 20 | Error copy | — | The exact texts are in §2: AC-3 banner, AC-5 field message, AC-7 wait message. | Blocker |
| 21 | Offline and sync conflict | The owner fetches while offline. | Nothing is queued — the lookup is online only (feature inventory "Offline"); the AC-3 state shows. | Blocker |
| 22 | App lifecycle | The phone rotates, or the app goes to the background, while "Checking"; or Android stops the app. | Rotation and background: the typed ISIN and the shown facts stay; process death: the typed ISIN is lost with the form, nothing was stored. | Blocker |
| 23 | Rate limit reached | The engine answers 429 with Retry-After 45. | AC-7. | Blocker |
| 24 | Edit conflict | — | Not applicable — the lookup edits no record. | Not applicable |
| 25 | Other user's data | — | Not applicable — one owner on one phone; there is no other user's record to ask for. | Not applicable |
| 26 | Deep link into the feature | — | Not applicable — the app has no deep link into the add form (security design: no deep links except the OAuth return path). | Not applicable |
| 27 | Old app version | — | Not applicable — app and engine ship together in one APK (contract EX-8), so an old app never meets a new engine. | Not applicable |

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
  3. 0.3.0 · 2026-12-19 · pass 2 started after the outline approval: §2 acceptance criteria (6 FR, 7 AC, 14 cross-cutting) and §3 edge cases (27 kinds).
  4. 0.3.1 · 2026-12-19 · audit round 1: fetched facts and official bond facts told apart (Company is saved, DBC-28 facts are refused); state labels as the locked board ("Checking", "Found (NSDL/BSE)"); outbound_call log scrubbing; IR-011 in the header; the same wording fix in the user story and §1, outline re-approved PROVISIONAL the same day.
