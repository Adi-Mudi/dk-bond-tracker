# FEAT-009 ISIN lookup + Fetch

| | |
|---|---|
| Feature | FEAT-009 ISIN lookup + Fetch |
| Spec version | 0.62.0 |
| Status | Approved |
| Template | 1.0.0 |
| User story | As the owner, I want to type a bond's ISIN and tap Fetch, so that the add form fills with the bond's fetched facts without my typing them. |
| Page and design | Watchlist · `design/frontend/stitch/confirmed/watchlist/` · E9 Text input, W3 Multi-Broker Compare + Radio, E8 Buttons |
| Contract | `createBond` POST /bonds, `lookupIsin` GET /watch/lookup — `contracts/openapi.yaml` |
| Tables | `data_source` R, `issuer_company` CU, `bond_instrument` CU, `instrument_rating` CU, `fetch_run` C, `source_snapshot` C, `instrument_change` C — `design/db/schema.sql` |
| Glossary terms | ISIN, Fetch, Data Source, Bond Instrument, Issuer Company, Fetch Run, Source Snapshot, Instrument Change |
| NFR | NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003 |
| Security | SEC-01, SEC-03, SEC-05, SEC-09, SEC-12, SEC-14, SEC-15, SEC-16, SEC-18, SEC-20 |
| Interface | IR-001, IR-002, IR-003 |
| Constraints | DC-001, DC-005, DC-010, DC-011, DC-014, DC-019, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude), checked section by section by the PM before review; AGY and OpenCode review; Kimi and AGY from 2026-12-22 |
| Outline approval | PROVISIONAL — Adi-Mudi (Developer), 2026-12-19; final signature at step 6.2 |
| Reviewer | AGY and OpenCode (independent auditors, not the author) — feature-spec audits 2026-12-19; Kimi and AGY from version 0.11.0; the Developer signs at step 6.2 |
| Content hash | 978cfcc15d8585dfa406c4a5422a4bbe05385397b9235c7dc336aae3b9e3e483 |

## 1. Goal and non-goals

- **Problem:** The owner today copies each bond's issuer, type, listing status and maturity by hand from depository web pages, which takes minutes per bond and lets typing errors into the ledger.
- **Goal:** After the owner enters a valid 12-character ISIN and taps Fetch, the add form shows that bond's fetched facts from the public data sources, or a Not Found state or a failed state with Try again, and the official bond facts among them cannot be edited.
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

- **Valid ISIN:** the typed value, after spaces and dashes are removed and letters are turned to capitals, is 12 characters, starts with IN and an issuer type (A to G, K, N, S, Y or a number; after E a number follows), matches `^[A-Z]{2}[A-Z0-9]{9}\d$` (contract `Isin`) and ends with its ISO 6166 check digit (DC-019; the Developer's ruling FE-D-14). The engine checks the contract pattern only.
- **Doubtful ISIN:** a value with the form of a valid ISIN whose check digit does not fit. The app cannot know that it is wrong: only the bond websites know. The app warns and Fetch works (FR-024).
- **Fetch deadline:** 30 seconds from the tap, for every Fetch (ADR-BE-0004 user fetch deadline).
- **Fetched facts:** what a lookup returns (contract `lookup.json`): Company, Rating, Agency, Issuer type, Listing status and Maturity date; Coupon, Face value, Payout cycle, Secured, Interest credit day, the next interest date and the mark "Unrated" when the source has them.
- **Official bond facts:** the fetched facts that come only from the depository and are read-only — Face value, Coupon, Payout cycle, Maturity date, Rating and Listing status (contract `createBond`, DBC-28). Company is a fetched identity field, not an official bond fact; the save request carries it.

### Functional requirements

Each requirement is one behaviour, numbered inside this spec, and realised by the acceptance criteria named in its row. Type: all are functional; the numbers they depend on live in the NFR, security, interface and constraint documents named in the header.

| FR | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-009.FR-001 | When the owner taps Fetch with a valid or a doubtful ISIN, the app shall send one lookup and show the state "Checking" until the answer arrives. | Must | WL-C2, WL-C3 | no | the owner starts every lookup by hand (DBC-12) | Draft | test | AC-1, AC-6 |
| FEAT-009.FR-002 | When a source returns the bond, the app shall show each fetched fact in its own box. | Must | WL-C5, WL-C7 | no | the owner types no fact that a source has | Draft | test | AC-1, AC-4 |
| FEAT-009.FR-003 | If no source knows the ISIN, then the app shall show "Not Found" and leave the fetched facts empty. | Must | WL-C3 | no | the owner learns at once that the ISIN is unknown | Draft | test | AC-2 |
| FEAT-009.FR-004 | If a lookup fails, then the app shall name the cause ("Offline", "No answer" or "App error") with a message of one sentence or two, and offer Try again or, for "No answer", a Fetch button that counts down. | Must | WL-C3, WL-X1 | no | a dead network never leaves the owner without a next step | Draft | test | AC-3, AC-4, XC-23, XC-44 |
| FEAT-009.FR-005 | If the typed value does not have the form of an ISIN, then the app shall send no lookup and shall show the field message. | Must | WL-C2 | no | a value that cannot be an ISIN never costs a source call | Draft | test | AC-5 |
| FEAT-009.FR-006 | While a source's wait time is running, the app shall show the wait message with the seconds left, and the same seconds in the Fetch button. | Should | SEC-18, DS-05 | yes — from SEC-18 and DS-05 | the app respects each source's limits | Draft | test | AC-7, XC-44 |
| FEAT-009.FR-007 | If the engine answers 401 after a restart, then the app shall read the new nonce from the start channel and send the lookup exactly once more. | Must | contract `authRequired` client action | yes — from the contract (SEC-15) | an engine restart is invisible to the owner | Draft | test | AC-8 |
| FEAT-009.FR-008 | When a source returns the bond, the app shall show its ISIN once, in the ISIN field. | Must | WL-C5, the Developer, 2026-12-25 (FE-S-38) | no | the owner sees which bond the facts belong to | Draft | test | AC-1 |
| FEAT-009.FR-009 | If a lookup fails, then the app shall keep every fact the form showed before it. | Must | WL-X1 | no | a failed retry never wipes what the owner already has | Draft | test | AC-3 |
| FEAT-009.FR-010 | While a source's wait time is running, the app shall send no lookup. | Should | SEC-18, DS-05 | yes — from SEC-18 and DS-05 | a source that asked for a pause gets no call | Draft | test | AC-7 |
| FEAT-009.FR-011 | When the owner taps the cross in the ISIN field, the app shall empty the ISIN and every fetched fact and send no lookup. | Should | the Developer, Stop 1, 2026-12-24 (FE-S-25) | no | the owner can change their mind and start again | Draft | test | AC-2, XC-16 |
| FEAT-009.FR-012 | While the owner types in the ISIN field, the app shall turn small letters into capitals. | Must | the Developer, Stop 1, 2026-12-24 (FE-S-26) | no | an ISIN has only capitals and digits (ISO 6166) | Draft | test | AC-1, XC-17 |
| FEAT-009.FR-013 | If a typed ISIN has a wrong check digit or is not found, then the app shall show the likely right ISINs, at most four, each with the reason. | Must | the Developer, Stop 1, 2026-12-24 (FE-S-28, FE-S-30) | no | the owner cannot see the difference of I and 1 or O and 0 | Draft | test | AC-5, XC-18 |
| FEAT-009.FR-014 | While the owner types, the app shall mark the first character that breaks a fixed rule of an Indian ISIN, name the rule and show the number of typed characters out of 12. | Must | the Developer, Stop 1, 2026-12-24 (FE-S-29) | no | the owner finds a mistake at once and not after 12 characters | Draft | test | AC-5, XC-19 |
| FEAT-009.FR-015 | When the owner changes the ISIN after Fetch, the app shall remove the state text and the fetched facts of the earlier ISIN. | Must | audit E17 (AGY 3), 2026-12-24; the Developer, 2026-12-25 (FE-S-38) | no | the facts of one bond beside the ISIN of another mislead the owner | Draft | test | AC-2, XC-20, XC-23 |
| FEAT-009.FR-016 | While the owner types a company ISIN, the app shall show the company name at the 7th character. | Must | the Developer, Stop 1, 2026-12-24 (FE-S-30) | no | the owner sees at once that the ISIN belongs to another company | Draft | test | AC-1, XC-21 |
| FEAT-009.FR-017 | If the company code or the security type of a typed ISIN is not in the list of the app, then the app shall show a warning and keep Fetch open. | Must | the Developer, Stop 1, 2026-12-24 (FE-S-30) | no | a new company is not in the list yet, so the list warns and never refuses | Draft | test | AC-1, XC-21 |
| FEAT-009.FR-018 | If a pasted text holds exactly one valid ISIN, then the app shall offer that ISIN. | Should | audit E18 (Kimi 2, AGY 4), 2026-12-24 (FE-S-30) | no | the owner copies a whole line from a statement | Draft | test | AC-5, XC-18 |
| FEAT-009.FR-019 | While the owner types a company ISIN from the 7th to the 11th character, the app shall list the bonds of that company that fit the typed characters and have not matured. | Should | the Developer, 2026-12-24 (FE-S-31) | no | the owner picks the bond and does not type 12 characters | Draft | test | AC-1, XC-22 |
| FEAT-009.FR-020 | When the owner presses long on a fetched fact, the app shall offer to copy it. | Could | audit E19 and the Developer, 2026-12-24 (FE-S-32) | no | the owner needs the company name or the ISIN in another app | Draft | test | AC-1, XC-26 |
| FEAT-009.FR-021 | When fetched facts show a risk sign, the app shall mark it with a colour, a sign and words, and shall list the risk signs under "Found". | Must | the Developer, 2026-12-24 (FE-S-33) | no | the owner sees a dangerous bond before buying it | Draft | test | AC-1, XC-31 |
| FEAT-009.FR-022 | When the bond pays interest in a cycle, the app shall show the next interest date and shall say when the date is estimated. | Should | the Developer, 2026-12-24 (FE-S-33) | no | the owner plans with the date and knows how sure it is | Draft | test | AC-1, XC-32 |
| FEAT-009.FR-023 | The app shall show the messages of XC-33 with exactly those words. | Must | the Developer, 2026-12-24 (FE-S-34) | no | the owner reads the same clear words every time | Draft | test | AC-5, XC-33 |
| FEAT-009.FR-024 | When the owner taps Fetch with a doubtful ISIN, the app shall send the lookup. | Must | the Developer, 2026-12-24 (FE-S-35) | no | the ISIN can be right although the check of the app says no | Draft | test | AC-5, XC-34 |
| FEAT-009.FR-025 | When no website tells the rating of a found company bond, the app shall mark Rating and Rating Agency as not known and ask for another Fetch. | Must | the Developer, 2026-12-25 (FE-S-37) | no | a bond without a known rating does not look safe | Draft | test | AC-1, XC-36 |
| FEAT-009.FR-026 | When rating agencies give one bond different ratings, the app shall show the ratings of the agencies in one box. | Must | the Developer, 2026-12-25 (FE-S-39; FE-D-30) | no | the owner sees a weaker rating that the Rating box does not show | Draft | test | AC-1, XC-41 |

Status moves Draft → Implemented → Partial → Verified only when the mapped test cases pass on a named build (§8 Results, traceability matrix). An edited requirement raises the spec version and marks its cases "reassess"; a split or merged requirement gets new numbers and the old ones are retired, never reused.

**Product requirements** (PRD 1.5.2, RTM 1.5.1) of the functions added after Stop 1: FR-011 WL-C15 · FR-012 WL-C16 · FR-014 WL-C17 · FR-013 and FR-018 WL-C18 · FR-016 and FR-017 WL-C19 · FR-019 WL-C20 · FR-015 WL-C21 · FR-024 WL-C22 · FR-020 WL-C23 · FR-021 WL-C24 · FR-025 WL-C25 · FR-026 WL-C26 · FR-022 WL-C27 · FR-004 and FR-023 WL-C28 · XC-15 and XC-38 to XC-40 DS-07 · XC-24 AF-A6 and AF-A7 · XC-27 AF-A6 and WL-C20 · XC-28 WL-A2 · XC-29 WL-C5 · XC-30 AF-A1 and AF-A13 and NFR-UX-004 · XC-35 IR-002 · XC-37 SEC-14 · XC-42 WL-C29 · XC-43 NFR-REL-005.

### Acceptance criteria

1. **FEAT-009.AC-1 Found** (FR-001, FR-002, FR-008, FR-012, FR-016, FR-017, FR-019, FR-020, FR-021, FR-022, FR-025) — Given the add form is open, the phone is online and a source knows INE002Z08143, when the owner types " ine002z08143 " and taps Fetch, then within the fetch deadline (1) the state reads "Found", (2) the ISIN field reads INE002Z08143, and (3) each fetched fact the source returned shows in its own box. Data: R D-lookup.state; R the fetched facts of `lookup.json` (stored by FEAT-237); rule B10.
2. **FEAT-009.AC-2 Not Found** (FR-003, FR-011, FR-015) — Given the phone is online and no source knows the valid ISIN INE000A00006, when the owner taps Fetch, then within the fetch deadline (1) the state reads "Not Found" with "No bond website knows this ISIN. Check each letter and number." under it, (2) every fetched fact is empty, and (3) the ISIN field keeps INE000A00006 and stays editable. Data: R D-lookup.state; no rule applies (read only).
3. **FEAT-009.AC-3 Offline** (FR-004, FR-009) — Given the phone is in airplane mode and the form shows facts from an earlier Fetch, when the owner taps Fetch for a valid ISIN, then within the fetch deadline (1) the state reads "Offline", (2) the banner reads "No internet. Turn on Wi-Fi or mobile data." with a Try again button, (3) every fact shown before stays shown, and (4) no lookup is sent to the engine. Data: R D-lookup.state, R D-lookup.staleData; no rule applies (read only).
4. **FEAT-009.AC-4 Try again** (FR-004, FR-002) — Given the state is "Offline" or "App error", or "No answer" after its countdown, and the source answers again, when the owner taps Try again, or Fetch after "No answer", then (1) the app sends exactly one lookup, and (2) within the fetch deadline the state reads "Found" with the returned facts shown, or "Not Found". Data: R D-lookup.state; R the fetched facts of `lookup.json` (stored by FEAT-237); rule B10.
5. **FEAT-009.AC-5 Not the form of an ISIN** (FR-005, FR-013, FR-014, FR-018, FR-023, FR-024) — Given the ISIN field holds "INE601U0723" (11 characters), when the owner taps Fetch, then (1) the app sends no lookup, (2) the field shows "The ISIN is not complete. Enter all 12 characters.", and (3) the cursor stands in the ISIN field. Data: none — the app check stops the request.
6. **FEAT-009.AC-6 One lookup at a time** (FR-001) — Given the state reads "Checking", when the owner taps Fetch again, then (1) the app sends no second lookup, and (2) the state reads "Checking" until the first answer arrives. Data: none — no second request.
7. **FEAT-009.AC-7 Wait time** (FR-006, FR-010) — Given the engine answered the last Fetch with 429 and Retry-After 45, when the owner taps Fetch within those 45 seconds, then (1) the form reads "A bond website asked us to wait. Try again in 45 seconds." and the Fetch button shows the same number in a ring (XC-44), and (2) the app sends the next lookup only on a tap after the 45 seconds. Data: none — the Retry-After header.
8. **FEAT-009.AC-8 Engine restarted** (FR-007) — Given the engine restarted since the app's last request and the phone is online, when the owner taps Fetch for INE002Z08143, then (1) the app reads the new nonce from the start channel and sends the lookup exactly once more, and (2) within the fetch deadline the state reads "Found" with the returned facts shown. Data: none — the nonce lives only in memory.

### Cross-cutting criteria (security, accessibility, privacy, audit, performance)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-009.XC-1 | SEC-01 | Given any Fetch, when the facts appear, then (1) they are the values of the engine's `lookupIsin` answer, and (2) the import-boundary check finds no screen code that opens `bonds.db`. |
| FEAT-009.XC-2 | SEC-03, SEC-12 | Given the state reads "Found", when the owner turns hide amounts on and off and then opens the recent-apps view, then (1) Face value and Coupon stay readable, because they are public facts of the bond and not the owner's money, and (2) on Android 13 and newer the preview of the app is hidden. |
| FEAT-009.XC-3 | SEC-05, SEC-20 | Given a source answers a page of an unexpected shape or larger than its size cap, when the lookup runs, then (1) the state reads "No answer", (2) the banner reads "Bond websites down. Tap Fetch again in {n} seconds." and Fetch counts 60 seconds down (XC-44), and (3) the form shows only the facts it showed before the Fetch. |
| FEAT-009.XC-4 | SEC-09 | Given any failed lookup, when a message shows, then (1) its text is exactly one of the messages of §2: the three failure messages (XC-23), the field message, the "does not fit" message, a message of the live check (XC-19) or the wait message. |
| FEAT-009.XC-5 | SEC-14 | Given a Fetch, when the engine calls a source, then (1) the call uses HTTPS with TLS 1.2 or newer, and (2) a source address that starts with http:// gets the refusal of the outbound allow-list. |
| FEAT-009.XC-6 | SEC-15 | Given a lookup request without the per-start nonce, when it reaches the engine, then (1) the answer is 401, and (2) the engine log shows `auth_failed` and no `outbound_call` line for it. |
| FEAT-009.XC-7 | SEC-16 | Given the state reads "Found", when the owner taps an official bond fact (Face value, Coupon, Payout cycle, Maturity date, Rating or Listing status) and a test sends a save request that carries one of them, then (1) the field shows read-only, and (2) the engine answers the request with 400 (contract `createBond`, additionalProperties false). |
| FEAT-009.XC-8 | SEC-18 | Given a lookup request whose `isin` breaks the contract pattern (the app check bypassed), when it reaches the engine, then (1) the answer is 400 `validationError`, (2) the engine log shows no `outbound_call` line for it, and (3) the app returns to the idle state with "The ISIN is not complete. Enter all 12 characters." under the field. |
| FEAT-009.XC-9 | NFR-UX-006, IR-011 — all of it retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given TalkBack is on, when the owner moves through the form and the state changes, then (1) TalkBack reads the new state text once, (2) the ISIN field is read as "ISIN, text field" and Fetch as "Fetch, button", and (3) focus moves ISIN field → Fetch → state → first fact. |
| FEAT-009.XC-10 | NFR-UX-001, NFR-UX-002, NFR-UX-003 | Given the form on the 412 dp reference phone, when it is measured, then (1) Fetch and Try again are at least 48 × 48 dp, (2) every state text meets WCAG 2.2 AA contrast, and (3) at 200 % text every label shows in full without overlap. |
| FEAT-009.XC-11 | NFR-UX-006 (keyboard, motion) | Given a hardware keyboard and Android "Remove animations" on, when the owner presses Tab and Enter and the state reads "Checking", then (1) focus reaches the ISIN field, its cross, Fetch and Try again in that order, (2) Enter presses the focused button, and (3) the "Checking" indicator shows as a still mark. |
| FEAT-009.XC-12 | privacy | none — the lookup handles no personal data (no PII in §11); it asks for no consent and keeps nothing to delete. |
| FEAT-009.XC-13 | audit (NFR-OBS-003) | Given any lookup, when it ends, then (1) the engine writes one `request_summary` line (operationId, status, code, durationMs), (2) it writes one `outbound_call` line per source call, and (3) the ISIN appears in neither (query values are scrubbed); the app has no analytics event (ADR-OBS-0001). |
| FEAT-009.XC-14 | performance (NFR-PERF-003) | Given any Fetch, when it is measured, then (1) its answer — Found, Not Found or a failure — arrives within the 30-second fetch deadline, in 100 % of runs. |
| FEAT-009.XC-15 | reliability (NFR-REL-001) | Given the seventeen data websites are separate engines, when one of the fifteen that give bond facts fails, is silent or changes its layout, then (1) the answer still holds every fact the other websites gave, (2) each fact names the website that gave it (`factSources`), (3) nothing already saved is changed, and (4) a website that drops the line is asked at most three times, with 1 to 2 s before the second try and 2 to 4 s before the third, no wait begins after the answer is given, and the repeats add at most one to ten calls of a website, after two in reserve, and (5) after a cut line India Bond Info, which has a protection wall, is asked no second time and gets no call for 3 minutes, while the other websites go on, and (6) no failure is silent: a cut line, a refusal, a website that is left alone and a website without an answer in time write a warning with its name in the log, and `make live-test` fails for each website that does not give its data, the rating of an agency and the news included. |
| FEAT-009.XC-16 | clear (FR-011) | Given the ISIN field holds text or the form shows fetched facts, when the owner taps the cross, then (1) the ISIN and every fetched fact are empty, (2) the state text and the field message are gone, (3) the cursor stands in the ISIN field, and (4) no lookup is sent. The cross is absent while the state reads "Checking", and it does not end a wait time. |
| FEAT-009.XC-17 | capitals (FR-012) | Given the ISIN field is open, when the owner types "ine002z", then (1) the field reads "INE002Z" at once, and (2) the cursor stays where it was. |
| FEAT-009.XC-18 | corrections (FR-013, FR-018) | Given the ISIN field holds INE015X07125 (number 1 in place of the letter I), when the 12th character is typed, then (1) no lookup is sent before a tap and the field reads "The last number does not fit. Check the ISIN, or tap Fetch.", (2) the likely right ISINs show as buttons with the changed characters marked, the reason and the company: one or two look-alikes (1 I L, 0 O, 5 S, 8 B, 2 Z, 6 G) "Character 5: letter I, not number 1", two neighbours "Swap characters 5 and 6", one too much "Remove character 8: letter X", one missing (only at Fetch, and only with at most three choices) "Add letter I as character 5", and inside a pasted text "ISIN found in your text"; each has a valid check digit and, except inside a text, a known company or the digits-only form of a government bond, (3) a tap on it puts it in the field and starts one lookup (during a wait time it only puts it in the field), and (4) the ISIN field draws I with bars and 0 with a slash. The app never changes the ISIN by itself. |
| FEAT-009.XC-19 | live check (FR-014) | Given the ISIN field is open, when the owner types, then (1) the label line reads "N of 12", (2) the first character that breaks a fixed rule is marked in red with its message: "Indian ISINs start with IN. Change character 1 to I." (place 2: N), "Character 3 is wrong. Use E (company) or a number (government).", "After INE comes a number. Change character 4.", "Character N must be a letter or a number.", "Character 12 must be a number." or "Too long. An ISIN has 12 characters. Delete the extra ones.", (3) an unfinished ISIN without such a mistake shows no message, and (4) at the 12th character the check digit is checked without a tap: a green tick, or the counter in orange with "check" and XC-18. A text that holds one valid ISIN shows no message of (2). No lookup is sent before the owner taps. Each red message stands with an icon under the field, as wide as the form. |
| FEAT-009.XC-20 | changed ISIN (FR-015) | Given an answer is shown or on its way, when the owner changes the ISIN or taps a suggested one, then (1) the state text, also a failure with its message, is gone or does not appear, (2) every fetched fact is gone at once, and an answer for the earlier ISIN is not shown, (3) a wait time goes on, (4) an answer that names another ISIN than the one asked for shows no facts, but "The app had a problem. Please try again.", and (5) when the ISIN asked for stands in the field again at the time the lookup ends, also in small letters or with spaces, its answer, failure or countdown shows as usual; until then no second lookup starts. |
| FEAT-009.XC-21 | company (FR-016, FR-017) | Given the ISIN field is open, when the owner types a company ISIN, then (1) at the 7th character the name of the company shows, or in orange "Company code 000A is not in our list. Check it, or tap Fetch.", (2) at the 9th character an unknown security type shows in orange "Bond type Z8 is not in our list. Check it, or tap Fetch.", (3) Fetch sends the lookup of a valid or a doubtful ISIN in both cases, (4) without the list the form works as before, and (5) while a red message shows, the orange ones wait, so one warning shows at a time. The list holds public company names only and is part of the app; no website is asked. |
| FEAT-009.XC-22 | bond list (FR-019) | Given the ISIN field holds 7 to 11 characters of a known company, when bonds of the list fit them, then (1) the company line reads "RELIANCE INDUSTRIES LIMITED · 6 bonds", (2) at most five bonds show under the field, the soonest maturity first, each with its ISIN and, when the list has them, its interest rate and maturity date, (3) "Show all 6" opens the whole list, (4) one tap on a bond puts its ISIN in the field and starts one lookup (during a wait time it only puts it in the field), and (5) "Not in the list? Type the full ISIN." stands below; a bond outside the list is fetched as before. The rate and the date of the list only help to choose; the facts of the form come from the websites. |
| FEAT-009.XC-23 | failure messages (FR-004, FR-015) | Given a valid or a doubtful ISIN and a tap on Fetch, when the lookup fails, then (1) without a connection of the phone the state reads "Offline" with "No internet. Turn on Wi-Fi or mobile data." and the engine is not asked (the app asks the phone twice, 1 second apart, so a change from Wi-Fi to mobile data does not count), (2) when the bond websites are silent it reads "No answer" with "Bond websites down. Tap Fetch again in {n} seconds." and Fetch counts 60 seconds down (XC-44), (3) for a fault inside the app it reads "App error" with "The app had a problem. Please try again.", (4) "Offline" and "App error" have the button "Try again" and "No answer" has none, and (5) the state and its message go as soon as the owner changes the ISIN, for "No answer" once the countdown is over. A connection without internet counts as (2), because Android reports a connection. |
| FEAT-009.XC-24 | typing space | Given the on-screen keyboard is open, when the page shows, then (1) the bottom menu and the plus button are hidden, and (2) the menu is back when the keyboard closes; inside Watchlist the plus button is on its first page only (FEAT-008). |
| FEAT-009.XC-25 | visible focus (NFR-UX-006) | Given a hardware keyboard, when Tab moves to a button, a tab, a menu item or a list line, then (1) a dark frame of 3 dp stands around its visible part and never over the bars, and (2) the frame goes at the next touch. |
| FEAT-009.XC-26 | copy (FR-020) | Given fetched facts, when the owner presses long on one, then (1) "Copy" and "Select all" show and no way to share, and (2) the fact stays read-only. |
| FEAT-009.XC-27 | sheets | Given the More menu or the list of all bonds is open, when the owner taps Close, then (1) the sheet closes and nothing is chosen. |
| FEAT-009.XC-28 | ledger page | Given the list of watched bonds is not built, when the owner opens LEDGER, then (1) the page reads "COMING SOON" and "Your watched bonds will appear here." |
| FEAT-009.XC-29 | ISIN once, clear signs — (2) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given the state reads "Found", when the facts show, then (1) the ISIN shows once, in the ISIN field, with bars on the I and a slash in the 0, and (2) TalkBack reads it once. |
| FEAT-009.XC-30 | wide screen | Given a screen of 320 to 1280 dp and letters up to 200 %, when the page shows, then (1) the top bar fills the width with its buttons at the right edge, (2) the ISIN stays when the size changes, and (3) all 12 characters of the ISIN show; where the ISIN field and Fetch do not fit side by side, Fetch stands below the field. |
| FEAT-009.XC-31 | risk signs (FR-021) | Given the state reads "Found", when the facts hold a risk sign, then (1) red marks "Unrated" with "No agency has rated this bond. Treat it as high risk.", a rating of BB+ or lower with the low-rating message of TC-119 (it starts with "High risk:"), and "Unsecured" with "No assets protect your money.", (2) amber marks the payout cycle "At maturity" with "All interest comes on 30 Sep 2028. No early warning.", (3) a line under "Found" counts and names them, in red as soon as one is red: "3 risk signs: Unrated, Unsecured, At maturity"; "Already ended", "Rating lowered" and "Low asset cover" of FEAT-240 (XC-14, XC-21, XC-20) stand in the same line, (4) "Unrated" needs the word of a website and no rating from another one, else XC-36 applies, and the agency of an unrated bond reads "None" with the same red mark, (5) the same facts give the same marks for every bond, whoever issues it, (6) a rating of BBB- or higher gets no mark, and (7) when websites disagree, the warning wins: the Rating box shows the lowest rating of the last two years, from whichever website, also for agencies the app stores as "Other"; with equal grades the newest one shows; a rating without a date counts as new; only a later rating of the same named agency replaces it; only when no agency has one of the last two years, the lowest of the older ones; and "Unsecured" shows when one website says so. |
| FEAT-009.XC-32 | next interest (FR-022) | Given a bond that pays monthly, quarterly, half-yearly or once a year, when the facts show, then (1) "Next interest: 14 Jan 2027" is the first day of payment from today on in the list of a website, (2) without such a day the engine works it out from the payout cycle, the interest credit day and the last known date or the maturity date, never after maturity, and the text ends with "(estimated)", (3) without an interest credit day the box stays empty: the day of that date is not shown as one (DBC-28 of 2026-12-26 replaces this part of FE-S-33), and (4) a bond that pays at maturity shows "At maturity" there and no next date; a matured bond and a bond with 0 % interest show no next date. |
| FEAT-009.XC-33 | locked words (FR-023) | Given any of the 24 messages of this feature and of the start fault, when it shows, then (1) its words are exactly those the Developer approved on 2026-12-24 and 2026-12-25 (the "does not fit" message by the order to follow the checklist), as listed in the lock test TC-119, and (2) a changed word makes that test fail. A change needs the yes of the Developer first. |
| FEAT-009.XC-34 | doubtful ISIN (FR-024) | Given the ISIN field holds the doubtful ISIN INE015X07125, when the owner taps Fetch, then (1) one lookup is sent with exactly this ISIN, (2) if a website knows it, the state reads "Found" with the facts, and the "does not fit" message, the look-alikes and the word "check" are gone, (3) if no website knows it, the state reads "Not Found" with its message, and the look-alikes stay, and (4) after a change of the ISIN the check of the app starts again. A value without the form of an ISIN (not 12 characters, or against a fixed rule of XC-19) still sends no lookup. |
| FEAT-009.XC-35 | contract kept (contract 0.6.0, shared rules) | Given the running engine and a caller with the right key, when a request reaches `lookupIsin` or `getHealth`, then (1) the status, the headers and the body are those of the contract, (2) a method other than GET gets 405 with `Allow: GET`, (3) a caller that accepts no JSON gets 406, and (4) every answer, errors included, carries `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` and `X-Frame-Options: DENY`, and no `Access-Control` header. |
| FEAT-009.XC-36 | rating not known (FR-025) | Given the state reads "Found" and no website told a rating (an empty one counts as none) or said that the bond is unrated, when the facts show, then (1) Rating reads "Not known" in amber with a sign, (2) Rating Agency reads "Not known" in amber too, or the name of the agency when a website gave it, (3) "Rating not known. Tap Fetch again." stands under them, (4) the line of risk signs does not count it, and (5) it is the same for every bond, whoever issues it. |
| FEAT-009.XC-37 | storage | Given the app starts, when the engine loads the certificates for the websites, then (1) it reads them without making a file, and (2) no copy of the certificate file is left in the data folder. |
| FEAT-009.XC-38 | backup of India Bond Info | Given India Bond Info gives no answer, when Bond Central knows the bond, then (1) the rating with its agency and day, or "Unrated", comes from Bond Central, (2) secured or unsecured, coupon, payment cycle, maturity and face value come from it too, (3) both websites are asked at the same time, so the backup costs no wait, and (4) a bond unknown there (404) counts as not found, while a fault (500) or a changed page counts as a failure with its name in the log. |
| FEAT-009.XC-39 | ratings told to NSE | Given NSE holds a list of ratings for the ISIN, when it is read, then (1) the newest row of each agency counts, as a rating of any other website (XC-31 (7)), (2) a withdrawn or suspended rating does not count, (3) on the same day the weaker grade counts, and (4) the daily file and the rating list can fail alone: the other one still gives its facts and the failure is in the log. |
| FEAT-009.XC-40 | four more websites | Given India Bonds, Grip, EZBond and GoldenPi are asked together with the others, when their answers are joined, then (1) India Bonds stands third, after Bond Central, (2) Grip, EZBond and GoldenPi stand after the rating agencies and fill only what is missing, (3) an old rating of a seller never hides a newer or a low one (INE04UP07162: C, not BBB), (4) a missing rating there is never read as "Unrated", and (5) the sign-in page of India Bonds is named in the log, its sample data is not read, and the website is left alone for a day. |
| FEAT-009.XC-41 | agencies differ (FR-026) | Given the state reads "Found", when two or more agencies have a valid rating, then (1) one box under Rating names them, amber with a sign and "Agencies differ" when two ratings of the last two years are not the same, grey with "All ratings" when they are; its rows, its order and its last line are those of FEAT-240 XC-23 (FE-D-30, FE-D-32), (2) the Rating box shows the lowest one of the last two years (XC-31 (7)), wherever it stands in the box, (3) each agency is named once with its newest rating, except in the one case of (4), (4) a rating older than two years is named too but does not make the box amber; one without a day counts as new, also from Grip, EZBond or GoldenPi; a rating of BB+ or lower older than two years is also named beside a newer rating of its own agency that has no day, so this agency is named twice; an agency without a known name is compared with a known one, and two agencies without a known name are two agencies, told apart by the name the website gives, or by the website when it gives none, (5) AA and AA(CE) are the same rating, and (6) no box shows when one agency is known. |
| FEAT-009.XC-42 | ended ratings (FR-025) | Given a website says that an agency withdrew, suspended or discontinued its rating, when the answers are joined, then (1) that rating does not show, (2) an older rating of the same agency does not show, whichever website names it, (3) when the end or the rating has no day, the end counts on its own website, and on another website only when it began after that website last named the rating, (4) a newer rating of the same agency and the ratings of the other agencies stay, (5) with no rating left, both boxes read "Not known" and never "Unrated", and (6) a rating always stands with the agency that gave it: India Bonds never gives it to the next agency, and the short name IND is India Ratings. |
| FEAT-009.XC-43 | app opened again (NFR-REL-005) | Given the app was opened and Android closed its page while the app process stays (Back on Android 9 to 11), when the owner opens the app again, also while the engine still starts, then (1) the app works with the same engine and shows no start fault, (2) the lock asks again before a page shows, also when the page was closed below the unlock window, and (3) Fetch finds a bond. |
| FEAT-009.XC-44 | Fetch countdown (FR-004, FR-006; FE-D-24, FE-D-25, WL-C33) — (7) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given a lookup ended with "No answer", or a website asked for a pause (429), when the form shows it, then (1) for 60 seconds, or for the seconds the website gave, the Fetch button is off and shows the seconds left in a ring that runs down, (2) the sentence reads "Bond websites down. Tap Fetch again in {n} seconds.", "1 second" at the last one, and for a 429 the sentence of AC-7, always with the number of the button, (3) at 0 the button reads "Fetch" and works, and after "No answer" the strip reads "Bond websites down. Tap Fetch again.", after a 429 it goes away; the app does not fetch by itself, Fetch asks for the ISIN in the field, and again no answer counts 60 seconds anew, (4) the number follows an end time, so it is right after the app was in the background, and a phone clock that is set back adds no waiting, (5) the cross, typing, another ISIN, coming back to the first one and the search key of the keyboard neither end nor restart the one countdown, (6) with "Remove animations" on the number shows without a ring, (7) TalkBack reads the sentence once at the start, after "No answer" also the one at the end (after a 429 nothing is read at the end), and the button as "Fetch", and (8) at 200 percent letters the button keeps the size of "Fetch". "Offline", "App error", "Not Found" and older facts have no countdown. |
| FEAT-009.XC-45 | reliability (NFR-REL-001) | Given a call has more than one step, when one of them gives no answer, then (1) the steps together never wait longer than the one who asked (`time_plan` in `design/nfr/nfr-design.json`), (2) only one side repeats: the engine for a website, the app only when the engine was not reached, and all tries of the app stay inside the time of the call, (3) a call to the internet without a time limit is refused before it leaves the phone, and (4) links, rates, times, approved websites and names of page elements stand in configuration files, none in the code. |

### Criteria that do not apply

- **Copy and localisation:** the app is English only (Test Plan §9.5); there is no right-to-left layout. The texts above are the exact English copy.
- **Defaults:** the ISIN field is empty and no state is shown when the form opens.
- **Lists:** none — the feature shows no list.
- **Notifications:** none — a lookup raises no alert and sends no e-mail.
- **Destructive actions:** none — a lookup deletes nothing of the owner; it stores the websites' facts and no Watchlist Entry (contract `lookupIsin`, FEAT-237).
- **Event-driven system behaviour:** written in EARS as FR-001 to FR-025 above.

## 3. Edge cases

Each scene is testable; its mark is **Blocker** (must pass before release), **Accepted risk** (known, owner named) or **Not applicable** (with the reason).

| # | Kind | Scene | Expected | Mark |
|---|---|---|---|---|
| 1 | Empty | The form opens with an empty ISIN field and the owner taps Fetch. | No lookup is sent; the field shows "The ISIN is not complete. Enter all 12 characters." | Blocker |
| 2 | Duplicate | The owner fetches INE601U07236, which is already on the watchlist under the same broker. | The answer carries the duplicate flag; the duplicate banner is FEAT-011's job — this feature still shows the facts. | Blocker |
| 3 | Permission | A request reaches the engine without the per-start nonce. | 401; no source is called (XC-6). There is no other role. | Blocker |
| 4 | Outside-call failure | The source answers 502 three times in a row within one Fetch. | State "No answer" with its message (XC-23) within the fetch deadline; Fetch counts 60 seconds down (XC-44). | Blocker |
| 5 | Concurrency | The owner double-taps Fetch within 200 ms. | One lookup is sent (AC-6). | Blocker |
| 6 | Boundary values | The owner types 11, 12 and 13 characters, or a government bond such as IN0020200294 (the third character is not always E). | 11: the AC-5 field message at Fetch, 13: "Too long. An ISIN has 12 characters. Delete the extra ones." while typing, no lookup; 12 valid: lookup sent, whatever the third character is; 12 with a wrong check digit: the "does not fit" message and the look-alikes (XC-18), and Fetch sends the lookup (XC-34). | Blocker |
| 7 | Malformed data | The source answers a page without the expected fields. | Nothing from it is shown; state "No answer" (XC-3). | Blocker |
| 8 | Timing and interruption | The owner leaves the form while the state reads "Checking". | The lookup ends at the deadline; the lookup stores the websites' facts and no Watchlist Entry; on return the ledger shows, and the plus button opens the form with what was typed and its answer. | Blocker |
| 9 | Special characters | The owner pastes "INE601U07236 " with a trailing space, or "ine601u07236", or an emoji. | Capitals applied while typing (XC-17), spaces and dashes removed at Fetch; the emoji is marked as the wrong character (XC-19). | Blocker |
| 10 | Three kinds of empty | The source returns the bond with Rating null and no word on it, Agency absent and Coupon an empty string. | Rating and Rating Agency show "Not known" (XC-36), Coupon shows "—"; the other facts show their values. | Blocker |
| 11 | Time | The source's maturity date is 29 Feb 2028, and a Fetch runs at 23:59:59 IST. Or a source writes the year 9999, its sign for a bond without an end date. | The date shows "29 Feb 2028" (DD Mon YYYY, WL-X4); the time of day changes nothing. The year 9999 counts as no date: the maturity date shows "—", and no next interest date is worked out from it. | Blocker |
| 12 | Must-not rules | — | The app must not resend a request answered 400; after a 401 it re-reads the nonce from the start channel and sends exactly once more, never with the old nonce and never a third time (contract client action); it must not send a second lookup while "Checking"; must not fetch at engine start (DBC-12); must not let the owner edit an official bond fact (DBC-28). Each "must not" is tested by counting the requests the engine receives. | Blocker |
| 13 | Blockers versus accepted risks | A source changes its page layout. | The lookup fails as malformed (row 7) until the gateway is updated. | Accepted risk — owner: the Developer; a changed layout is not retried (integration-detail S8-L2-3.11) and the gateway is fixed in a new release |
| 14 | State check | Each of: before Fetch, "Checking", "Found", "Not Found", "Offline", "No answer", "App error", wait time. | Each state has its text from §2 and its Fetch button state: enabled, disabled, enabled, enabled, enabled with Try again, disabled until the countdown ends, enabled with Try again, disabled until the wait ends. | Blocker |
| 15 | Network loss mid-action | The network drops after the request left the phone and before the answer. | No Watchlist Entry was stored, and the same facts are never stored twice, so a retry is safe and creates no duplicate; on reconnect the owner taps Try again, or Fetch after the countdown (AC-4). | Blocker |
| 16 | Scale limits | The owner fetches 30 different ISINs within one minute. | The source token bucket (30 calls per minute, DS-05) holds the 31st; the wait message of AC-7 shows. | Blocker |
| 17 | Role change mid-session | — | Not applicable — one owner, one role, no role can change. | Not applicable |
| 18 | Partial success | NSDL answers and BSE times out within one Fetch. | The state reads "Found"; the facts NSDL returned show and the facts only BSE would have given show "—", a missing rating shows "Not known" (XC-36). | Blocker |
| 19 | Combined conditions | Airplane mode is switched on while "Checking" for an ISIN that is also a duplicate. | State "Offline" with the AC-3 message; no duplicate banner (the answer never came); no Watchlist Entry is stored. | Blocker |
| 20 | Error copy | — | The exact texts are in §2: the failure messages of XC-23, AC-5 field message, XC-18 "does not fit" message, XC-19 live-check messages, AC-7 wait message. | Blocker |
| 21 | Offline and sync conflict | The owner fetches while offline. | Nothing is queued — the lookup is online only (feature inventory "Offline"); the AC-3 state shows. | Blocker |
| 22 | App lifecycle | The phone rotates, or the app goes to the background, while "Checking"; or Android stops the app. | Rotation and background: the typed ISIN and the shown facts stay; process death: the typed ISIN is lost with the form, no Watchlist Entry was stored. | Blocker |
| 23 | Rate limit reached | The engine answers 429 with Retry-After 45. | AC-7. | Blocker |
| 24 | Edit conflict | — | Not applicable — the lookup edits no record. | Not applicable |
| 25 | Other user's data | — | Not applicable — one owner on one phone; there is no other user's record to ask for. | Not applicable |
| 26 | Deep link into the feature | — | Not applicable — the app has no deep link into the add form (security design: no deep links except the OAuth return path). | Not applicable |
| 27 | Old app version | — | Not applicable — app and engine ship together in one APK (contract EX-8), so an old app never meets a new engine. | Not applicable |

## 4. Business rules and dependencies

### Business rules

The rules live once in the global catalog (`design/db/coverage/business-rules.json`, from the core data rules `docs/planning/db_claude_core_rules_psrs_20261209.json`); this feature obeys these, owned by the Developer:

| Rule | Statement | Where this feature meets it |
|---|---|---|
| DBC-12 | Facts are fetched only when the owner asks; no fetch at engine start or on a schedule in version 1. | FR-001; §3 row 12 |
| DBC-28 (rule B10) | Official bond facts are written only by the fetch merge; the owner never edits them. | XC-7; non-goal 6 |
| DS-05 | Each source has a token bucket and a 60-second cooldown; robots.txt is obeyed. | FR-006, FR-010; §3 row 16 |

### Dependencies

| Operation | Features that use it |
|---|---|
| `createBond` | FEAT-009, FEAT-011, FEAT-012, FEAT-013, FEAT-014, FEAT-020, FEAT-021, FEAT-042, FEAT-118, FEAT-242, FEAT-243, FEAT-246 |
| `lookupIsin` | FEAT-009, FEAT-010, FEAT-012, FEAT-199, FEAT-240, FEAT-242, FEAT-249 |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `data_source` R | `searchEntities` |
| `issuer_company` CU | `applyLookup`, `deleteWatchBond`, `getBondDetail`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getWatchDetail`, `searchEntities` |
| `bond_instrument` CU | `applyLookup`, `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getPayments`, `getSyncState`, `getWatchDetail`, `getWatchMonths`, `markChangesSeen`, `moveBond`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `setWatchSort`, `triggerSync`, `updateBond` |
| `instrument_rating` CU | `deleteWatchBond`, `getWatchDetail`, `searchEntities` |
| `fetch_run` C | `getAbout`, `getAlerts`, `getBond`, `getBondDetail`, `getBondFacts`, `getDashboard`, `getGoals`, `getSyncState`, `markChangesSeen`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync` |
| `source_snapshot` C | `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getDashboard`, `getSyncState`, `getWatchDetail`, `markChangesSeen`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync` |
| `instrument_change` C | `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getBondHistory`, `getSyncState`, `getWatchDetail`, `markChangesSeen`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync`, `updateBond` |

| depends on → | FEAT-009 | FEAT-020 | FEAT-047 | FEAT-198 | FEAT-200 | FEAT-210 | FEAT-235 | FEAT-237 | FEAT-240 | FEAT-241 | FEAT-242 | FEAT-243 | FEAT-245 | FEAT-246 | FEAT-247 | FEAT-248 | FEAT-249 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FEAT-009 | — |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-020 |  | — |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-047 |  |  | — |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-198 |  |  |  | — |  |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-200 | ● |  |  | ● | — |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-210 |  |  |  |  |  | — |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-235 |  |  |  |  |  |  | — |  |  |  |  |  |  |  |  |  |  |
| FEAT-237 |  |  |  |  |  |  |  | — |  |  |  |  |  |  |  |  |  |
| FEAT-240 | ● |  |  |  |  |  |  | ● | — |  |  |  |  |  |  |  |  |
| FEAT-241 | ● |  |  |  |  | ● | ● |  |  | — |  |  |  |  |  |  |  |
| FEAT-242 | ● | ● |  |  |  |  |  | ● | ● |  | — |  |  |  |  |  |  |
| FEAT-243 |  |  |  |  |  |  |  |  | ● |  | ● | — |  |  |  |  |  |
| FEAT-245 |  |  |  |  |  |  |  |  |  |  |  |  | — |  | ● |  | ● |
| FEAT-246 |  |  |  |  |  |  |  |  |  |  | ● |  |  | — |  |  |  |
| FEAT-247 |  |  |  |  |  |  |  |  |  |  | ● |  |  |  | — |  |  |
| FEAT-248 | ● |  | ● |  |  |  |  |  |  |  |  |  |  |  |  | — |  |
| FEAT-249 | ● |  |  |  |  |  |  |  | ● |  |  |  |  |  |  |  | — |

Clients of the contract this feature uses: the Flutter app only — it is the engine's one client and ships in the same APK (assumption A5, contract EX-8); no unknown client exists.

What crosses each link, and whether this feature's change crosses it:

- **FEAT-200 Fetch from Depository & Add to Watchlist → FEAT-009:** FEAT-200 starts the same lookup from a Search result; it uses `lookupIsin` unchanged. This feature changes no operation, field or rule, so the link is not crossed by a change.
- **Shared operations** (`createBond`, `lookupIsin` with FEAT-010 to FEAT-014, FEAT-020 to FEAT-022, FEAT-118, FEAT-199): they read or write through the same contract operations, which this feature leaves as they are.
- **Shared tables:** the operations listed above read the tables the save path writes; this feature adds no column and changes no rule, so no reader sees a different shape.

Result: no dependent is affected. FEAT-198 Exact ISIN Detected + Direct Fetch badges is FEAT-200's other prerequisite; it appears in the two-level grid and is not affected either.

## 5. Paths

### Happy path

The owner types a valid ISIN that a source knows, taps Fetch, and sees "Found" with the fetched facts.

- **Starting state:** the app is unlocked (app lock passed); the engine is ready and holds this run's nonce; the Watchlist page shows the add form (opened by the add button; FEAT-008); the ISIN field is empty; the phone is online; no source wait time is running.
- **Steps:**
  1. The owner types the ISIN into the ISIN field.
  2. The owner taps Fetch.
  3. The app removes spaces, turns letters to capitals and checks the value against the ISIN form.
  4. The app shows "Checking" and sends one `lookupIsin` request with the nonce.
  5. The engine asks the fifteen websites that give bond facts: the ten bond websites at the same time, then the five rating agencies as soon as the company name is known; at most 3 attempts per source within the 30-second fetch deadline. It joins the answers into one (§9).
  6. The app shows the answer.
- **Finished when:** the state label reads "Found", the ISIN field shows the ISIN, and each fetched fact the source returned shows in its own box. The websites' facts are stored at this point (FEAT-237) and no Watchlist Entry; the entry is stored only when the owner saves it (FEAT-021).

### Alternate routes (still a successful outcome)

| Route | What decides it | Steps | End state |
|---|---|---|---|
| A1 Try again after a failure | the previous answer was "Offline", "No answer" or "App error" and the source answers now | the owner taps Try again, or Fetch when the countdown of "No answer" is over; steps 4–6 | as the happy path |
| A2 Typed in lower case or with spaces | the value has lower-case letters or spaces | step 3 turns it into the valid form; steps 4–6 | as the happy path, the ISIN field shows the capitals |
| A3 A second ISIN before saving | the owner taps the cross in the ISIN field, which empties the ISIN and the fetched facts (XC-16), and types another ISIN | steps 1–6 for the new ISIN | as the happy path for the new ISIN |

### Error path for every step

| Step | Failure | What decides it | What the owner sees | What the owner can do |
|---|---|---|---|---|
| 1 | empty field or not the form of an ISIN | the step 3 check fails | "The ISIN is not complete. Enter all 12 characters." or the message of XC-19 under the field. A doubtful ISIN is no failure: the app warns with "The last number does not fit. Check the ISIN, or tap Fetch." and the look-alikes, and Fetch works | correct the value and tap Fetch |
| 2 | a second tap while "Checking" | a lookup is already running | "Checking" stays; no second request | wait for the answer |
| 4 | the engine answers 401 (`authRequired`) | the nonce is wrong after an engine restart | "Checking" stays while the app reads the new nonce from the start channel and sends once more (AC-8) | nothing — the app retries once by itself (contract client action) |
| 4 | the engine answers 400 (`validationError`) | the value passed the app check but not the engine's | back to the idle state with "The ISIN is not complete. Enter all 12 characters." under the field | correct the value and tap Fetch |
| 4 | the engine answers 429 (`rateLimited`) | a source wait time is running | "A bond website asked us to wait. Try again in N seconds." (N = Retry-After); the Fetch button counts the same seconds (XC-44) | tap Fetch after N seconds |
| 5 | no source answers (502 `fetchFailed`), or the phone has no connection | the deadline passes or every attempt fails | "No answer" and "Bond websites down. Tap Fetch again in {n} seconds." and Fetch counts 60 seconds down (XC-44); without a connection "Offline" and "No internet. Turn on Wi-Fi or mobile data." with Try again | after the countdown tap Fetch; when offline tap Try again |
| 5 | no source knows the ISIN (200, state `notFound`) | NSDL, the register of every ISIN, answered "not found" and no other website knows the bond | "Not Found" and "No bond website knows this ISIN. Check each letter and number."; the fetched facts stay empty | change the ISIN and tap Fetch |
| 6 | the engine answers 500 (`internalError`) or an unexpected problem | an engine fault | "App error" and "The app had a problem. Please try again." with Try again | tap Try again; a repeat is reported through feedback with the correlation ID (contract client action) |

### Failures the app handles

`validationError` (400) → field message, no retry; `authRequired` (401) → re-read the nonce and send once more; `rateLimited` (429) → wait message, Fetch after Retry-After; `fetchFailed` (502) → "No answer", Fetch after 60 seconds, last facts kept; `internalError` (500) and any other problem → "App error" with Try again. No answer leads to a dead end: every one offers Fetch or Try again.

### Screen states

| State | Shown |
|---|---|
| Idle | empty ISIN field, no state label, Fetch enabled |
| Loading | "Checking", Fetch disabled |
| Empty | "Not Found", fetched facts empty, Fetch enabled |
| Error | "No answer" with its message and the countdown in Fetch, or "App error" with its message and Try again |
| Partial | "Found" with the missing facts shown as "—" |
| Success | "Found" with the fetched facts under the ISIN field |
| Conflict | the answer carries the duplicate flag — the banner is FEAT-011's; this feature shows the facts as in Success |
| Offline | "Offline" with its message and Try again |

### Flow diagram

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Idle: Fetch without the form of an ISIN, field message
    Idle --> Checking: Fetch with a valid or doubtful ISIN
    Checking --> Found: source returns the bond
    Checking --> NotFound: the register says not found
    Checking --> Failed: no connection or 500
    Checking --> Countdown: deadline passes or 502, 60 seconds
    Countdown --> Countdown: cross tapped or ISIN changed
    Countdown --> NoAnswer: 60 seconds pass
    NoAnswer --> Checking: Fetch
    NoAnswer --> Idle: the ISIN is changed
    Checking --> Wait: 429
    Checking --> Idle: 400, field message
    Checking --> Checking: 401, nonce re-read, sent once more
    Failed --> Checking: Try again
    Failed --> Idle: the ISIN is changed
    Wait --> Idle: Retry-After seconds pass
    NotFound --> Checking: Fetch with another ISIN
    Found --> Checking: another ISIN fetched
    Found --> Idle: cross tapped, ISIN and facts emptied
    NotFound --> Idle: cross tapped
    Offline --> Idle: cross tapped
    Found --> [*]: owner saves (FEAT-021) or leaves the form
```

## 6. Flow edges

| Edge | Answer |
|---|---|
| Abandonment and return | The owner leaves the form while "Checking" or after a result: no Watchlist Entry is stored. While the app stays in memory, the typed ISIN and the shown facts are still there when the form is opened again; after Android stops the app, the form opens empty. |
| Prerequisites | Fetch is reachable only on the open add form, and the app lock comes before every page. The page opens while the engine is still starting; a lookup waits until the engine is ready (ADR-0036). A value without the form of an ISIN blocks the request with the field message (step 1); a doubtful ISIN does not. |
| Multi-actor steps | Three actors: the owner (types, taps), the engine (checks, asks the sources), the public sources (answer). A source that does not answer within the 30-second deadline ends in "No answer" with the countdown. |
| Timing and expiry | The fetch deadline is 30 seconds from the tap; a wait time lasts the Retry-After seconds. A shown preview does not expire while the form stays open. |
| Reversal | Nothing to reverse: the lookup stores the websites' facts and no Watchlist Entry. The owner taps the cross in the ISIN field, or deletes the text, to fetch another ISIN (route A3); leaving the form discards the preview. |
| Cross-device continuation | Not supported: one owner on one phone, and no Watchlist Entry is stored until Save. |
| End states | Found (the websites' facts shown and stored) · Not Found (no fact stored, "Not Found") · Offline, App error (no fact stored, message with Try again) · No answer (no fact stored, message with the countdown) · Wait (no fact stored, wait message) · Invalid (no request, field message) · Abandoned (form left, no message). No end state stores a Watchlist Entry. |

## 7. Roles and data

### Roles

- **Permission-based view:** one role, the owner, sees the whole form; there is no other role and nothing is hidden by role. A request without the nonce is refused with 401 (XC-6).
- **New versus returning owner:** on first use the watchlist shows its empty state "Add first bond", which opens the same form; the lookup works the same way for a new and a returning owner, with no onboarding step and the same defaults (empty field, no state).

### Data collected and where it lives

| Input | Field | Rules | Where it lives |
|---|---|---|---|
| ISIN | `lookupIsin` query `isin` | required; 12 characters; `^[A-Z]{2}[A-Z0-9]{9}\d$` after spaces removed and capitals applied | stored as `bond_instrument.isin` (E-bond_instrument.isin) when a website knows the bond (FEAT-237), or when the owner saves (FEAT-021, `createBond`) |

### Data per criterion

| Criterion | Data (element, action, rule) |
|---|---|
| AC-1 | R D-lookup.state; R the fetched facts of `lookup.json` (stored by FEAT-237); rule B10. |
| AC-2 | R D-lookup.state; no rule applies (read only). |
| AC-3 | R D-lookup.state, R D-lookup.staleData; no rule applies (read only). |
| AC-4 | R D-lookup.state; R the fetched facts of `lookup.json` (stored by FEAT-237); rule B10. |
| AC-5 | none — the app check stops the request. |
| AC-6 | none — no second request. |
| AC-7 | none — the Retry-After header. |
| AC-8 | none — the nonce lives only in memory. |

### New data elements

None of its own — the lookup stores the websites' facts through FEAT-237 and adds no table, column or stored field. Its answer gains five fields that are shown or used once and not kept: `factSources` (the website of each fact) and `fetchedAt` (contract 0.6.0, CR-API-19), `unrated`, `nextInterestDate` and `nextInterestEstimated` (CR-API-20, same contract version). Database version 2 (CR-024) adds two payment cycles and the twelfth website to the lists of allowed values.

### History and deletion

At a Fetch the merge of FEAT-237 writes `fetch_run` (trigger `isinEntry`), `source_snapshot`, `issuer_company`, `bond_instrument`, `instrument_rating` and `instrument_change`, and no Watchlist Entry; `instrument_change` is append-only history (rule B11) and raw snapshots of earlier days are cleared after the next stored Fetch (`design/db/governance/retention-and-erasure.json`) — owned by FEAT-237, not by this feature.

### Error paths, their tests and safe answers

Every row of the §5 error table gets its own test case in §8 (pass 2, written with the test cases); every answer the app shows is one of the three texts of §2, so no address, path, stack trace or SQL reaches the screen (XC-4, SEC-09).

## 8. Test cases

Every test case verifies exactly one criterion. Common to all cases unless a row says otherwise: **owner** the Developer; **test data** synthetic only, never a real `bonds.db` — the saved source answer `design/integration/fixtures/nsdl/nsdl_web_api_ine002z08143.json` for a known ISIN, and answers written with the test for "not found", late (after 2 s or 31 s), failed and oversized sources; **setup** a fresh install state with the app unlocked and the engine started by the test, each case creating its own data; **after** nothing is stored by a lookup, the test's fake source server is stopped and the app is closed. Automated cases live in the repository and carry the IDs in their names (for example `test_FEAT009_AC1_TC1_found`); manual cases live here.

### Test cases

| TC | Criterion | Kind | Given | Steps | Then | Level | Tags | Priority |
|---|---|---|---|---|---|---|---|---|
| FEAT-009.TC-1 | AC-1 | positive | the add form is open, the fake source returns the saved answer for INE002Z08143 | 1. Type INE002Z08143. 2. Tap Fetch. | the label reads "Found"; the ISIN shows once, in the field; each returned fact shows, no tag beside it | integration | feature, regression · automated | critical |
| FEAT-009.TC-2 | AC-1 | boundary | as TC-1 | 1. Type " ine002z08143 " (lower case, a space before and after). 2. Tap Fetch. | the request carries INE002Z08143; the label reads "Found" | widget | feature, regression · automated | critical |
| FEAT-009.TC-3 | AC-1 | negative | as TC-1, but the saved answer has Rating null | 1. Type INE002Z08143. 2. Tap Fetch. | Rating shows "Not known"; the other facts show | widget | feature · automated | scheduled |
| FEAT-009.TC-4 | AC-2 | positive | the fake source answers "not found" for INE000A00006 | 1. Type INE000A00006. 2. Tap Fetch. | the label reads "Not Found"; every fetched fact is empty; the ISIN field holds INE000A00006 and accepts typing | integration | feature, regression · automated | critical |
| FEAT-009.TC-5 | AC-2 | negative | the form shows the facts of an earlier Found for INE002Z08143; the fake source answers "not found" for INE000A00006 | 1. Clear the ISIN field. 2. Type INE000A00006. 3. Tap Fetch. | every fetched fact is empty — none of the earlier facts remains | widget | feature · automated | scheduled |
| FEAT-009.TC-6 | AC-3 | positive | the form shows facts from an earlier Found; the phone is in airplane mode | 1. Tap Fetch. | within 30 s the label reads "Offline"; the banner reads "No internet. Turn on Wi-Fi or mobile data." with Try again; the earlier facts still show | integration | feature, regression · automated | critical |
| FEAT-009.TC-7 | AC-3 | boundary | the fake source answers after 31 s | 1. Type INE002Z08143. 2. Tap Fetch. 3. Wait 31 s. | at 30 s the label reads "No answer"; the late answer changes nothing | integration | feature · automated | scheduled |
| FEAT-009.TC-8 | AC-3 | negative | the fake engine answers 500 `internalError` | 1. Type INE002Z08143. 2. Tap Fetch. | the label reads "App error" with its message and Try again | widget | feature · automated | scheduled |
| FEAT-009.TC-9 | AC-4 | positive | the label reads "App error"; the fake source now answers with the saved answer | 1. Tap Try again. | the engine receives exactly one lookup; the label reads "Found" | integration | feature, regression · automated | critical |
| FEAT-009.TC-10 | AC-4 | negative | the label reads "App error"; the fake source answers after 2 s | 1. Tap Try again. 2. Tap Try again again within 200 ms. | the engine receives exactly one lookup | widget | feature · automated | scheduled |
| FEAT-009.TC-11 | AC-5 | positive | the add form is open | 1. Type INE601U0723 (11 characters). 2. Tap Fetch. | the field shows "The ISIN is not complete. Enter all 12 characters."; the engine receives no lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-12 | AC-5 | boundary | the add form is open | 1. Type INE601U072361 (13 characters). 2. Tap Fetch. | "Too long. An ISIN has 12 characters. Delete the extra ones." shows; the engine receives no lookup | widget | feature · automated | scheduled |
| FEAT-009.TC-13 | AC-5 | boundary | the add form is open | 1. Leave the ISIN field empty. 2. Tap Fetch. | the AC-5 field message shows; the engine receives no lookup | widget | feature · automated | scheduled |
| FEAT-009.TC-14 | AC-5 | negative | the add form is open | 1. Type INE601U0723A (12 characters, a letter last). 2. Tap Fetch. | "Character 12 must be a number." shows; the engine receives no lookup | widget | feature · automated | scheduled |
| FEAT-009.TC-15 | AC-6 | positive | the fake source answers after 2 s | 1. Type INE002Z08143. 2. Tap Fetch. 3. Tap Fetch again within 200 ms. | the engine receives exactly one lookup; the label reads "Checking" until the answer | widget | feature, regression · automated | critical |
| FEAT-009.TC-16 | AC-6 | negative | the first lookup has answered "Found" | 1. Clear the ISIN field. 2. Type INE000A00006. 3. Tap Fetch. | the engine receives a second lookup — a finished lookup does not block the next | widget | feature · automated | scheduled |
| FEAT-009.TC-17 | AC-7 | positive | the fake engine answers 429 with Retry-After 45 | 1. Tap Fetch. 2. Tap Fetch again at 10 s. | the form reads "A bond website asked us to wait. Try again in 45 seconds."; the Fetch button shows the same number; the engine receives no second lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-18 | AC-7 | boundary | as TC-17 | 1. Tap Fetch. 2. Tap Fetch again at 46 s. | the engine receives the second lookup | widget | feature · automated | scheduled |
| FEAT-009.TC-19 | AC-7 | negative | as TC-17 | 1. Tap Fetch. 2. Tap Fetch again at 44 s. | the wait message shows; the engine receives no second lookup | widget | feature · automated | scheduled |
| FEAT-009.TC-20 | AC-8 | positive | the engine was restarted by the test after the app read its nonce | 1. Type INE002Z08143. 2. Tap Fetch. | the engine log shows one `auth_failed` and then one answered lookup; the label reads "Found" | integration | feature, regression · automated | critical |
| FEAT-009.TC-21 | AC-8 | negative | the engine answers 401 to every request | 1. Type INE002Z08143. 2. Tap Fetch. | the engine receives exactly two lookups (the first and one resend) and no third; the label reads "App error" with its message | widget | feature · automated | critical |
| FEAT-009.TC-22 | XC-1 | positive | the project source tree | 1. Run the import-boundary check. | it reports 0 screen files that open `bonds.db` | static | regression · automated | critical |
| FEAT-009.TC-23 | XC-2 | negative | the label reads "Found" | 1. Turn hide amounts on. 2. Turn it off. 3. Look at Face value and Coupon each time. | both read ₹ 100 and 9.50 every time; neither shows dots | widget | feature, regression · automated | critical |
| FEAT-009.TC-24 | XC-3 | negative | the fake source answers a page 1 byte over its size cap | 1. Type INE002Z08143. 2. Tap Fetch. | the label reads "No answer" with its message; no fact from that page shows | integration | feature, regression · automated | critical |
| FEAT-009.TC-25 | XC-4 | negative | the fake engine answers 502 `fetchFailed` with the detail "The provider did not answer in time." | 1. Type INE002Z08143. 2. Tap Fetch. | the screen shows the "No answer" message of §2 and not the problem detail | widget | feature · automated | scheduled |
| FEAT-009.TC-26 | XC-5 | negative | the source list holds one address starting with http:// | 1. Type INE002Z08143. 2. Tap Fetch. | the engine log shows the allow-list refusal for that address and no plain-HTTP call | integration | regression · automated | critical |
| FEAT-009.TC-27 | XC-6 | negative | the engine is running | 1. Send `GET /watch/lookup?isin=INE002Z08143` without the nonce header. | the answer is 401; the log shows `auth_failed` and no `outbound_call` | contract | regression · automated | critical |
| FEAT-009.TC-28 | XC-7 | negative | the engine is running | 1. Send `POST /bonds` with a valid body plus `couponPercent`. | the answer is 400 `validationError` | contract | regression · automated | critical |
| FEAT-009.TC-29 | XC-8 | negative | the engine is running | 1. Send `GET /watch/lookup?isin=INE002Z0814` (11 characters) with the nonce. | the answer is 400 `validationError`; the log shows no `outbound_call` | contract | regression · automated | critical |
| FEAT-009.TC-30 | XC-9 | positive | Retired 2026-12-28, not run. Before: TalkBack is on; the add form is open; the fake source returns the saved answer | 1. Swipe through the form. 2. Double-tap Fetch for INE002Z08143. 3. Swipe right once after the state is read. | TalkBack reads "ISIN, text field", "Fetch, button", then "Found" once; after step 3 focus is on the first fact | manual | feature · manual only | scheduled |
| FEAT-009.TC-31 | XC-10 | positive | the 412 dp reference phone at 200 % text | 1. Open the add form. 2. Measure Fetch and Try again. 3. Measure the state text contrast. | targets ≥ 48 × 48 dp; contrast meets WCAG 2.2 AA; every label shows in full | widget | regression · automated | scheduled |
| FEAT-009.TC-32 | XC-11 | positive | a hardware keyboard; "Remove animations" on; the label reads "Offline" with Try again | 1. Press Tab from the ISIN field three times. 2. Press Enter on Fetch. | focus reaches the ISIN field, the cross, Fetch, Try again in order; each has a dark frame; Enter starts the lookup; "Checking" shows as a still mark | manual | feature · manual only | scheduled |
| FEAT-009.TC-33 | XC-13 | positive | the engine log is empty | 1. Tap Fetch for INE002Z08143. | the log holds one `request_summary` line and one `outbound_call` line per source call; the text INE002Z08143 is in none of them | integration | regression · automated | critical |
| FEAT-009.TC-34 | XC-14 | boundary | the fake source never answers | 1. Tap Fetch. 2. Start a timer. | the "No answer" answer arrives at no more than 30 s, in 20 of 20 runs | integration | regression · automated | scheduled |
| FEAT-009.TC-35 | XC-8 | negative | the fake engine answers 400 `validationError` to a lookup | 1. Type INE002Z08143. 2. Tap Fetch. | the app returns to the idle state; the field shows "The ISIN is not complete. Enter all 12 characters." | widget | feature · automated | scheduled |
| FEAT-009.TC-36 | XC-7 | negative | the label reads "Found" for INE002Z08143 | 1. Tap the Coupon field. | Coupon stays read-only; no keyboard opens; the value is unchanged | widget | feature, regression · automated | critical |
| FEAT-009.TC-37 | XC-1 | negative | a test copy of the source tree with one planted screen file that opens `bonds.db` | 1. Run the import-boundary check. | it reports exactly 1 violation, naming the planted file | static | regression · automated | critical |
| FEAT-009.TC-38 | XC-15 | positive | the fifteen fake websites with bond facts know INE002Z08143 | 1. Look up INE002Z08143. | all fifteen are asked, RBI and SEBI are not; each fact except the rating is the one of the first website in the approved order; the rating has no order of websites (XC-31 (7), FE-D-18); `factSources` names it | integration | feature, regression · automated | critical |
| FEAT-009.TC-39 | XC-15 | negative | one of the fifteen fake websites fails; each website in turn with each of 8 faults | 1. Look up INE002Z08143. | the answer is "found" with the facts of the others, in 120 of 120 runs; the failed website is named for no fact | integration | feature, regression · automated | critical |
| FEAT-009.TC-40 | XC-15 | boundary | one fake website stays silent | 1. Look up INE002Z08143. | the answer arrives after the patience of 20 s without the silent website | integration | feature, regression · automated | critical |
| FEAT-009.TC-41 | XC-16 | positive | the label reads "Found" for INE002Z08143 | 1. Tap the cross. 2. Type INE000A00006. 3. Tap Fetch. | after step 1 the ISIN, the facts and the label are gone and the cursor is in the field; one more lookup is sent only at step 3 | widget | feature, regression · automated | critical |
| FEAT-009.TC-42 | XC-16 | positive | the field message shows for INE002Z08144 | 1. Tap the cross, without Fetch. | the message is gone; 0 lookups | widget | feature · automated | scheduled |
| FEAT-009.TC-43 | XC-16 | negative | the label reads "Checking" | 1. Look for the cross. 2. Wait for the answer. | no cross while "Checking"; the cross is back with the answer | widget | feature · automated | scheduled |
| FEAT-009.TC-44 | XC-16 | boundary | facts are shown and the engine answered 429 with Retry-After 5 | 1. Tap the cross. 2. Wait 5 seconds. | the facts are gone, the countdown goes on and Fetch stays disabled until it ends | widget | feature, regression · automated | critical |
| FEAT-009.TC-45 | XC-17 | positive | the add form is open | 1. Type "ine0z". | the field reads INE0Z, the cursor stays where it was, 0 lookups | widget | feature, regression · automated | critical |
| FEAT-009.TC-46 | XC-2 | negative | Android 13 or newer; the label reads "Found" | 1. Open the recent-apps view. | the preview shows no page of the app | manual | feature · manual only | scheduled |
| FEAT-009.TC-47 | AC-5 | boundary | government bonds IN0020200294, IN0020120047 and IN1020160405 | 1. Check each with the ISIN check of the app. | each is a valid ISIN; the same number with another last digit is not | unit | feature, regression · automated | critical |
| FEAT-009.TC-48 | XC-18 | positive | the add form is open | 1. Type INE015X07125. 2. Tap INE0I5X07125. | after step 1: 0 lookups, the "does not fit" message, "Character 5: letter I, not number 1"; after step 2 one lookup with INE0I5X07125 | widget | feature, regression · automated | critical |
| FEAT-009.TC-49 | XC-18 | negative | the add form is open | 1. Type INE934X79373, which has no likely correction. | only the "does not fit" message with its icon, no orange message; no button; 0 lookups | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-50 | XC-18 | negative | the look-alikes of INE015X07125 show | 1. Delete the last character. | the message and the look-alikes are gone | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-51 | XC-18 | boundary | INE0O2Z08143 is a slip with a right check digit and no source knows it | 1. Type it. 2. Tap Fetch. | "Not Found" and the look-alike INE002Z08143; both go when the ISIN is changed | widget | feature, regression · automated | critical |
| FEAT-009.TC-52 | XC-18 | boundary | a 320 dp screen with 200 % text | 1. Type INE015X07125. 2. Tap Fetch. | the look-alikes show in full without overflow | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-53 | XC-18 | positive | six real ISINs | 1. Put each look-alike in each place. 2. Ask for the look-alikes. | the right ISIN is among them every time, with at most four choices | unit | feature, regression · automated | critical |
| FEAT-009.TC-54 | XC-18 | positive | INE015X07125 | 1. Ask for the look-alikes. | only INE0I5X07125 comes, with place 5; an unfinished ISIN gives none | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-55 | XC-19 | negative | the add form is open | 1. Type A, IM, US0378331005, INX, INEO and INE0 with an emoji, one after the other. 2. Tap Fetch each time. | each shows its own message of XC-19; 0 lookups; the message goes when the mistake is gone | widget | feature, regression · automated | critical |
| FEAT-009.TC-56 | XC-19 | positive | the add form is open | 1. Type INX0. | only the X is marked | widget | feature, regression · automated | critical |
| FEAT-009.TC-57 | XC-19 | boundary | the add form is open | 1. Type INE002Z08143 one character at a time. | "1 of 12" to "12 of 12", no message on the way; the green tick only at the 12th; 0 lookups | widget | feature, regression · automated | critical |
| FEAT-009.TC-58 | XC-19 | negative | the add form is open | 1. Type INE015X07125. | the "does not fit" message and INE0I5X07125 show without a tap on Fetch; no tick; 0 lookups | widget | feature, regression · automated | critical |
| FEAT-009.TC-59 | XC-19 | positive | the add form is open | 1. Check every beginning of six real ISINs, government and fund included. | no character is marked | unit | feature, regression · automated | critical |
| FEAT-009.TC-60 | XC-20 | negative | the facts of a found bond show and the label reads "Checking" | 1. Change the ISIN. 2. Wait for the answer. | the facts are gone at once; no "Found", no "Not Found" and no facts | widget | feature, regression · automated | critical |
| FEAT-009.TC-61 | XC-20 | positive | the label reads "Found" | 1. Change the ISIN. | the label and every fact are gone | widget | feature, regression · automated | critical |
| FEAT-009.TC-62 | XC-18 | negative | a wait time runs | 1. Type INE015X07125. 2. Tap INE0I5X07125. | the field holds it, the countdown goes on, no further lookup | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-63 | XC-19 | boundary | the add form is open | 1. Type INE0 and an emoji of three joined parts. | the whole emoji is marked | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-64 | XC-19 | negative | letters of other alphabets that look like S and I | 1. Check each ISIN. | none is valid; the letter is marked | unit | feature, regression · automated | critical |
| FEAT-009.TC-65 | XC-19 | positive | places 5 to 11 | 1. Put every letter and number in each place. | no character is marked | unit | feature, regression · automated | critical |
| FEAT-009.TC-66 | XC-18 | positive | three real ISINs with two neighbours swapped | 1. Ask for the corrections. | the right ISIN is offered with the two places | unit | feature, regression · automated | critical |
| FEAT-009.TC-67 | XC-18 | positive | INE8I4007667, two look-alikes | 1. Ask for the corrections. | only INE814O07667, with places 5 and 7 | unit | feature, regression · automated | critical |
| FEAT-009.TC-68 | XC-18 | boundary | INE601U07236 with an X more, in each place from 4 to 12 | 1. Ask for the corrections. | INE601U07236 is offered every time | unit | feature, regression · automated | critical |
| FEAT-009.TC-69 | XC-18 | boundary | three real ISINs without one character, each place | 1. Ask for the corrections. | at most three choices with the right ISIN among them, or none | unit | feature, regression · automated | critical |
| FEAT-009.TC-70 | XC-18 | boundary | texts with one ISIN, with two ISINs and with none | 1. Ask for the corrections. | only the text with one ISIN gives one; the other texts keep their message | unit | feature, regression · automated | critical |
| FEAT-009.TC-71 | XC-18 | positive | INO020240019, a government bond with the letter O | 1. Ask for the corrections. | IN0020240019 is offered; a government ISIN with letters is never offered | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-72 | XC-18 | negative | INE0IY766799, an unknown company | 1. Ask for the corrections. | no made-up ISIN | unit | feature, regression · automated | critical |
| FEAT-009.TC-73 | XC-21 | boundary | the list cannot be read | 1. Ask for the corrections of INE015X07125. | INE0I5X07125 is among them; no company name and no warning | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-74 | XC-19 | negative | a company ISIN | 1. Put every letter and number at place 4. | each letter is marked at once, no number is; other issuer types take both | unit | feature, regression · automated | critical |
| FEAT-009.TC-75 | XC-19 | positive | three real ISINs that start with INS | 1. Check each. | valid, no character is marked | unit | feature, regression · automated | critical |
| FEAT-009.TC-76 | XC-17 | boundary | an ISIN with dashes | 1. Clean it. 2. Check it. | the dashes are gone and no character is marked | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-77 | XC-21 | positive | the add form is open | 1. Type INE002, then A. | RELIANCE INDUSTRIES LIMITED shows at the 7th character, not before; 0 lookups | widget | feature, regression · automated | critical |
| FEAT-009.TC-78 | XC-21 | negative | the add form is open | 1. Type INE000A. 2. Finish INE000A00006 and tap Fetch. | the orange warning at the 7th character; one lookup is sent | widget | feature, regression · automated | critical |
| FEAT-009.TC-79 | XC-21 | negative | the add form is open | 1. Type INE002AZ8. | the orange warning of characters 8 and 9; the company name stays | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-80 | XC-19 | negative | the add form is open | 1. Type INE934X79373. | the counter reads "12 of 12 · check" in orange | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-81 | XC-18 | positive | the add form is open | 1. Type INE05X07125 (one missing). 2. Tap Fetch. 3. Tap the ISIN offered. | nothing before the tap; then "Add letter I as character 5"; step 3 sends one lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-82 | XC-18 | positive | the add form is open | 1. Paste "ISIN: INE002Z08143 8.5%". 2. Tap the ISIN offered. | no red message; "ISIN found in your text"; one lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-83 | XC-18 | boundary | a 320 dp screen with 200 % text | 1. Type a swapped, a too long and a twice wrong ISIN. | each reason shows in full without overflow | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-84 | XC-21 | positive | the script that writes the list | 1. Build it from rows. 2. Build it from one row. 3. Read the list of the app. | bond companies only; a short list is refused; each row has the right form | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-85 | XC-18 | negative | a right ISIN of a known company | 1. Ask for the corrections. | no other ISIN is offered | unit | feature, regression · automated | critical |
| FEAT-009.TC-86 | XC-22 | boundary | a list with a matured bond, one that matures today and one without a date | 1. Ask for the bonds of 7 to 10 typed characters. | soonest first, no date last, the matured one left out, the one of today kept; only fitting bonds | unit | feature, regression · automated | critical |
| FEAT-009.TC-87 | XC-22 | positive | the list of the app | 1. Read every bond. | each is a valid ISIN | unit | feature, regression · automated | critical |
| FEAT-009.TC-88 | XC-22 | positive | six bonds of one company | 1. Type INE002A. 2. Tap Show all. 3. Tap the last one. | five bonds with rate and date, then all six; step 3 sends one lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-89 | XC-22 | positive | one bond of a company | 1. Type ine814o. 2. Tap the bond. | the field holds INE814O07667; one lookup; no Show all | widget | feature, regression · automated | critical |
| FEAT-009.TC-90 | XC-22 | negative | a bond that is not in the list | 1. Type its full ISIN. 2. Tap Fetch. | the list goes when nothing fits; one lookup is sent | widget | feature, regression · automated | critical |
| FEAT-009.TC-91 | XC-22 | boundary | a 320 dp screen with 200 % text | 1. Type INE002A. 2. Tap Show all. | no overflow; targets of 48 dp; contrast meets WCAG 2.2 AA | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-92 | XC-22 | negative | a wait time runs | 1. Type INE814O. 2. Tap the bond. | the field holds it; no further lookup | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-93 | XC-22 | boundary | the script that writes the list | 1. Build it from rows with an old date, no date and the year 9999. | matured bonds and other securities are left out; a missing rate or date stays empty | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-94 | XC-22 | positive | the add form with the list of the app | 1. Type INE002A. | the company shows | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-95 | XC-23 | negative | the phone has no connection | 1. Tap Fetch for INE002Z08143. | "Offline" and "No internet. Turn on Wi-Fi or mobile data."; the engine gets no lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-96 | XC-23 | negative | in turn: 502, 500, an answer that cannot be read, no engine | 1. Tap Fetch. 2. Change the ISIN. | "No answer" for the first (its countdown: TC-176, TC-180), "App error" for the others, each with its message; "App error" is gone after step 2 | widget | feature, regression · automated | critical |
| FEAT-009.TC-97 | XC-23 | negative | the lookup is on its way | 1. Change the ISIN. 2. The engine answers 502. | no failure shows | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-98 | XC-23 | boundary | the phone says connected, not connected, nothing or an error | 1. Ask the phone. | only "not connected" counts as offline | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-99 | XC-24 | positive | a 360 × 640 dp screen | 1. Open the keyboard. 2. Close it. | menu and plus button are gone, then the menu is back; the cursor stays; the first page of Watchlist has the plus button | widget | feature, regression · automated | critical |
| FEAT-009.TC-100 | XC-25 | positive | the form with an ISIN | 1. Press Tab twice. 2. Touch the screen. | the frame stands around the cross, then around Fetch; after step 2 it is gone | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-101 | XC-26 | positive | facts are shown | 1. Press long on the maturity date. 2. Tap Select all, then Copy. | the text is in the clipboard; no Share | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-102 | XC-27 | positive | the More menu is open | 1. Tap Close. | the sheet is gone; the list of all bonds is proven in TC-88 | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-103 | XC-28 | positive | the add form is open | 1. Tap LEDGER. | "COMING SOON" and one sentence | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-104 | XC-29 | positive | the state reads "Found" | 1. Look at the ISIN. | it shows once, in the field, with the clear letter forms | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-105 | XC-30 | boundary | 360, 412, 800 and 1280 dp | 1. Open the page. | the name starts 12 dp from the left edge and the bell ends 4 dp from the right edge; no overflow | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-106 | XC-23 | boundary | the phone says "not connected" once, then "connected" | 1. Tap Fetch for INE002Z08143. | one lookup, "Found"; no "Offline" | widget | feature, regression · automated | critical |
| FEAT-009.TC-107 | XC-25 | boundary | the frame stands around Fetch | 1. Scroll until Fetch is half behind the tabs. 2. Scroll it away. | the frame stays below the tabs; after step 2 there is none | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-108 | XC-29 | positive | the state reads "Found"; a screen reader is on | 1. Read the page in order. | the ISIN is read once | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-109 | XC-31 | positive | India Bond Info says "Unrated"; then an agency has a rating; then no website says a word | 1. Read the answer of the engine. | `unrated` is true, then false, then null | unit | feature, regression · automated | critical |
| FEAT-009.TC-110 | XC-32 | boundary | eleven bonds: a list of dates, today in the list, only old dates, no list, month ends, maturity in between, matured, at maturity | 1. Read the answer of the engine on 2026-12-24. | the first day of payment from today on, or the estimated one, never after maturity; none for the last cases | unit | feature, regression · automated | critical |
| FEAT-009.TC-111 | XC-31 | boundary | ratings AAA, AA-, A-(CE), BBB+, BBB-(CE), BB+, B, CCC+, CC, C, D | 1. Ask for the risk sign. | none for the first five, red for the others | unit | feature, regression · automated | critical |
| FEAT-009.TC-112 | XC-31 | positive | a government bond by ISIN and by issuer type, unrated and not secured | 1. Ask for the risk signs. | Unrated and Unsecured, as for a bond of a company | unit | feature, regression · automated | critical |
| FEAT-009.TC-113 | XC-31 | positive | unrated, not secured, pays at maturity on 30 Sep 2028 | 1. Tap Fetch. | the line with 3 risk signs, red and amber marks with their words; "None" in Rating Agency is red with a sign | widget | feature, regression · automated | critical |
| FEAT-009.TC-114 | XC-31 | boundary | rating BBB, then BB+ | 1. Tap Fetch for each. | no mark, then red | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-115 | XC-31 | negative | a rating of AA, secured, quarterly | 1. Tap Fetch. | no mark | widget | feature, regression · automated | critical |
| FEAT-009.TC-116 | XC-31 | boundary | pays at maturity, no maturity date | 1. Tap Fetch. | "All interest comes when the bond ends. No early warning." | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-117 | XC-32 | positive | monthly with a date of a website, then with an estimated date | 1. Tap Fetch for each. | "Next interest: 14 Jan 2027", then "Next interest: 30 Dec 2026 (estimated)" with an empty Interest Credit Day | widget | feature, regression · automated | critical |
| FEAT-009.TC-118 | XC-31 | boundary | 360 dp wide, 200 % letters, three risk signs | 1. Tap Fetch. | nothing is cut off | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-119 | XC-33 | positive | the English texts of the app | 1. Read the 23 locked messages. | each has exactly the approved words | unit | feature, regression · automated | critical |
| FEAT-009.TC-120 | AC-2 | positive | no website knows INE002Z08143 | 1. Type it. 2. Tap Fetch. | "Not Found" and "No bond website knows this ISIN. Check each letter and number." | widget | feature, regression · automated | critical |
| FEAT-009.TC-121 | XC-34 | positive | a website knows INE015X07125 | 1. Type INE015X07125. 2. Tap Fetch. | one lookup with this ISIN; "Found"; no "does not fit" message, no look-alike, "12 of 12" without "check"; the message is back after a change to INE015X07127 | widget | feature, regression · automated | critical |
| FEAT-009.TC-122 | XC-34 | negative | no website knows INE015X07125 | 1. Type INE015X07125. 2. Tap Fetch. | one lookup; "Not Found"; no "does not fit" message; the look-alike INE0I5X07125 | widget | feature, regression · automated | critical |
| FEAT-009.TC-123 | AC-5 | positive | the add form is open, no field has the cursor | 1. Tap Fetch. | the field message shows and the cursor stands in the ISIN field; 0 lookups | widget | feature, regression · automated | critical |
| FEAT-009.TC-124 | AC-1 | positive | the app and the real engine run; the websites are the saved answers of NSDL and India Bond Info | 1. Type INE002Z08143. 2. Tap Fetch. | "Found", the company, and the signs Unrated, Unsecured, At maturity | integration | feature, regression · automated | critical |
| FEAT-009.TC-125 | XC-23 | negative | as TC-124; one ISIN is unknown, one gets a changed page, one gets 429 from NSDL | 1. Fetch each. | "Not Found"; "Bond websites down. Tap Fetch again in {n} seconds."; "A bond website asked us to wait. …" | integration | feature, regression · automated | critical |
| FEAT-009.TC-126 | AC-8 | positive | as TC-124; the engine stopped and started again with a new key | 1. Tap Fetch. | "Found"; the app read the new key itself | integration | feature, regression · automated | critical |
| FEAT-009.TC-127 | XC-35 | positive | the real engine runs on its port | 1. Schemathesis sends generated requests made from the contract (seed 9). | no difference from the contract; 200, 400 and 401 were seen | integration | feature, regression · automated | critical |
| FEAT-009.TC-128 | XC-35 | negative | as TC-127 | 1. Send HEAD, OPTIONS, POST, PUT, PATCH and DELETE to both operations. | 405 with `Allow: GET` | integration | feature, regression · automated | critical |
| FEAT-009.TC-129 | XC-35 | boundary | as TC-127 | 1. Send seven values of Accept, two of them without JSON. | 406 for the two, 200 for the five | integration | feature, regression · automated | critical |
| FEAT-009.TC-130 | XC-35 | positive | as TC-127 | 1. Ask four addresses, with the right key and with a wrong one. | the three safety headers on all eight answers, no `Access-Control` header | integration | feature, regression · automated | critical |
| FEAT-009.TC-131 | XC-31 | negative | India Bond Info names a rating of CRISIL, CARE has another one: ten pairs, newer, older, same day, without a date | 1. Read the answer of the engine. | the lowest of the last two years shows with its website; one older than two years does not; the same for fourteen sets with the same day, no date and agencies stored as "Other" | unit | feature, regression · automated | critical |
| FEAT-009.TC-132 | XC-32 | negative | a bond with 0 % interest and a yearly cycle, with and without a list of dates; then 0.01 % | 1. Read the answer of the engine. | no next date for 0 %, a date for 0.01 % | unit | feature, regression · automated | critical |
| FEAT-009.TC-133 | XC-31 | negative | one website says secured, one says not secured, in both orders | 1. Read the answer of the engine. | not secured, with the name of the website that says so | unit | feature, regression · automated | critical |
| FEAT-009.TC-134 | XC-35 | negative | as TC-127 | 1. Ask for addresses with a double slash inside, a slash at the end, another letter case. | 404 for each | integration | feature, regression · automated | scheduled |
| FEAT-009.TC-135 | XC-31 | negative | every combination of three ratings out of 30 (five pairs of website and agency; AA or D; no date, old, new) | 1. Read the answer of the engine for each. | a "D" that is not in the Rating box stands in the line, or is replaced by its own agency; the shown rating has its own website and agency | unit | feature, regression · automated | critical |
| FEAT-009.TC-136 | XC-15 | negative | a fake website that drops the line for 2 s, 50 runs with random waits | 1. Ask the website. | it answers at the second or third try, within 6 s, in all runs | unit | feature, regression · automated | critical |
| FEAT-009.TC-137 | XC-37 | positive | a new caller of the websites | 1. Start it. | the certificates are read without making a file | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-138 | XC-31 | positive | a rating of D by ICRA; then an unrated government bond | 1. Tap Fetch for each. | Rating Agency has no mark for the first; "None" with the red mark for the second | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-139 | XC-36 | positive | no word on the rating; then an empty rating; then no word with an agency; then a rating of AA without an agency | 1. Tap Fetch for each. | both boxes "Not known" in amber with the message; then the name of the agency; then no mark | widget | feature, regression · automated | critical |
| FEAT-009.TC-140 | XC-36 | positive | a government bond without a word on the rating | 1. Tap Fetch. | "Not known" in both boxes with the message, as for a bond of a company | widget | feature, regression · automated | critical |
| FEAT-009.TC-141 | XC-15 | boundary | the line drops at the moment the answer is given | 1. Ask the website. | no wait and no second try | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-142 | XC-20 | negative | the facts of a doubtful ISIN show and a wait time of 5 s runs | 1. Tap the look-alike. 2. Wait 6 s. | the facts are gone at once and stay away; the wait goes on | widget | feature, regression · automated | critical |
| FEAT-009.TC-143 | XC-20 | negative | the engine answers with the facts of another ISIN | 1. Tap Fetch. | no facts; "The app had a problem. Please try again." | widget | feature, regression · automated | critical |
| FEAT-009.TC-144 | XC-15 | negative | fake India Bond Info cuts the line, in three ways | 1. Ask it. 2. Ask it again after 179 s and after 181 s. 3. Ask NSDL in between. | one call and no wait; no call after 179 s; an answer after 181 s; NSDL answers in between | unit | feature, regression · automated | critical |
| FEAT-009.TC-145 | XC-15 | boundary | fake India Bond Info is not reached, or is silent, without a cut | 1. Ask it. | three tries | unit | feature, regression · automated | scheduled |
| FEAT-009.TC-146 | XC-15 | negative | for each of the seventeen websites, an answer without one of its facts | 1. Run the check of the website test. | each missing fact is named, also a missing rating or missing news | unit | feature, regression · automated | critical |
| FEAT-009.TC-147 | XC-15 | negative | fake India Bond Info cuts the line | 1. Ask it twice. | two warnings in the log with its name: "line cut" and "left alone, not asked" | unit | feature, regression · automated | critical |
| FEAT-009.TC-148 | XC-15 | positive | the real websites; CDSL and CRISIL only by a person | 1. Run `make live-test`. | each website gives its data; a website that does not is a failed test with its name, the reason and the repair guide | manual | feature · manual only | critical |
| FEAT-009.TC-149 | XC-15 | negative | one fake website stays silent | 1. Look up INE002Z08143. | the answer comes without it; one warning in the log with its name: "no answer in time, left out" | unit | feature, regression · automated | critical |
| FEAT-009.TC-150 | XC-38 | positive | the saved answers of Bond Central for seven kinds of bond | 1. Read each. | rating, coupon, payment cycle, credit day, maturity, face value, security and listing are right for each | unit | feature, regression · automated | critical |
| FEAT-009.TC-151 | XC-38 | positive | the saved answers of both websites for the same five bonds | 1. Read both and compare. | both say the same | unit | feature, regression · automated | critical |
| FEAT-009.TC-152 | XC-38 | positive | only Bond Central answers for INE002Z08143; another agency gives the same grade later | 1. Join the answers. | "Unrated" and "Unsecured" are there and name Bond Central; with equal grades the newest agency shows | unit | feature, regression · automated | critical |
| FEAT-009.TC-153 | XC-38 | negative | an unknown bond; a fault 500; six changed pages; "Unrated" together with a rating | 1. Read each. | not found; a failure; a failure for each changed page; the rating counts | unit | feature, regression · automated | critical |
| FEAT-009.TC-154 | XC-39 | positive | the saved rating lists of NSE for eleven bonds | 1. Read each. | the newest rating of each agency with its day | unit | feature, regression · automated | critical |
| FEAT-009.TC-155 | XC-39 | negative | the list of NSE beside a newer rating of the same agency, beside India Bond Info, beside a low grade, and alone | 1. Join the answers. | the newer rating wins; the lowest agency shows; alone, the list gives the rating | unit | feature, regression · automated | critical |
| FEAT-009.TC-156 | XC-39 | negative | a withdrawn rating; two grades on one day; two agencies without a known name; a row of another bond | 1. Read each. | it does not count; the weaker grade counts; both stay apart; it is left out | unit | feature, regression · automated | critical |
| FEAT-009.TC-157 | XC-39 | negative | the rating list or the daily file fails, is silent or has changed | 1. Read the other one. | its facts are there; the failure is in the log; the bond is never called unknown | unit | feature, regression · automated | critical |
| FEAT-009.TC-158 | XC-40 | positive | 13 saved pages of the four websites | 1. Read each. | coupon, payment cycle, maturity, security and all ratings are right for each | unit | feature, regression · automated | critical |
| FEAT-009.TC-159 | XC-40 | negative | an unknown bond; a changed page; the page of another bond; a fault 503 | 1. Read each. | not found; a failure for each of the others | unit | feature, regression · automated | critical |
| FEAT-009.TC-160 | XC-40 | negative | the C of India Bonds and the older BBB of Grip and EZBond for INE04UP07162 | 1. Join the answers. | C; a seller fills only the empty fields | unit | feature, regression · automated | critical |
| FEAT-009.TC-161 | XC-40 | negative | India Bonds answers with its sign-in page | 1. Look up twice. | a failure "blocked", named in the log; no third call; no sample data; cookies are kept | unit | feature, regression · automated | critical |
| FEAT-009.TC-162 | XC-41 | positive | CRISIL says AA, CARE says A+; then a third agency that agrees; then a low grade | 1. Read the answer of the engine. | `agencyRatings` names each agency, the newest day first, on one day the lowest rating | unit | feature, regression · automated | critical |
| FEAT-009.TC-163 | XC-41 | negative | the same rating; AA and AA(CE); a rating of BBB- or better older than two years; one of BB+ or lower older than two years, alone, beside others, and beside a newer one of its agency with and without a day; exactly two years; a known agency beside one without a known name; two agencies without a known name; a weaker one without a day from a seller | 1. Read the answer of the engine. | `agenciesDiffer` is false for the same rating and for an old one; `agencyRatings` names both, without an old one replaced by a later day of its agency | unit | feature, regression · automated | critical |
| FEAT-009.TC-164 | XC-41 | positive | the engine answers with AA of CRISIL and A+ of CARE | 1. Tap Fetch. | the amber box "Agencies differ" with a row for CRISIL AA and one for CARE A+; Rating and Rating Agency stay | widget | feature, regression · automated | critical |
| FEAT-009.TC-165 | XC-41 | boundary | the agencies agree; then six different ratings with 200 % letters | 1. Tap Fetch. | the grey box "All ratings"; three rows and "and 3 more agencies" fit | widget | feature, regression · automated | critical |
| FEAT-009.TC-166 | XC-15 | negative | 400 random texts for each of the 11 readers of website texts, and every date form | 1. Read each text. | no reader breaks; each value is a possible one; each date form gives the same day | unit | feature, regression · automated | critical |
| FEAT-009.TC-167 | XC-15 | boundary | a rate of 100 and 100.01 %; three dates with gaps at both ends of each payment cycle; 4 of 5 and 3 of 4 payments on one day | 1. Read each. | the value inside the limit counts, the one outside does not | unit | feature, regression · automated | critical |
| FEAT-009.TC-168 | XC-30 | boundary | 320, 360, 412 and 800 dp with letters of 100, 130 and 200 %, and with 200 % the uneven way of Android 14 | 1. Type INE002Z08143, then two ISINs with the wide letters M and W, there also at 330 to 370 dp. | all 12 characters show; Fetch stands beside the field, or below it where both do not fit; no overflow | widget | feature, regression · automated | critical |
| FEAT-009.TC-169 | XC-32 | boundary | a bond that ends today, one that pays today, two known dates, and 400 random dates | 1. Work out the next interest date. | never a past date, never more than one cycle away; the newest known date counts | unit | feature, regression · automated | critical |
| FEAT-009.TC-170 | XC-42 | negative | "Withdrawn", "Suspended", "Rating Withdrawal", "Discontinued" and "WD" beside AA+; the saved real answer of India Bond Info with a withdrawn rating; a new rating after the end; India Bonds, CARE and whole documents of CRISIL and India Ratings with an ended row beside an older or a second one | 1. Read each. | no letters; the older rating of the same agency is gone; the new rating and the other agency stay | unit | feature, regression · automated | critical |
| FEAT-009.TC-171 | XC-42 | boundary | NSE says that the rating of CRISIL ended; other websites name an older one, one of the same day, one of a day later, one without a day, and one of CARE; the remarks "Not Withdrawn", "NotWithdrawn", "Non Withdrawn" and "No withdrawal"; "unrated" of one website beside an ended rating of the same or another website | 1. Join the answers. | the older one and the one of the same day are gone and "Not known" is told; the three others stay; a rating that is not withdrawn stays; the last one is "Not known", never "Unrated" | unit | feature, regression · automated | critical |
| FEAT-009.TC-172 | XC-42 | positive | a page of India Bonds with two agencies, whole and with the first rating missing; the names IND and Indus | 1. Read each. | each agency has its own rating; the broken page is refused as changed; IND is India Ratings, Indus is not | unit | feature, regression · automated | critical |
| FEAT-009.TC-173 | XC-43 | positive | a phone with Android 9, 10 or 11; the app is installed | 1. Open the app. 2. Press Back after 0.7, 1.5 and 2.5 s, and when the engine runs. 3. Open it again. 4. Fetch a bond. | each time the pages show, no start fault, no crash; the bond is found | manual | feature · manual only | critical |
| FEAT-009.TC-174 | XC-43 | negative | the app was unlocked and Android closed its page; then the same below the unlock window; then the old question is answered with yes | 1. Open the app again. | the lock page shows and asks again; the old answer opens nothing | widget | feature, regression · automated | critical |
| FEAT-009.TC-175 | XC-32 | boundary | the end date 31 Dec 9999 in six ways of writing, and the same with 2099; a yearly bond that ends in 9999 | 1. Read the date. 2. Join the answers. | 9999 is no date, 2099 is one; no maturity date and no next interest date | unit | feature, regression · automated | critical |
| FEAT-009.TC-176 | XC-44 | positive | the fake engine answers 502 | 1. Tap Fetch. 2. Read button and strip at 60, 59, 45, 2, 1 and 0 seconds. 3. Tap Fetch. | the same number in both, the ring at its share; no Try again; at 0 "Bond websites down. Tap Fetch again." and one new lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-177 | XC-44 | positive | the fake engine answers 429 with Retry-After 5 | 1. Tap Fetch. 2. Wait 5 seconds. | ring and number 5 to 1, the sentence of AC-7; at 0 Fetch works | widget | feature, regression · automated | critical |
| FEAT-009.TC-178 | XC-44 | negative | in turn: no connection, 500, Not Found, Found with older facts | 1. Tap Fetch. | no ring and Fetch works; Try again for the first two only | widget | feature, regression · automated | critical |
| FEAT-009.TC-179 | XC-44 | boundary | a countdown runs; the app sleeps 40 seconds, then 5 minutes; in a second run the phone clock goes back 1 hour | 1. Open the app again. | 19 seconds left, then Fetch works; the clock change adds no waiting | widget | feature, regression · automated | critical |
| FEAT-009.TC-180 | XC-44 | negative | a countdown runs and facts of an earlier Fetch show | 1. Tap the cross. 2. Type another ISIN. 3. Press the search key. 4. Wait until 0 and type again. | the countdown goes on, no lookup; the strip goes after step 4 | widget | feature, regression · automated | critical |
| FEAT-009.TC-181 | XC-44 | positive | "Remove animations" is on | 1. Tap Fetch; 502. | the number counts, no ring | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-182 | XC-44 | positive | a screen reader is on | 1. Tap Fetch; 502. 2. Read the semantics at 60, 59, 58, 1 and 0. | the sentence is announced at 60 and at 0 only; the button is "Fetch" and not the number | widget | feature, regression · automated | critical |
| FEAT-009.TC-183 | XC-44 | boundary | 412 dp and 320 dp, letters at 100 and 200 percent | 1. Measure the button before and during the countdown. | same size, not over the field, the ring of 38 dp inside | widget | feature, regression · automated | scheduled |
| FEAT-009.TC-184 | XC-20 | positive | a lookup is on its way | 1. Type another ISIN, or empty the field. 2. Type the first ISIN again, also in small letters or with spaces. 3. The engine answers Found. | "Found" with the facts; one lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-185 | XC-20 | positive | as TC-184 | 1. As TC-184. 2. The engine answers 502. | "No answer" and the countdown from 60 | widget | feature, regression · automated | critical |
| FEAT-009.TC-186 | XC-20 | positive | as TC-184 | 1. Away and back. 2. In turn: Not Found, 500, no connection. | each shows as usual; Try again for the last two | widget | feature, regression · automated | critical |
| FEAT-009.TC-187 | XC-20 | negative | as TC-184 | 1. Type another ISIN, or empty the field, or go back and away again. 2. In turn: Found, 502. | nothing of the answer shows, no countdown, Fetch works | widget | feature, regression · automated | critical |
| FEAT-009.TC-188 | XC-20 | negative | as TC-184 | 1. Away and back. 2. Press the search key. | Fetch is off, no second lookup | widget | feature, regression · automated | critical |
| FEAT-009.TC-189 | XC-44 | negative | the countdown stands at 50 | 1. Type another ISIN and the first again. 2. Tap the cross and type it again. | it neither starts again nor ends early | widget | feature, regression · automated | critical |
| FEAT-009.TC-190 | XC-44 | positive | the seven pictures of watchlist_fetch_countdown_steps.html; the engine answers 502 | 1. Fetch INE062A08413. 2. Type INE721A07NU1, INE354H07130 and INE062A08413, 15 seconds each. 3. Wait 5 minutes at 0. 4. Tap Fetch: in turn Found and 502. | 60, 45, 30, 15 in button, ring and sentence; at 0 Fetch works and no lookup starts by itself; then "Found" with its facts, or the countdown from 60 | widget | feature, regression · automated | critical |
| FEAT-009.TC-191 | XC-44 | positive | a countdown for INE062A08413 | 1. Type INE354H07130. 2. At 0 tap Fetch. | the lookup asks for INE354H07130 | widget | feature, regression · automated | critical |
| FEAT-009.TC-192 | XC-15 | boundary | a fake website that is down for 1, 10, 100 and 400 calls; one that is down after 100 good answers; two websites | 1. Ask each time. | at most one repeat for ten calls and two in reserve; good answers save up no more; each website has its own; without a repeat left a short wait goes to the app | unit | feature, regression · automated | critical |
| FEAT-009.TC-193 | XC-45 | negative | a call without a time limit, or without one of its four; a page without a reading time | 1. Send it. 2. Load the page. | (1) refused, nothing is sent; Fetch and the trading files use the same client. (2) the website is refused with the name of the missing setting | unit | feature, regression · automated | critical |
| FEAT-009.TC-194 | XC-45 | negative | the time plan with six planted mistakes | 1. Run `check_time_plan.py`. | the plan of the project has no problem; each mistake is named; a read waits 2 s for the database, a save 5 s | unit | feature, regression · automated | critical |
| FEAT-009.TC-195 | XC-45 | positive | the seventeen configuration files | 1. Compare them with `approved-hosts.json` and with the code. | the approved websites are exactly those that are used; no code names a website or an element of a page | unit | feature, regression · automated | critical |
| FEAT-009.TC-196 | XC-45 | boundary | the engine is not reached | 1. Fetch. 2. Read. 3. Read, and the second try gets no answer. | (1) one call, no repeat. (2) three tries inside 5 s. (3) the second try ends when the 5 s are over | unit | feature, regression · automated | critical |

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-1, TC-124 | TC-3 | TC-2 |
| AC-2 | TC-4, TC-120 | TC-5 | not applicable — the criterion has no range |
| AC-3 | TC-6 | TC-8 | TC-7 |
| AC-4 | TC-9 | TC-10 | not applicable — no range |
| AC-5 | TC-11, TC-123 | TC-14 | TC-12, TC-13, TC-47 |
| AC-6 | TC-15 | TC-16 | not applicable — no range |
| AC-7 | TC-17 | TC-19 | TC-18 |
| AC-8 | TC-20, TC-126 | TC-21 | not applicable — no range |
| XC-1 (SEC-01) | TC-22 | TC-37 | not applicable |
| XC-2 (SEC-03, SEC-12) | — | TC-23, TC-46 | not applicable |
| XC-3 (SEC-05, SEC-20) | — | TC-24 | not applicable |
| XC-4 (SEC-09) | — | TC-25 | not applicable |
| XC-5 (SEC-14) | — | TC-26 | not applicable |
| XC-6 (SEC-15) | — | TC-27 | not applicable |
| XC-7 (SEC-16) | — | TC-28, TC-36 | not applicable |
| XC-8 (SEC-18) | — | TC-29, TC-35 | not applicable |
| XC-9, XC-10, XC-11 (accessibility) | TC-30, TC-31, TC-32 | not applicable — no input to reject | not applicable |
| XC-13 (audit) | TC-33 | not applicable | not applicable |
| XC-14 (performance) | — | — | TC-34 |
| XC-15 (reliability) | TC-38, TC-148 | TC-39, TC-136, TC-144, TC-146, TC-147, TC-149, TC-166 | TC-40, TC-141, TC-145, TC-167, TC-192 |
| XC-16 (clear) | TC-41, TC-42 | TC-43 | TC-44 |
| XC-17 (capitals) | TC-45 | not applicable — other characters stay as typed and AC-5 refuses them | TC-76 |
| XC-18 (corrections) | TC-48, TC-53, TC-54, TC-66, TC-67, TC-71, TC-81, TC-82 | TC-49, TC-50, TC-62, TC-72, TC-85 | TC-51, TC-52, TC-68, TC-69, TC-70, TC-83 |
| XC-19 (live check) | TC-56, TC-59, TC-65, TC-75 | TC-55, TC-58, TC-64, TC-74, TC-80 | TC-57, TC-63 |
| XC-20 (changed ISIN) | TC-61, TC-184, TC-185, TC-186 | TC-60, TC-142, TC-143, TC-187, TC-188 | not applicable |
| XC-21 (company) | TC-77, TC-84 | TC-78, TC-79 | TC-73 |
| XC-22 (bond list) | TC-87, TC-88, TC-89, TC-94 | TC-90, TC-92 | TC-86, TC-91, TC-93 |
| XC-23 (failures) | TC-9 | TC-95, TC-96, TC-97, TC-125 | TC-98, TC-106 |
| XC-24, XC-27, XC-28, XC-29 (screen) | TC-88, TC-99, TC-102, TC-103, TC-104, TC-108 | not applicable — no input to reject | not applicable |
| XC-25, XC-30 (keyboard, wide screen) | TC-32, TC-100 | not applicable — no input to reject | TC-105, TC-107, TC-168 |
| XC-26 (copy) | TC-101 | TC-101 | not applicable |
| XC-31 (risk signs) | TC-109, TC-113 | TC-112, TC-115, TC-131, TC-133, TC-135, TC-138 | TC-111, TC-114, TC-116, TC-118 |
| XC-32 (next interest) | TC-117 | TC-132 | TC-110, TC-169, TC-175 |
| XC-33 (locked words) | TC-119 | not applicable — no input to reject | not applicable |
| XC-34 (doubtful ISIN) | TC-121 | TC-122 | TC-12, TC-14 |
| XC-35 (contract kept) | TC-127, TC-130 | TC-128, TC-134 | TC-129 |
| XC-36 (rating not known) | TC-139 | TC-140 | TC-118 |
| XC-37 (storage) | TC-137 | not applicable — no input to reject | not applicable |
| XC-38 (backup of India Bond Info) | TC-150, TC-151, TC-152 | TC-153 | TC-150 |
| XC-39 (ratings told to NSE) | TC-154 | TC-155, TC-156, TC-157 | TC-156 |
| XC-40 (four more websites) | TC-158 | TC-159, TC-160, TC-161 | TC-160 |
| XC-41 (agencies differ) | TC-162, TC-164 | TC-163 | TC-165 |
| XC-42 (ended ratings) | TC-172 | TC-170 | TC-171 |
| XC-43 (app opened again) | TC-173 | TC-174 | TC-173 |
| XC-44 (countdown) | TC-176, TC-177, TC-181, TC-182, TC-190, TC-191 | TC-178, TC-180, TC-189 | TC-179, TC-183 |
| XC-45 (waiting times) | TC-195 | TC-193, TC-194 | TC-196 |
| XC-12 | none — no personal data, nothing to test | — | — |

Known coverage gaps: none — every criterion has at least one case.

### Results

| TC | Status | Environment | Date | Tester | Defect |
|---|---|---|---|---|---|
| TC-1 … TC-29, TC-31, TC-33 … TC-45, TC-47 … TC-147, TC-149 … TC-172, TC-174 | pass | the commit of spec 0.50.0 · engine tests on Python 3.13, app tests with flutter test | 2026-12-25 | Claude (automated run) | — |
| TC-175 | pass | the commit of spec 0.52.0 · engine test on Python 3.13; before the repair it failed | 2026-12-26 | Claude (automated run) | issue 523, repaired |
| TC-176 … TC-191 | pass | the commit of spec 0.56.0 · app tests with flutter test | 2026-12-26 | Claude (automated run) | — |
| TC-192 … TC-196 | not run | GitHub, engine tests and app tests | — | — | — |
| TC-32, TC-46 | pass | Android 16 emulator, profile build; the still mark of TC-32 by the widget test of XC-11 | 2026-12-24 | Claude (by hand) | — |
| tablet size, 200 % letters, back movement, 4 GB of memory | pass | Android 16 emulator with 4 GB, 1600 × 2560 at 320 dpi, test app: every fact shows; the letters at 200 % cut the ISIN, repaired and looked at again there (TC-168); 0 crashes, 187 MB | 2026-12-25 | Claude (by hand) | — |
| line cut and app stopped during a Fetch | pass | phone 1dffcaf1 and the Android 16 emulator: "Offline" with its message, then a new Fetch finds the bond; after a stop the app opens and fetches again | 2026-12-25 | Claude (by hand) | — |
| time of a real Fetch | pass | phone 1dffcaf1: five Fetches in 4.3 to 18.9 s, limit 30 s | 2026-12-25 | Claude (by hand) | — |
| TC-173 | pass | phone 1dffcaf1, Android 10, test app 3147: 7 of 7 times the pages show, then INE476A08092, INE04UP07162 and INE002Z08143 are found; before the repair the start fault showed each time | 2026-12-25 | Claude (by hand) | — |
| lock after Back, Home and a cancelled password (XC-43 (2)) | pass | phone 1dffcaf1, Android 10: the real app shows "App locked" after a cancelled password, on a fresh start and opened again; a test build whose lock says yes once shows it after Home and after Back, on the screen and in the list for the screen reader | 2026-12-25 | Claude (by hand) | — |
| rules broken on purpose | pass | 155 small changes in the rules of the joined answer: the tests catch 151; the other 4 change no result | 2026-12-25 | Claude (by program) | — |
| TC-95 on a device | pass | phone 1dffcaf1, profile build, Wi-Fi off: "Offline" with its message | 2026-12-24 | Claude (by hand) | — |
| drawing on a device | pass | phone 1dffcaf1, log 09:21:42.780: "Using the Impeller rendering backend (Vulkan)" | 2026-12-24 | Claude (by hand) | — |
| process stopped by Android (§3 row 22), size changes (XC-30) | pass | Android 16 emulator, profile build | 2026-12-24 | Claude (by hand) | — |
| XC-31 with a real Fetch | pass | phone 1dffcaf1, INE002Z08143: Unrated, Unsecured, At maturity | 2026-12-24 | the Developer | — |
| XC-31 and XC-36 with a real Fetch | pass | phone 1dffcaf1, test app (CDSL and CRISIL off), INE002Z08143: Unrated and None in red; with India Bond Info switched off: Not known in both boxes with its message | 2026-12-25 | Claude (by hand) | — |
| XC-20, XC-29 and XC-36 with a real Fetch | pass | phone 1dffcaf1, test app (CDSL and CRISIL off): the ISIN shows once; after one character is deleted every fact is gone; India Bond Info cut the line at that time and "Not known" showed | 2026-12-25 | Claude (by hand) | — |
| XC-31 to XC-34, AC-2 and AC-5 by hand | pass | phone 1dffcaf1: the Developer was given seven ISINs with the expected result and answered "all good now" | 2026-12-24 | the Developer | — |
| scrolling (form, bond list) | pass | phone 1dffcaf1, 60 Hz: 1,083 frames, median 16.7 ms, 99 of 100 under 39 ms, longest 39.1 ms (limit 100 ms) | 2026-12-24 | Claude (by hand) | — |
| memory with a real Fetch | pass | phone 1dffcaf1: highest 227 MB since the start of the app | 2026-12-24 | Claude (by hand) | — |
| 16,000 requests in 25 s, 3 at once, saved answers | pass | computer, Python 3.13: 0 answers with a 5xx status; 95 of 100 under 11 ms; memory between 78 and 86 MB, no growth | 2026-12-24 | Claude (by program) | — |
| 30 minutes of use, Wi-Fi off | pass | phone 1dffcaf1, release build of f262456f, app lock on: 438 rounds of typing, clearing and scrolling in one session; memory between 106 and 119 MB, no growth; 0 crashes | 2026-12-25 | Claude (by program) | — |
| update from 2.4.0 | pass | Android 9 emulator, release build of f262456f over a build of 2.4.0 with the same key: 57,300 rows of test data unchanged, database 1 to 2, a checked copy made first, the app lock still asks | 2026-12-25 | Claude (by program) | — |
| app file | pass | release build of f262456f: 0 keys inside (gitleaks); 66 native files aligned to 16 KB | 2026-12-25 | Claude (by program) | — |
| XC-31, XC-32 against India Bond Info | pass | three real bonds: unrated; quarterly 28 Jan 2027; monthly 12 Jan 2027 | 2026-12-24 | Claude (by hand) | — |
| TC-30 | retired, not run | retired by the Developer, 2026-12-28, issue #504 | — | — | — |

The traceability matrix row of FEAT-009 points to these cases; a run updates this table and the matrix in the same change. When a criterion changes, its cases are marked "reassess" here before the next sign-off.

### Exploratory charter

Not required: FEAT-009 is risk class Normal; the Test Plan §9.10 charter applies to high-risk features.

## 9. Open questions, assumptions and decisions

### Open questions

None blocking. No question stops this spec's approval.

### Decision log

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-12-19 | the PM (Claude) for the Developer, PROVISIONAL | Labels follow the locked board: "Found (NSDL/BSE)", "Checking". | the board is locked (DC-014); from contract 0.6.0 the answer also names the website of each fact, which the board does not show |
| 2026-12-19 | the PM (Claude) for the Developer, PROVISIONAL | Fetched facts and official bond facts are told apart. | `createBond` accepts Company but refuses the official bond facts (DBC-28) |
| 2026-12-19 | the PM (Claude) for the Developer, PROVISIONAL | After a 401 the app re-reads the nonce and sends exactly once more. | the contract client action of `authRequired` |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | Replaced on 2026-12-23 by the next row. The lookup of this feature asks one source, NSDL, through the shared source gateway; the other sources and the choice of the winning value per fact come with FEAT-237 Fetch merge. §3 row 18 is met here as "a fact NSDL did not return shows —"; its two-source case is tested again in FEAT-237. | FEAT-237 owns the merge of the sources (feature inventory); NSDL is the identity source with the saved live answer (§8) |
| 2026-12-23 | the Developer: "All the 12 websites need to work", each as a separate engine, and "Proceed." (joining the answers) | All twelve websites are built here as separate engines, and the lookup joins their answers. For each fact the first website in the approved order that has it wins: India Bond Info, NSDL, CDSL, NSE, BSE, CRISIL, Acuite, ICRA, CARE, India Ratings. FEAT-237 keeps the saving side: the history and the flag for ratings that differ. | one website alone does not give every fact, and one failure must not stop the app |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | RBI and SEBI are not asked in a lookup: they publish news, not the facts of one bond. The alerts use them. | the answer of `lookupIsin` has no field for news |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | The rating shown is the bond's own. For one agency the newer date wins. A rating an agency gives only for the whole company (CARE, ICRA) is not shown as the bond's rating. | a company rating can differ from the rating of one bond |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | "Not Found" needs the answer of NSDL, the register of every ISIN. When NSDL did not answer and no other website knows the bond, the state is "Offline", never "Not Found". | a failed website must not look like a missing bond |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | Once one website has found the bond, the others get 20 seconds from the tap; what arrives later is left out. | the owner does not wait 30 seconds for one silent website |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | The answer of `lookupIsin` carries `isinLocked` false; the app shows the ISIN as a locked chip on "Found (NSDL/BSE)" by itself (FR-008). | the contract: `isinLocked` turns true when the form applies the answer (`applyLookup`, FEAT-012) |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | `duplicateInWatchlist` is true when the ISIN is already on the watchlist at any broker, and `existingBroker` names that broker; it is null on Not Found. Whether the broker is the same is decided by the form with its broker field (FEAT-011's banner). | `lookupIsin` takes no broker, so the engine cannot compare brokers; the contract allows null |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | The app's ISIN check includes the check digit; the engine keeps the contract pattern. | FE-D-14 (the Developer, 2026-12-22) says the app's own check refuses a wrong check digit; a stricter engine check would tighten the contract (§12) |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | The wait message counts down: N is the seconds left, "1 second" at the last second, and Fetch stays disabled until the wait ends. | FR-006 says "with the seconds left"; the AC-7 text is the message at the moment of the answer (audit FEAT-009-S79, Kimi) |
| 2026-12-23 | the tech lead (Claude) for the Developer, PROVISIONAL | TC-28 checks the engine's request check of `createBond` directly (an official bond fact in the body is a 400 `validationError`); the full POST /bonds call is tested again when FEAT-021 adds the route. | `createBond` is built by FEAT-021 Source Note + Save + chips; the refusal rule (additionalProperties false) is the contract's |
| 2026-12-24 | the Developer, trying the form at Stop 1 | The ISIN is in capitals while it is typed. | an ISIN has no small letters |
| 2026-12-24 | the Developer, trying the form at Stop 1 | The form gets a way to clear it. Built as a cross in the ISIN field; it is absent while a lookup runs, because one lookup runs at a time (AC-6). The locked board has no cross and is not edited (FE-S-25). | the owner can change their mind |
| 2026-12-24 | the Developer, trying the form at Stop 1 | Replaced in part on 2026-12-26 by the last row of this table: Target Invested is hidden. Hide amounts does not touch the add form: Coupon and Face value are public facts. It hides the amounts of the owner, which come with the purchase forms (FE-S-27, SEC-03). | the real value of the bond is no secret |
| 2026-12-24 | the tech lead (Claude) for the Developer, PROVISIONAL | The app accepts every valid ISIN and not only those that start with INE: companies have INE, bonds of the central government IN0, bonds of the states IN1 to IN4 (examples from the lists of RBI). | the check digit already refuses a typing error |
| 2026-12-24 | the Developer, 2026-12-20 (FE-S-23), written into this spec now | The owner can take screenshots; only the recent-apps preview is hidden (XC-2). | the earlier text of XC-2 said Android blocks them |
| 2026-12-24 | the Developer, after trying INE015X07125 more than six times at Stop 1 | The app names the wrong character. It offers the ISINs that differ by one look-alike; the owner taps the right one. Measured with 137 real ISINs and 714 slips: the right one was always offered, among at most four. | the bond is INE0I5X07125: a letter I that looks like a number 1 |
| 2026-12-24 | the Developer: "yes. proceed" | The ISIN is checked while it is typed, and red shows only where a fixed rule is broken: places 1 and 2 are IN, place 3 is A to G or a number, place 12 is a number. Places 4 to 11 take letters and numbers, so a mistake there shows at the 12th character. The app takes only Indian ISINs, because all twelve websites are Indian; the engine keeps the contract pattern. | a warning that comes too early or is wrong confuses the owner; the public notes on the register of NSDL name the issuer types |
| 2026-12-24 | the Developer: "yes proceed", after audit E18 (Kimi and AGY, 120 typed ISINs) | The app holds a list of 7,211 Indian bond companies. It shows the company at the 7th character, warns in orange at an unknown company or security type, and offers only ISINs of a real form. Red shows only for fixed rules. Not built: a long tip with all look-alikes, and guesses for any other wrong character. The list comes from the public data set india-isin-data (CC0) and is renewed with each release. | measured with 267,859 real ISINs: 0 refused; the right ISIN is offered for one look-alike in 100 %, two neighbours 98 %, two look-alikes 94 %, one too much 100 %, one missing 72 % |
| 2026-12-24 | the Developer: "all good" | Stop 1: the Add Bond form is approved, with the company name, the warnings and the corrections. | tried by the Developer on the phone; the Full testing step starts |
| 2026-12-24 | the Developer: "the user can select directly" and "yes" to the five points | After the 7th character the app lists the bonds of the company; one tap fetches. The list stands under the field, five first, matured bonds left out. It holds 28,958 company bonds of india-isin-data (CC0), about 180 KB, renewed with each release; government bonds have no company code and are not in it. | 78 % of the companies have at most three bonds, 94 % at most ten; the largest has 2,089 |
| 2026-12-24 | the Developer: "all good" | The bond list of a company is approved. | tried on the phone |
| 2026-12-24 | the Developer: "Proceed your recommendation", after audit E19 (Kimi and AGY, front-end checklist) and a report of now and after | Three short failure messages in place of one, and Try again everywhere; the error goes when the ISIN is changed; menu and plus button hide while typing; a frame for a hardware keyboard; ₹ with a space; Close in both sheets; facts can be copied; simpler words; COMING SOON on LEDGER; clear signs in the locked chip. On the locked board "Found (NSDL/BSE)" is now "Found", "NSDL Fetch" is "Fetched facts" and "IMMUTABLE" is "Cannot be changed"; capitals and thin lines stay. The app reads whether the phone is connected (permission ACCESS_NETWORK_STATE). | Fetch asks ten websites, so the old words were not true; Apple and Google ask for messages of at most two lines that name the way out |
| 2026-12-24 | the Developer: "that is very dangerous" and "first implement", after research | Risk signs in the existing colours: red for Unrated, BB+ or lower and Unsecured, amber for BBB and for At maturity; a line under "Found" counts them. The next interest date shows, "(estimated)" when the engine works it out. The Developer gives feedback after trying it. | SEBI asks for a colour scale (Credit Risk-o-Meter, 7 October 2026) and "unsecured" in bold red on listed bonds; it says nothing on unrated bonds. At maturity is amber: it gives no early warning, but says nothing about the company. "Danger" stays the word for a missed payout or a lowered rating |
| 2026-12-24 | the Developer: "again, we don't want to edit" | Clearer words for 11 messages, a new message under "Not Found", and the words of 22 messages are locked. The messages for "No answer" and "App error" keep their words. A rating of BBB has no mark any more. | compared side by side (now and recommended) with the checklist rows 1.3, 1.4, 2.1 and 6.1 of Content and the glossary |
| 2026-12-24 | the Developer: "what if that one is correct? So we need to allow the user to type it and record and lock this in the documentation" | Locked: a doubtful ISIN is allowed. The app warns, never blocks; the bond websites decide. This replaces the part of FE-D-14 that let the app refuse a wrong check digit. The contract and the engine stay as they are: they check the form only. A change needs the yes of the Developer. | the check digit is a calculation; it cannot tell whether a website knows the bond |
| 2026-12-24 | the Developer: "We need to follow the checklist. We don't want to keep very vague detail or lengthy detail" | The message of a doubtful ISIN names the rule that is broken and both ways out. Red messages get an icon and the full width. One warning shows at a time, red first. | front-end checklist, Forms 3.3 (state the rule; icon and text) and Content 2.1; "App error" keeps its general text by the choice of the Developer (Content 6.1) and the check while typing stays by the choice of the Developer (Forms 3.13) |
| 2026-12-24 | the tech lead (Claude) for the Developer, PROVISIONAL, after audit E21 (Kimi and AGY: PASS-WITH-MINORS, security PASS) | When websites disagree about a danger, the warning wins (XC-31 (7)). Before, the agency named by India Bond Info, NSDL or CDSL hid a newer "D" of another agency. Without a danger the first website in the fixed order still wins, also for the interest date. | a hidden danger costs money, a warning too much costs a second look |
| 2026-12-24 | the tech lead (Claude) for the Developer, PROVISIONAL, after audits E22 and E23 (E23: Kimi and AGY PASS-WITH-MINORS, 0 real findings) | Of two ratings of the same day the weaker one shows, also when both are good ones. The final audit of the feature is closed. | both auditors searched more than 300,000 combinations; no danger was hidden |
| 2026-12-25 | the Developer: "talkback add as comming soon" | The walk with TalkBack (TC-30) comes after this release and does not hold Stop 2. XC-9 stays in the spec; the automatic checks (TC-31, TC-32) stay. | the owner decides the order; until the walk is done nobody has proven by hand how the form sounds |
| 2026-12-25 | the Developer: "Rating agency also … on alert"; "remove the auto tag because that is annoying"; on the page with now and recommended: "Rating unknown. Yeah, that is good. And also no rating agency" | Rating Agency is red with an unrated bond (XC-31). No tag stands beside a fetched fact; the tap on it (FE-S-21) goes with it. A rating nobody told reads "Not known" in both boxes (XC-36). | on 2026-12-25 India Bond Info cut the line for more than a minute, and an unrated bond looked safe |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL | The waits between the three tries are longer (XC-15 (4)). They do not bridge a longer cut; then XC-36 speaks. A test build is a separate app, "TEST Bond Alert" (`.test`), with a TEST ribbon, beside the real one. | before, three tries ended within 2 s; the Developer took a test build for the real app |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL, after audit E24 (Kimi and AGY: PASS-WITH-MINORS, 0 real findings) | The repairs at Stop 2 are closed: no wait after the answer, an empty rating reads "Not known", TC-136 checks the shipped waiting time. | both auditors tried every combination of rating, agency, issuer type and ISIN and found no unmarked danger |
| 2026-12-25 | the Developer: "we don't need this one because we already know what ISN they are typing", then "remove" | The line "ISIN (Locked)" and "Cannot be changed" are gone. The facts go as soon as the ISIN changes, so facts always belong to the ISIN in the field. The features that save the bond (FEAT-012, FEAT-021) take the ISIN of the answer. | the ISIN stood twice; the line was the only sign of whose facts stayed after a change. A change by mistake costs one more Fetch |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL, after audit E25 (Kimi: PASS, 0 findings; AGY: PASS-WITH-MINORS, 0 real findings) | An answer for another ISIN than the one asked for is refused (XC-20 (4)). The audit of the repairs at Stop 2 is closed. | the engine does not do it today; without the locked line nobody would see it |
| 2026-12-25 | the Developer: "first fix this engine", saving "is as a different feature number"; "identify and fail and throw the error"; the tech lead (Claude) for the Developer, PROVISIONAL | After a cut line India Bond Info is left alone for 3 minutes (XC-15 (5)). The engine stays; no framework. Saving the answers of the websites (DBC-13, DBC-14, DBC-32, changed 2026-12-26 to "Only What the Owner Keeps", FEAT-237) and the clearing at midnight get their own feature; until then a lookup saves nothing. A test file asks the real websites and fails without data (XC-15 (6)). | India Bond Info has a protection wall; Scrapy was cut at the same moments as the engine (3 of 3 each); in both cuts on the phone all three tries failed |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL, after the Developer ran `make live-test PERSON=1` | Eleven of the twelve websites gave their data, CDSL, CRISIL and India Bond Info included. Acuité gave no answer within 30 s and its test failed, as intended. The waiting time of a Fetch stays at 20 s; a website left out for that reason is named in the log (XC-15 (6)). | the same page of Acuité took 7, 24 and 27 s; a longer wait would hold every Fetch |
| 2026-12-25 | the Developer: "we need an alternative for India bond info … because rating is most important thing"; "Yes, add." | Bond Central (bondcentral.in) is the 13th website and the backup of India Bond Info (XC-38, CR-025, ADR-0014, CR-API-21). The merge order is India Bond Info, Bond Central, NSDL, CDSL and then as before. | the Fetch no longer hangs on one website with a protection wall; Bond Central lacks part of the bonds and names one agency, so the rating agencies stay |
| 2026-12-25 | the Developer: "Okay, add that one."; "Could you make it work India bonds"; "we need Grip, GoldenPi, EZBond … and also database contract"; the sign-in rule: the tech lead (Claude) for the Developer, PROVISIONAL | NSE gives its rating list (XC-39). India Bonds, Grip, EZBond and GoldenPi are the websites 14 to 17 (XC-40, CR-026, ADR-0015, CR-API-22). The Developer knows that the terms of India Bonds, Grip, EZBond and NSE forbid automatic reading. The login of India Bonds is respected: one bond is free, then the website is left alone. | rating is the most important fact; on 2026-12-25 the engine found a rating for 16 of 16 bonds chosen by chance without India Bonds, India Bond Info, NSDL, CDSL and CRISIL |
| 2026-12-25 | the Developer, on the page with today and new: "that one is a good idea, add this one."; the two-year limit: the tech lead (Claude) for the Developer, PROVISIONAL | When the agencies differ, one amber line names the rating of each (FR-026, XC-41, FE-S-39, CR-API-23). A rating older than two years does not count. | the owner saw one rating and did not know of a weaker one; an old rating would give a false alarm: 20 real bonds gave none |
| 2026-12-25 | the Developer: "we have added a lot of new things that was not in the document … So we need to update all the things."; the tech lead (Claude) for the Developer, PROVISIONAL | The functions added after Stop 1 are product requirements now: WL-C15 to WL-C28 and DS-07 in the PRD, each with a test case and a row in the RTM. WL-C3, WL-C5, WL-C6, WL-C14, WL-X1 and DS-06 say what the Developer decided. The test plan has §9.1 for this feature. | the PRD, the test plan and the RTM knew only the first idea of the form |
| 2026-12-25 | the Developer: "what if we don't have the clear PRD number … So for that we need to have the GitHub action"; the tech lead (Claude) for the Developer, PROVISIONAL | A check on every pull request (`config/scripts/check_tracking.py`, workflow `tracking-check`) refuses a function without its requirement, test case and test numbers. XC-24, XC-27 to XC-30, XC-35 and XC-37 have their requirement numbers now. | 15 functions were built before the PRD knew them |
| 2026-12-25 | the Developer: "check fully. After that, auditor will start"; the tech lead (Claude) for the Developer, PROVISIONAL | Tests that waited for the full testing step ran. They found two faults, both repaired: a date that does not exist in a news feed stopped its reader, and 200 % letters cut the last character of the ISIN. Fetch stands below the ISIN field where both do not fit side by side; at normal letters on 360 dp and wider nothing moves. | the checklists named these tests as open |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL | The first repair of the cut ISIN did not work on Android 14 and newer, which enlarge small letters more than large ones. The width is now worked out from the size of the letters in the field. | seen on the Android 16 emulator; the first test used even letters |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL, after audit E26 (Kimi: FAIL, 1 real finding; AGY: FAIL, 3 real findings) | A rating that has ended does not show (XC-42, WL-C29). India Bonds never gives a rating to the wrong agency. The line "Agencies differ" stays as built and its rule is written exactly (XC-41 (4), WL-C26): both auditors read the old text as "hide the line when the shown rating is old or an agency has no known name". | a withdrawn rating looked valid; hiding the line would hide a weaker rating from the owner |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL, after the first report of audit E27 (AGY: FAIL, 1 real finding) and a test on the phone | Every reader names a rating that has ended, India Bonds, CARE, CRISIL and India Ratings too (XC-42). The page of the app and the engine stay together as long as the app process lives (XC-43). | on Android 9 to 11, Back closes the page and the engine stays: the app opened again showed "The app could not start", because the one-time key of the engine was lost with the page |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL, after audit E27 (Kimi: FAIL, 1 real finding) | A website that says "unrated" and also names a rating that has ended gives "Not known", not "Unrated" (XC-42 (5)). | "Unrated" tells the owner that no agency ever rated the bond |
| 2026-12-25 | the tech lead (Claude) for the Developer, PROVISIONAL, after audit E28 (AGY: PASS-WITH-MINORS, 0 real findings) | An ended rating on one website stops the "Unrated" of every website (XC-42 (5)); only the newest question of the lock can open the app (XC-43 (2)). | one website can say "unrated" while another one tells that the rating ended |
| 2026-12-25 | the Developer: "Then check our feet 009 are fully completed. If yes, then we will merge"; the tech lead (Claude) for the Developer, PROVISIONAL, after audit E28 (Kimi and AGY: PASS-WITH-MINORS, 0 real findings) | The feature is complete and goes into `feat`. Not changed: the Unlock button waits as long as the unlock window of Android gives no answer (Kimi, minor). | a second question beside an open one would throw away the right password of the first one; closing the app and opening it again asks anew |
| 2026-12-26 | the Developer: the personal amounts of the investor are hidden (exact words in the lock record of 0.53.0) | Hide amounts also hides the owner's own amounts in the add form: Target Invested shows ₹ •••• while the cursor is not in it, and Value per unit is hidden too; a screen reader says "hidden". Planned Quantity, Coupon and Face value stay readable (FE-S-27, SEC-03; built with FEAT-018 and FEAT-019, tests FEAT-018 TC-14 to TC-17). | the target is the money of the owner; Coupon and Face value are public facts |
| 2026-12-28 | the Developer: "TalkBack - We are going to retried this feature, we are not going to use this one." | XC-9, XC-29 (2), XC-44 (7) and TC-30 are retired; NFR-UX-006 and IR-011 leave the header. The automatic tests of spoken names keep running, nothing requires them. | the owner is the only user and does not use it |
| 2026-12-26 | the Developer: "Yeah, design is good. And we need to update the RTM features list and everywhere documents and update the app." | When no website answers, Fetch counts 60 seconds down in its own button and the strip names the same number; the strip has no Try again. A 429 uses its own seconds and the same ring. FE-D-24, WL-C33, XC-44. | "Wait a minute" gave no sign when the minute was over, and Try again could be tapped at once |
| 2026-12-27 | the Developer: "Lock this design and move to our folder as per the folder structure first." (FE-D-32) | The box of the agencies takes the place of the amber line of XC-41, with month and year. Offline keeps Try again, and the agency "None" of an unrated bond keeps its red mark: the board was incomplete at these two places. | one picture for the whole form; FEAT-240 builds it |
| 2026-12-27 | the Developer | One rule for every bond, no exception for government bonds. | `We will have common rules for everything, government, private. We don't want to give partiality. Everything treated as the same, the same rule, same logic.` |

### Assumptions

1. We assume the public sources stay reachable without sign-in and keep their answer shape, because the integration design reads them as public pages (assumption A6). If that is not true, §3 row 13 (layout change) and the source gateway must be revisited.
2. We assume the saved fixture `nsdl_web_api_ine002z08143.json` shows the live NSDL answer shape, because it was recorded from the live source for the integration design. If that is not true, the §8 cases that use it must be revisited.

### Unknowns

None open: this spec holds no clarification marker (README §12 rule 10), and no unknown can change the architecture, a security boundary, the cost or a criterion. The one technical unknown — the source answer shape — was checked against the saved live answer (the fixture above).

### Boundaries for the builder

1. Do not change `lookupIsin`, `createBond` or any contract file beyond CR-API-19 — the contract is locked; a needed change is a contract change request first.
2. Do not add a table, column or migration beyond CR-024, CR-025 and CR-026 — the schema is locked.
3. Do not touch the locked board or another feature's screens (DC-014).
4. Do not add a package without the adoption rule (security design, CR-SEC-03).
5. Do not let the shell read `bonds.db` (SEC-01).

## 10. Review record

### Review record

| Field | Value |
|---|---|
| Spec version reviewed | 0.8.1 (lock record `docs/planning/locks/FEAT-009-v0.8.1.json`) |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0 |
| Reviewers by role | AGY — tester and security reviewer; OpenCode — developer reviewer; the Developer — product owner (PROVISIONAL, final at step 6.2). No designer: the feature changes no screen (the board is locked). |
| Where | the feature-spec audit records `docs/reviews/requirements/feature-spec-batch01.json` … `batch07.json` and their pull requests into `feat` |
| In review → verdict | 2026-12-19 → 2026-12-19 (within the 2 working days) |
| Outcome | approved with conditions |
| Rationale | every review item below passes; two conditions remain that need the Developer, none of them changes a criterion |
| Open risks | a source changes its page layout — accepted risk, owner the Developer (§3 row 13) |
| Conditions and deadlines | (1) the success measure and its review date (OQ-13) — before the requirements baseline, step 4.3; (2) the builder confirms every FR is buildable — at step 6.2 |
| Follow-ups | the how-to article "How to Fetch the facts of one ISIN" ships in the feature's pull request |

### Review items

| Item | Status | Note |
|---|---|---|
| Clarity | pass | terms defined once; exact copy; no slash or vague word (lint) |
| Completeness | pass | every step has its error path; screen states, edges and limits written (§3, §5, §6) |
| Consistency | pass | one 401 rule; labels as the board; fetched versus official bond facts; contract and business rules agree |
| Correctness | pass | every number has its source (30 s ADR-BE-0004, 30 calls a minute DS-05, 12 characters Isin) |
| Testability | pass | 174 cases, each for one criterion (§8) |
| Scope | pass | one problem; seven named non-goals |
| Contracts and data | pass | contract 0.6.0 (CR-API-19, CR-API-20, CR-API-21, CR-API-22, CR-API-23: marked breaking, new required fields in the lookup answer; app and engine ship in one file) and database version 2 (CR-024, additive) (§12) |
| Release safety | pass | roll forward, health signals, guardrails written (§12) |
| Dependencies | pass | the sources (owner the Developer; fallback: a failure message with Try again and the facts kept); FEAT-200 unaffected (§4) |

## 11. Four-layer outline

- **Front end:** page Watchlist, locked board `design/frontend/stitch/confirmed/watchlist/`; components E9 Text input, W3 Multi-Broker Compare + Radio, E8 Buttons; states — E9: default · focused · filled · invalid · disabled; edge: long text truncates; W3: default · loading (if async) · empty · error+retry; edge: long text wrap, missing value; E8: default · pressed · focused · disabled; edge: long label ellipsis, missing value.
- **Contract:** `createBond` POST /bonds, request: Idempotency-Key (header, required); body {isin*, amount, watchState*, expectedYieldPercent, qty, broker, sourceNote, ownValues, confirmedRisk} → 201, 400, 401, 409, 413, 415, 422, 500; `lookupIsin` GET /watch/lookup, request: isin (query, required) → 200, 400, 401, 429, 500, 502 (* = required) — linked, never copied: `contracts/openapi.yaml`.
- **Database:** `data_source` R, `issuer_company` CU, `bond_instrument` CU, `instrument_rating` CU, `fetch_run` C, `source_snapshot` C, `instrument_change` C; all existing tables of the locked schema (`design/db/schema.sql`); migration: no.
- **Back end:** controller → service `watchlist_service` → repository; each write is one transaction (NFR-CAP-002); authorization: the nonce guard (SEC-15) before routing, then the service rules. Outside call: Source gateways.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.json`).
- **Security:** SEC-01, SEC-03, SEC-05, SEC-09, SEC-12, SEC-14, SEC-15, SEC-16, SEC-18, SEC-20.
- **Non-functional:** NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-010, DC-011, DC-014, DC-019, DC-023.
- **Domain entities:** Data Source, Issuer Company, Bond Instrument, Instrument Rating, Fetch Run, Source Snapshot, Instrument Change.
- **Observability:** `request_summary` per operation; the outbound-call events of the gateway (`design/backend/errors-logs/errors-detail.json` event catalog); no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.

## 12. Impact and launch

### Breaking-change test

| Condition | This feature |
|---|---|
| Removes or renames a field, endpoint or parameter | no — contract 0.6.0 only adds to the answer of `lookupIsin`; `createBond` is unchanged |
| Adds a required input | no |
| Tightens validation | no — the ISIN pattern is the contract's own `Isin` |
| Changes a field's type or meaning | no — `payoutCycle` gains two values, quarterly and half-yearly |
| Alters status codes, error shapes or event behaviour | no |

Result: not breaking — contract 0.6.0 (CR-API-19) adds `factSources`, `fetchedAt` and two payment cycles, and by CR-API-20 `unrated`, `nextInterestDate` and `nextInterestEstimated`; the app and the engine ship together.

### Parallel window

Not applicable — no breaking change. There is one client, the app, and it ships in the same APK as the engine (contract EX-8), so two contract versions never run side by side.

### Data migration

Database version 2 (CR-024, ADR-0013): the payment cycles quarterly and half-yearly and the twelfth website, NSDL India Bond Info; the thirteenth, Bond Central (CR-025, ADR-0014); and four more, India Bonds, Grip, EZBond and GoldenPi (CR-026, ADR-0015). No table or column is added. The upgrade keeps every row, runs in one transaction, and makes a checked safety copy of the old file first; without the copy there is no upgrade; the copy lives 30 days (DBC-49, `docs/specs/FEAT-237.md` XC-15). Version 1 of the database scripts is unchanged. Tested by `tests/integration/test_p15_cr024.py` and `apps/backend/tests/test_database_upgrade.py`.

### Downstream impact

| Area | Impact | Decision |
|---|---|---|
| Tests to change | the engine half of the lookup tests was written for NSDL alone: it now switches the other websites off, and `test_feat009_combine.py` tests them together | done in 0.11.0 |
| Criteria to rewrite | none in other specs | accept — no impact |
| Stored-data volume | no new table; on save the merge grows `fetch_run`, `source_snapshot` and `instrument_change` within the capacity design (≤ 500 bonds, NFR-CAP-001); raw snapshots are purged every night | accept — within the design |
| Security | no new entry point, data flow or trust boundary: the engine ↔ market sources boundary already exists in the threat model (TB3, `design/security/threat-model.json`) | accept — no impact |
| Privacy | no personal data (§11) — the record of processing is unchanged | accept — no impact |
| Store and legal | one new permission, ACCESS_NETWORK_STATE (Android grants it without a question; FE-S-32), no collected data; no Play Data safety form (GitHub Releases, ADR-0007) | accept — no impact |
| Cost | 0 money per month — the sources are free public sites (DC-016) | accept — no impact |
| Support and docs | the how-to article "How to Fetch the facts of one ISIN" (`docs/planning/user-docs-plan.md`) in `docs/user/how-to/` with the feature's pull request, and one release-note line | do — in the feature pull request |
| Old app versions | none in use: app and engine ship together (EX-8); a minimum-version rule is open (security requirement 16.3) | accept — no impact |

Every decision above: the PM (Claude) for the Developer, 2026-12-19, PROVISIONAL until step 6.2.

### Additive changes

1. No existing field removed or renamed — yes, confirmed.
2. No existing parameter made required — yes, confirmed.
3. No existing behaviour altered — yes, confirmed.

All three hold, so no deprecation window is needed.

### Launch records

| Record | This feature |
|---|---|
| Analytics events | none — the app sends no analytics (ADR-OBS-0001); evidence comes from the local log (`request_summary`, `outbound_call`) |
| Success metric | open — the Developer's success measure for each feature is open question OQ-13 (with OQ-02) |
| Rollout | no feature flag; the feature ships on in the version 1 APK; kill-switch owner: the Developer, by a new APK |
| Post-launch review date | set with the success metric (OQ-13) |
| Guardrail metrics | 0 crashes in the staging soak (NFR-REL-003); every answer within 30 seconds (XC-14) |
| Experiment | none — not an experiment |
| Health signals and alerts | the local log lines above; the in-app alert for a sustained `fetchFailed` (NFR-OBS-002) |
| Rollback path | roll forward: Android installs no older version (DC-004); the lookup writes no table of the owner, so a bad release is replaced by the next APK without loss of the owner's data |
| Flag removal date | not applicable — no flag |
| Rollout stages | not applicable — the APK is installed by hand from GitHub Releases, all at once (ADR-0007); there is no web app |
| Kill switch tested | not applicable — no flag |
| Store review lead time | not applicable — no store review (GitHub Releases) |
| User communication | the release-note line and the how-to article, with the release |
| Support briefed | the Developer is the only support (DC-020); the how-to article is the note |
| Localised before launch | English only (Test Plan §9.5); nothing to translate |
| Sunset plan | not applicable — the feature is not being removed |

## 13. Approval and version history

- **Outline approval (pass 1):** header, §1 and §11 approved PROVISIONAL on 2026-12-19 for the Developer (product owner and tech lead), recorded by the PM (Claude) under the Developer's delegation; final signature at step 6.2.
- **Approval of the whole spec:** version 0.8.1 approved with conditions on 2026-12-19 (§10), PROVISIONAL. Versions 0.9.0 and 0.9.1 add only the handoff checklist run below and this readiness line; §1–§12 are unchanged, so `docs/planning/locks/FEAT-009-v0.9.1.json` holds the same SHA-256 of §1–§12 (checked by `tools/versioning/check_locks.py`). Version 0.9.2 (2026-12-21) changes only paths in §1–§12, after the files moved to the new folder plan, so `docs/planning/locks/FEAT-009-v0.9.2.json` holds the new SHA-256. Version 0.9.3 (2026-12-22) changes only two example ISINs that failed the check digit (front-end point FE-D-14); the changed lines were checked by Claude with the same check-digit code as the engine, and `docs/planning/locks/FEAT-009-v0.9.3.json` holds the new SHA-256. Version 0.10.0 (2026-12-23, build step 7) adds six decisions to §9, the check digit to the term Valid ISIN (FE-D-14) and the current contract version; `docs/planning/locks/FEAT-009-v0.10.0.json` holds the new SHA-256. Version 0.11.0 (2026-12-23, build step 10) puts the twelve websites and the joined answer into the feature, by the Developer's order; `docs/planning/locks/FEAT-009-v0.11.0.json` holds the new SHA-256. Any later edit is a new version with its reason and a new review.
- **Readiness:** ready for the build (2026-12-23, kit step 7, `docs/build/FEAT-009-step7.json`) on the Developer's word "Okay, proceed." (session 0ac93c12) — the same recorded exception as FEAT-236. Closed at step 7: the size (M, PROVISIONAL), the builder walkthrough (the step 7 record), the mock decision (a Dart fake engine, `apps/frontend/test/features/watchlist/feat009_fetch_test.dart`) and the issues. Still open, each with its owner: the success measure (OQ-13, at the release), the drawn page states (FE-S-01) and the approved tokens (FE-D-01) — the screens are approved by the Developer at Stop 1.
- **Version history:**
  1. 0.1.0 · 2026-12-19 · scaffold from the locked sources (gen_feature_spec.py 1.0.0).
  2. 0.2.0 · 2026-12-19 · pass 1 written (user story, §1) and the outline approved PROVISIONAL — the pilot spec of template 1.0.0.
  3. 0.3.0 · 2026-12-19 · pass 2 started after the outline approval: §2 acceptance criteria and §3 edge cases.
  4. 0.3.1 · 2026-12-19 · audit round 1: fetched facts and official bond facts told apart; state labels as the locked board; outbound_call log scrubbing; IR-011 in the header; the same wording fix in the user story and §1, outline re-approved PROVISIONAL the same day.
  5. 0.4.0 · 2026-12-19 · §5 paths, §6 flow edges, §7 roles and data; criteria number their outcomes and carry a data line.
  6. 0.4.1 · 2026-12-19 · audit round 1: the 401 retry rule written once; data lines with their rule and the §7 table identical; cross-cutting criteria numbered.
  7. 0.4.2 · 2026-12-19 · the flow diagram shows the 400 return to Idle and the 401 resend.
  8. 0.5.0 · 2026-12-19 · §8 test cases; AC-8 engine restarted; XC-8 names the app side; AC-1 uses the fixture ISIN INE002Z08143.
  9. 0.5.1 · 2026-12-19 · audit round 1: XC-7 read-only field case, XC-1 planted-violation case; every security criterion has a negative case.
  10. 0.6.0 · 2026-12-19 · requirement rules: the FR table; §4 business rules; §9; header Reviewer.
  11. 0.6.1 · 2026-12-19 · FR-010 split from FR-006; the EARS range line.
  12. 0.7.0 · 2026-12-19 · §4 dependencies and §12 impact and launch.
  13. 0.7.1 · 2026-12-19 · FEAT-198 named as FEAT-200's other prerequisite; FR-010 in the DS-05 row; the how-to article title.
  14. 0.8.0 · 2026-12-19 · §9 assumptions in full, unknowns, boundaries; §10 review record; approved with conditions and locked.
  15. 0.8.1 · 2026-12-19 · wording only (re-checked by the reviewers): one assumptions list in the "We assume … because … If not …" form; the decision log names who decided; lock record v0.8.1.
  16. 0.9.0 · 2026-12-19 · the handoff checklist 1.0.0 run on the spec (§13); §1–§12 unchanged; lock record v0.9.0.
  17. 0.9.1 · 2026-12-19 · audit round 1: the readiness line names every open handoff line; 2.4, 8.3, 8.4 notes; lock record v0.9.1 (same hash).
  18. 0.9.2 · 2026-12-21 · paths only: the files moved to the new folder plan 2.5.518 (board `design/frontend/stitch/confirmed/watchlist/`, requirements in `docs/planning/`, spec locks in `docs/planning/locks/`); no requirement, criterion or test changed; lock record v0.9.2.
  19. 0.9.3 · 2026-12-22 · two example ISINs had a wrong check digit, so the app's own check (FR-005) would refuse them: the help text example INE601U07238 → INE601U07236 and the Not Found example INE000A00001 → INE000A00006. The locked boards keep the old example; the app shows the valid one (front-end point FE-D-14, the Developer 2026-12-22). Nothing else changed.
  20. 0.10.0 · 2026-12-23 · build step 7: six decisions in §9 (the wait message counts down; NSDL alone until FEAT-237; `isinLocked` false in the lookup answer; the duplicate flag without a broker; the check digit in the app's ISIN check; TC-28 at the request check until FEAT-021), the check digit in the term Valid ISIN, contract 0.5.1 named in §12; the handoff lines 6.1, 6.3, 7.4, 8.4 and 9.2 closed. No criterion, case or copy changed; lock record v0.10.0.
  21. 0.11.0 · 2026-12-23 · by the Developer's order all twelve websites are built here as separate engines with one joined answer: XC-15, TC-38 to TC-40, five decisions in §9, contract 0.6.0 (CR-API-19) and database version 2 (CR-024) in §7 and §12. No earlier criterion changed.
  22. 0.12.0 · 2026-12-24 · what the Developer found at Stop 1: the cross that clears the form (FR-011, XC-16), capitals while typing (FR-012, XC-17), public bond facts are never hidden (XC-2); also the screenshot ruling of 2026-12-20 in XC-2, government ISINs in §3 row 6 (TC-47) and the start of the app in §6 (ADR-0036, audit E16 of Kimi). TC-23 is automated now; TC-41 to TC-47 are new; lock record `docs/planning/locks/FEAT-009-v0.12.0.json`.
  23. 0.13.0 · 2026-12-24 · look-alike characters (the Developer, Stop 1): FR-013, XC-18, the typing-mistake message, TC-48 to TC-54; lock record `docs/planning/locks/FEAT-009-v0.13.0.json`.
  24. 0.14.0 · 2026-12-24 · the live check (the Developer, Stop 1): FR-014, XC-19, TC-55 to TC-59; only Indian ISINs; TC-12 and TC-14 show their own message; lock record `docs/planning/locks/FEAT-009-v0.14.0.json`.
  25. 0.15.0 · 2026-12-24 · audit E17 (Kimi, AGY): FR-015 and XC-20, TC-60 to TC-65; lock record `docs/planning/locks/FEAT-009-v0.15.0.json`.
  26. 0.16.0 · 2026-12-24 · the company list and better corrections (the Developer, Stop 1; audit E18): FR-013 widened, FR-016 to FR-018, XC-18, XC-19, XC-21, TC-66 to TC-85; lock record `docs/planning/locks/FEAT-009-v0.16.0.json`.
  27. 0.16.1 · 2026-12-24 · Stop 1 approved by the Developer; results of the automated cases; lock record `docs/planning/locks/FEAT-009-v0.16.1.json`.
  28. 0.17.0 · 2026-12-24 · the bond list of a company (the Developer): FR-019, XC-22, TC-86 to TC-94; lock record `docs/planning/locks/FEAT-009-v0.17.0.json`.
  29. 0.18.0 · 2026-12-24 · audit E19 and the Developer: FR-004 and AC-3 name the cause, FR-020, XC-23 to XC-30, TC-95 to TC-105, simpler texts, results of TC-32 and TC-46; lock record `docs/planning/locks/FEAT-009-v0.18.0.json`.
  30. 0.19.0 · 2026-12-24 · audit E20 (Kimi and AGY, both PASS-WITH-MINORS, security PASS): XC-23, XC-25 and XC-29 more exact, TC-106 to TC-108, device results; lock record `docs/planning/locks/FEAT-009-v0.19.0.json`.
  31. 0.20.0 · 2026-12-24 · the Developer: FR-021, FR-022, XC-31, XC-32, TC-109 to TC-118, CR-API-20 in contract 0.6.0, results of scrolling and memory; lock record `docs/planning/locks/FEAT-009-v0.20.0.json`.
  32. 0.21.0 · 2026-12-24 · the Developer: clearer words, locked (FR-023, XC-33, TC-119, TC-120), no mark for a rating of BBB; lock record `docs/planning/locks/FEAT-009-v0.21.0.json`.
  33. 0.22.0 · 2026-12-24 · the Developer: a doubtful ISIN is allowed, locked (FR-024, XC-34, TC-121, TC-122; FR-001, FR-005, AC-5, TC-48, TC-49 follow); lock record `docs/planning/locks/FEAT-009-v0.22.0.json`.
  34. 0.23.0 · 2026-12-24 · the Developer: messages follow the checklist (XC-18, XC-19, XC-21, XC-33, TC-49); lock record `docs/planning/locks/FEAT-009-v0.23.0.json`.
  35. 0.24.0 · 2026-12-24 · front-end checklist, Forms 3.15: the cursor goes to the ISIN field when Fetch refuses it (AC-5, TC-123); the messages checked by the Developer on the phone; lock record `docs/planning/locks/FEAT-009-v0.24.0.json`.
  36. 0.25.0 · 2026-12-24 · Full testing: the app against the real engine and the engine against the contract (XC-35, TC-124 to TC-130); the engine now gives 406, refuses HEAD and OPTIONS and sends X-Frame-Options, as the contract says; lock record `docs/planning/locks/FEAT-009-v0.25.0.json`.
  37. 0.26.0 · 2026-12-24 · audit E21: a newer low rating of another agency and "Unsecured" of one website show; ratings CCC and CC; no next date at 0 % interest; a double slash gets 404 (XC-31, XC-32, TC-111, TC-131 to TC-134); lock record `docs/planning/locks/FEAT-009-v0.26.0.json`.
  38. 0.27.0 · 2026-12-24 · audit E22 (Kimi and AGY): two ratings of the same day and agencies stored as "Other" hide no warning (XC-31 (7), TC-131, TC-135); lock record `docs/planning/locks/FEAT-009-v0.27.0.json`.
  39. 0.28.0 · 2026-12-24 · audit E23 (Kimi and AGY, 0 real findings): the tie of two ratings is written down; a rating without a date of an agency stored as "Other" is never replaced (XC-31 (7), TC-131, TC-135); lock record `docs/planning/locks/FEAT-009-v0.28.0.json`.
  40. 0.29.0 · 2026-12-25 · the walk with TalkBack (TC-30) comes after this release, by the Developer; lock record `docs/planning/locks/FEAT-009-v0.29.0.json`.
  41. 0.30.0 · 2026-12-25 · results of the release build (30 minutes of use, update from 2.4.0, app file); the how-to article is written; lock record `docs/planning/locks/FEAT-009-v0.30.0.json`.
  42. 0.31.0 · 2026-12-25 · the contract changes CR-API-19 and CR-API-20 are marked breaking after the check of GitHub; no code changed; lock record `docs/planning/locks/FEAT-009-v0.31.0.json`.
  43. 0.32.0 · 2026-12-25 · the Developer: Rating Agency in red, no auto tag, "Not known" (FR-025, XC-36, FE-S-37); longer waits between the tries (XC-15 (4)), no certificate file left (XC-37), TC-136 to TC-140, separate test app; lock record `docs/planning/locks/FEAT-009-v0.32.0.json`.
  44. 0.33.0 · 2026-12-25 · audit E24 (Kimi and AGY, 0 real findings): four minors repaired (XC-15 (4), XC-36, TC-136, TC-139, TC-141, test numbers in the records); lock record `docs/planning/locks/FEAT-009-v0.33.0.json`.
  45. 0.34.0 · 2026-12-25 · the Developer: no locked ISIN line, the facts go with a changed ISIN (FR-008, FR-015, XC-20, XC-29, TC-60, TC-61, TC-104, TC-108, TC-142, FE-S-38); lock record `docs/planning/locks/FEAT-009-v0.34.0.json`.
  46. 0.35.0 · 2026-12-25 · audit E25 (Kimi and AGY, 0 real findings): an answer for another ISIN is refused (XC-20 (4), TC-143), TC-60 starts with facts; lock record `docs/planning/locks/FEAT-009-v0.35.0.json`.
  47. 0.36.0 · 2026-12-25 · India Bond Info is left alone for 3 minutes after a cut line and no failure is silent (XC-15 (5) and (6), TC-144 to TC-148); saving gets its own feature; lock record `docs/planning/locks/FEAT-009-v0.36.0.json`.
  48. 0.37.0 · 2026-12-25 · a website without an answer in time is named in the log (XC-15 (6), TC-149); result of the first run on all twelve websites; lock record `docs/planning/locks/FEAT-009-v0.37.0.json`.
  49. 0.38.0 · 2026-12-25 · Bond Central, the 13th website and the backup of India Bond Info (XC-38, TC-150 to TC-153); lock record `docs/planning/locks/FEAT-009-v0.38.0.json`.
  50. 0.39.0 · 2026-12-25 · The rating list of NSE and four more websites, 17 in all (XC-39, XC-40, TC-154 to TC-161); lock record `docs/planning/locks/FEAT-009-v0.39.0.json`.
  51. 0.40.0 · 2026-12-25 · The line "Agencies differ" (FR-026, XC-41, TC-162 to TC-165, CR-API-23); lock record `docs/planning/locks/FEAT-009-v0.40.0.json`.
  52. 0.41.0 · 2026-12-25 · The functions of this feature in the PRD, the RTM and the test plan (WL-C15 to WL-C28, DS-07); the counts of TC-38 and TC-39; lock record `docs/planning/locks/FEAT-009-v0.41.0.json`.
  53. 0.42.0 · 2026-12-25 · A check on every pull request for requirement, test case and test numbers; seven criteria got their requirement numbers; lock record `docs/planning/locks/FEAT-009-v0.42.0.json`.
  54. 0.43.0 · 2026-12-25 · Full testing round: XC-30 (3), TC-166 to TC-169, two faults repaired; lock record `docs/planning/locks/FEAT-009-v0.43.0.json`.
  55. 0.44.0 · 2026-12-25 · TC-168 also with the letters of Android 14, the repair corrected; lock record `docs/planning/locks/FEAT-009-v0.44.0.json`.
  56. 0.45.0 · 2026-12-25 · audit E26 (Kimi and AGY): a rating that has ended does not show (XC-42, TC-170 to TC-172, WL-C29, CR-028); the rule of "Agencies differ" exact (XC-41 (4), TC-163); wide letters in the ISIN (TC-168); lock record `docs/planning/locks/FEAT-009-v0.45.0.json`.
  57. 0.46.0 · 2026-12-25 · audit E27 and a test on the phone: the app opened again after Back works (XC-43, TC-173, TC-174); ended ratings of every reader (TC-170, TC-171); wide letters (TC-168); lock record `docs/planning/locks/FEAT-009-v0.46.0.json`.
  58. 0.47.0 · 2026-12-25 · audit E27 (Kimi): "unrated" beside an ended rating is "Not known" (XC-42 (5), TC-171); the lock looked at on the phone; lock record `docs/planning/locks/FEAT-009-v0.47.0.json`.
  59. 0.48.0 · 2026-12-25 · audit E28 (AGY, 0 real findings): four minors repaired (XC-42 (5), XC-43 (2), TC-170, TC-171, TC-174); lock record `docs/planning/locks/FEAT-009-v0.48.0.json`.
  60. 0.49.0 · 2026-12-25 · audit E28 closed (Kimi and AGY, 0 real findings): two more wordings of a rating that still holds (TC-171); lock record `docs/planning/locks/FEAT-009-v0.49.0.json`.
  61. 0.50.0 · 2026-12-25 · the top bar upgrade of every page (final design 6, locked by the Developer): only TC-105 changes; lock record `docs/planning/locks/FEAT-009-v0.50.0.json`.
  62. 0.51.0 · 2026-12-26 · Watchlist opens with the ledger (FEAT-008, locked by the Developer): XC-24, edge case 8, TC-99 and two sentences follow it; lock record `docs/planning/locks/FEAT-009-v0.51.0.json`.
  63. 0.52.0 · 2026-12-26 · a bond without an end date shows no "31 Dec 9999" (issue 523, found on the phone): edge case 11, TC-175; lock record `docs/planning/locks/FEAT-009-v0.52.0.json`.
  64. 0.53.0 · 2026-12-26 · Hide amounts also hides Target Invested and Value per unit (the Developer): two rows of the decision log in §9; no criterion and no test case of this feature changes; lock record `docs/planning/locks/FEAT-009-v0.53.0.json`.
  65. 0.54.0 · 2026-12-26 · FEAT-240 Edit a fetched value is in the feature inventory: only the dependency table of §4 changes; no criterion and no test case changes; lock record `docs/planning/locks/FEAT-009-v0.54.0.json`.
  66. 0.54.1 · 2026-12-26 · FEAT-240 has no contract link until it is built: only the dependency table of §4 changes; no criterion and no test case changes; lock record `docs/planning/locks/FEAT-009-v0.54.1.json`.
  67. 0.55.0 · 2026-12-26 · FEAT-237 stores the facts at Fetch (the Developer, question 1 of FEAT-237): the sentences that a lookup stores nothing now say that it stores the websites' facts and no Watchlist Entry (contract 0.7.0, CR-API-24); no criterion and no test case is added or removed; lock record `docs/planning/locks/FEAT-009-v0.55.0.json`.
  68. 0.56.0 · 2026-12-26 · the Fetch countdown (the Developer, FE-D-24, FE-D-25): XC-44, TC-176 to TC-183, TC-190 and TC-191 are new; an ISIN that is changed and typed again while its lookup runs gets its answer (XC-20, TC-184 to TC-189); FR-004, FR-006, AC-4, AC-7, XC-3, XC-23, edge cases 4, 14 and 15, the failure table, the state picture and TC-9, TC-10, TC-17, TC-96, TC-125 follow it; lock record `docs/planning/locks/FEAT-009-v0.56.0.json`.
  69. 0.57.0 · 2026-12-26 · FEAT-237 stores every rating sentence (audits E44 to E47, decisions of t2cx): two agencies without a known name are two agencies (XC-41 (4), TC-163); an end without a day also counts on another website when it began later (XC-42 (3)); the Rating box shows the lowest rating of the last two years and an older one of BB+ or lower stays in the line (FE-D-18, FE-D-30, audit E48: XC-31 (7), XC-39, XC-41 (2) and (4), TC-131, TC-135, TC-152, TC-155, TC-163); no row of a rating of a bond in use is deleted (CR-041; a bond that nobody keeps goes with its ratings, FEAT-237 XC-14); XC-44 (3) and (7) say what happens at the end after a 429, as the app does it (audit E54); no test case is added or removed; lock record `docs/planning/locks/FEAT-009-v0.57.0.json`.
  70. 0.58.0 · 2026-12-27 · the full add form (FE-D-32, FEAT-240): the box of the agencies in place of the amber line (FR-026, XC-41, TC-162 to TC-165), the signs of FEAT-240 in the line of the risk signs (XC-31 (3)), "Already ended" and "Security" beside it; the dependency table of §4 has FEAT-241 and FEAT-242; no criterion and no test case is added or removed; lock record `docs/planning/locks/FEAT-009-v0.58.0.json`.
  71. 0.59.0 · 2026-12-27 · one rule for every bond: XC-31 (5), XC-36 (5), TC-112, TC-138 and TC-140 turn round; no other criterion changes; lock record `docs/planning/locks/FEAT-009-v0.59.0.json`.
  72. 0.59.1 · 2026-12-27 · the dependency lines and the table of §4 follow the final Watchlist page (FEAT-244 to FEAT-250 are new); no criterion and no test case changes; lock record `docs/planning/locks/FEAT-009-v0.59.1.json`.
  73. 0.60.0 · 2026-12-27 · XC-32 (3) and TC-117: an unknown interest credit day stays empty and is never the day of another date; DBC-28 as changed on 2026-12-26 replaces this part of FE-S-33; lock record `docs/planning/locks/FEAT-009-v0.60.0.json`.
  74. 0.60.1 · 2026-12-28 · the lines of §4 name markChangesSeen (FE-D-51, FEAT-047); no criterion and no test case changes; lock record `docs/planning/locks/FEAT-009-v0.60.1.json`.
  75. 0.61.0 · 2026-12-28 · TalkBack is retired by the Developer (the owner is the only user and does not use it): XC-9, XC-29 (2), XC-44 (7) and TC-30; touch size, contrast and large letters stay; no number is deleted; lock record `docs/planning/locks/FEAT-009-v0.61.0.json`.
  76. 0.62.0 · 2026-12-30 · one time plan and one side that repeats (kit audit, line 21, approved by the Developer): XC-15 (4) limits the repeats, XC-45 and TC-192 to TC-196 are new; no word on a page changes; lock record `docs/planning/locks/FEAT-009-v0.62.0.json`.

### Handoff checklist (requirements checklist 09, version 1.0.0)

Run 2026-12-19 on spec version 0.9.0, after the approval with conditions; partial lines are owned in §10 and §12.

| Line | Check | Result | Evidence |
|---|---|---|---|
| 1.1 | Spec in review | pass | docs/specs/FEAT-009.md header, §13; docs/planning/locks/FEAT-009-v0.9.0.json — version and content hash recorded (the spec went through review in feature-spec batches 1–7) |
| 1.2 | Spec lint passes | pass | check_feature_specs.py — 0 errors |
| 1.3 | Feature spec subtab exits ticked | pass | feature-spec batches 1–6 — Overview, Functional, Requirement Rules and Impact & Launch exits |
| 2.1 | One checklist for every feature | pass | docs/specs/README.md §12 rule 13; docs/specs/FEAT-009.md §13 — checklist 1.0.0 (tools/checklists/requirements/09_handoff-checklist.json) for every spec; the filled copy is §13 |
| 2.2 | Not applicable needs a reason | pass | docs/specs/FEAT-009.md §13 — every not-applicable line has its reason |
| 2.3 | Order fixed | pass | docs/specs/FEAT-009.md §13 — order: four-layer outline → completeness → design readiness → engineering readiness → sign-offs → approval |
| 2.4 | Gate rule | partial | docs/specs/README.md §12 rule 13; docs/specs/FEAT-009.md header Status — adapted: the project gates the build (Definition of Ready) on this checklist, not the Approved status — FEAT-009 was approved with conditions in 0.8.x before this run |
| 2.5 | Self-contained lines | pass | tools/checklists/requirements/09_handoff-checklist.json — each line carries its own pass condition |
| 2.6 | Evidence link per tick | pass | docs/specs/FEAT-009.md §13 — every line names its evidence |
| 2.7 | Re-run on a new version | pass | docs/specs/README.md §12 rule 9 — a new spec version re-runs the lines its change touches |
| 2.8 | Checklist improved from escapes | pass | docs/specs/README.md §12 rule 14 — an escaped defect adds a line and a new checklist version |
| 3.1 | Front end | pass | docs/specs/FEAT-009.md §11 Front end — page, board, components, states |
| 3.2 | Contract | pass | docs/specs/FEAT-009.md §11 Contract — operations with method, path, request shape and every response code, linked |
| 3.3 | Database | pass | docs/specs/FEAT-009.md §11 Database — tables, existing, migration no |
| 3.4 | Back end | pass | docs/specs/FEAT-009.md §11 Back end — controller → service → repository, transaction, nonce guard |
| 3.5 | Supporting lines | pass | docs/specs/FEAT-009.md §11 — entities, privacy, security, NFR, constraints, observability, flag |
| 4.1 | Problem statement written | pass | docs/specs/FEAT-009.md §1 — one-sentence problem |
| 4.2 | Scope in / out written | pass | docs/specs/FEAT-009.md §1 — goal and seven non-goals |
| 4.3 | Acceptance criteria ready | pass | docs/specs/FEAT-009.md §2 — 10 FRs, 8 criteria with FR IDs, failure paths, lint 0 banned words |
| 4.4 | Edge cases listed beyond the four states | pass | docs/specs/FEAT-009.md §3 — 27 edge kinds as scenes |
| 4.5 | Paths and error copy complete | pass | docs/specs/FEAT-009.md §5, §6 — paths, end states, exact copy |
| 4.6 | Accessibility and privacy criteria present | pass | docs/specs/FEAT-009.md §2 XC-9 … XC-12 — accessibility and privacy answered |
| 4.7 | Every fr has a test case | pass | docs/specs/FEAT-009.md §2, §8 — every FR through its criteria to cases; negative cases for security criteria |
| 4.8 | Open questions: none blocking | pass | docs/specs/FEAT-009.md §9 — none blocking |
| 4.9 | Success metric stated | partial | docs/specs/FEAT-009.md §12 Launch records — open — OQ-13 (condition 1 of the approval) |
| 4.10 | Analytics events listed with stable codes | pass | docs/specs/FEAT-009.md §12 — none — the app sends no analytics (ADR-OBS-0001); local log lines instead |
| 4.11 | Post-launch review date set | partial | docs/specs/FEAT-009.md §12 — set with the success measure (OQ-13) |
| 4.12 | Impact decision recorded | pass | docs/specs/FEAT-009.md §12 Downstream impact — each finding with decision, who and when |
| 4.13 | Security criteria present | pass | docs/specs/FEAT-009.md §2 XC-1 … XC-8, §8 — criterion and negative case per security requirement |
| 4.14 | Performance criteria present | pass | docs/specs/FEAT-009.md §2 XC-14 — 30 s for 100 % of runs |
| 4.15 | Glossary terms used | pass | docs/specs/FEAT-009.md header Glossary terms; lint — terms checked against the glossary |
| 4.16 | Risk class set | pass | docs/specs/FEAT-009.md header — risk class Normal; review depth: full (pilot) |
| 4.17 | Ai-drafted content checked | pass | docs/specs/FEAT-009.md header Drafted by — AI drafting marked and checked |
| 4.18 | Readiness rating | pass | docs/specs/FEAT-009.md §13 Readiness — conditionally ready, each condition owned and dated |
| 5.1 | Screens at the baseline | pass | docs/planning/locks/front-end-design-v1.0.0.json — the watchlist board is locked; no screen in progress |
| 5.2 | All states designed | partial | docs/planning/front-end-gaps-report.html FE-S-01 — the Fetch states are on the board; loading, error and offline of the whole page are rules, not drawn (FE-S-01) |
| 5.3 | Annotations present | partial | docs/specs/FEAT-009.md §2 XC-9 … XC-11; front-end batch 10 — reading order, labels and roles are written in the spec; the boards carry no annotations of their own |
| 5.4 | Tokens, not values | partial | docs/reviews/fe-design/tokens.proposed.json — the token set is a proposal until the Developer approves it (FE-D-01) |
| 5.5 | Copy final with keys | partial | docs/reviews/fe-design/screen-texts.proposed.json; docs/specs/FEAT-009.md §2 — the copy is final in the spec; localisation keys are given in the build (one locale, English) |
| 5.6 | Assets exported with naming rule | partial | docs/planning/front-end-gaps-report.html FE-D-08 — the feature uses only the shared icon set; app icon and name are FE-D-08 |
| 5.7 | Data coverage confirmed | pass | docs/specs/FEAT-009.md §7; design/db/coverage/data-requirements-inventory.json — every element in the inventory; no new element |
| 6.1 | Estimate and owner | pass | docs/build/FEAT-009-step7.json — owner the Developer; size M (PROVISIONAL, 2026-12-23); the inventory keeps '—' until OQ-12 |
| 6.2 | Dependencies delivered or dated | pass | docs/specs/FEAT-009.md §4, §9 — the sources: owner, fallback (Offline with Retry); the engine gateway is built with the feature (build order 1) |
| 6.3 | Contract mock available | pass | apps/frontend/test/features/watchlist/feat009_fetch_test.dart — the Dart fake engine answers in the shape of the contract (lookup.json, problem.json); the engine side uses a fake source (apps/backend/tests/test_feat009_lookup.py) |
| 6.4 | Test environment and data ready | pass | docs/specs/FEAT-009.md §8; design/integration/fixtures/ — synthetic fixtures; fake source server written with the tests |
| 6.5 | Technical approach noted | pass | docs/adr/ — no new pattern or library |
| 6.6 | Rollout plan one line | pass | docs/specs/FEAT-009.md §12 — no flag; ships on; kill switch = new APK, owner the Developer |
| 6.7 | Operability ready | pass | docs/specs/FEAT-009.md §11, §12; design/backend/errors-logs/ — log lines, in-app alert, runbook in the back-end incident runbook |
| 6.8 | Contract operations frozen | pass | contracts/openapi.yaml 0.6.0 — both operations exist; the answer of lookupIsin gained two fields by CR-API-19 and three by CR-API-20 |
| 6.9 | Domain model current | pass | docs/planning/domain-model.md — no new entity or attribute |
| 6.10 | Migration plan ready | pass | docs/specs/FEAT-009.md §12 — database version 2, design/db/migration-plan.json |
| 6.11 | External interfaces registered | pass | docs/planning/interface-requirements.md IR-003 — no new external system |
| 6.12 | Constraints checked | pass | docs/specs/FEAT-009.md header Constraints — DC IDs checked; none broken |
| 6.13 | Old app versions covered | pass | docs/specs/FEAT-009.md §12 — app and engine ship together (EX-8) |
| 6.14 | Feature order respected | pass | docs/planning/feature-component-map.csv — FEAT-009 depends on no feature (build order 1) |
| 7.1 | Security sign-off for high-risk features | pass | docs/specs/FEAT-009.md §10 — AGY reviewed as security reviewer |
| 7.2 | Privacy sign-off when personal data changes | pass | docs/specs/FEAT-009.md §11 Privacy — not applicable — no personal data |
| 7.3 | Three amigos agreement | pass | docs/specs/FEAT-009.md §10 — the Developer (product), OpenCode (development) and AGY (test) read and agree |
| 7.4 | Handoff walkthrough recorded | pass | docs/build/FEAT-009-step7.json — the builder (Claude) walked the spec at step 7 on 2026-12-23; the decisions are in §9, the open points in the readiness line |
| 7.5 | Store and legal updates planned | pass | docs/specs/FEAT-009.md §12 — not applicable — no Play form (ADR-0007); no new data or permission |
| 7.6 | Support and docs planned | pass | docs/specs/FEAT-009.md §12 — the how-to article and release note, owner the Developer, with the feature's pull request |
| 7.7 | Cost approved | pass | docs/specs/FEAT-009.md §12 — not applicable — 0 money (DC-016) |
| 8.1 | Reviewer and date recorded | pass | docs/specs/FEAT-009.md header Reviewer, §10 — AGY and OpenCode, not the author; 2026-12-19 |
| 8.2 | Version and hash recorded | pass | docs/specs/FEAT-009.md §13; lock record — version and hash |
| 8.3 | Status flipped | partial | docs/specs/FEAT-009.md header Status, §10 Outcome — the header status is Approved (the §10 outcome is approved with conditions), set before this checklist ran; the build waits for the Definition of Ready |
| 8.4 | Issue and traceability rows created | pass | docs/planning/traceability-matrix.csv; docs/build/FEAT-009-step7.json — the matrix row FEAT-009 names TC-1 … TC-37; one issue per slice, named in the step 7 record |
| 8.5 | Checklist version recorded | pass | docs/specs/FEAT-009.md §13 — checklist 1.0.0 |
| 8.6 | Readiness measured | pass | docs/specs/README.md §12 rule 14 — time in review from the §10 dates; first-time pass share per release |
| 9.1 | Ticks without evidence | pass | docs/specs/FEAT-009.md §13 — avoided — every line has evidence |
| 9.2 | File drop handoff | pass | docs/build/FEAT-009-step7.json — avoided — the walkthrough (7.4) is recorded |
| 9.3 | Design still moving | pass | docs/planning/locks/front-end-design-v1.0.0.json — avoided — the board is locked |
| 9.4 | Silent not-applicable | pass | docs/specs/FEAT-009.md §13 — avoided — every not-applicable has a reason |
| 9.5 | Contract assumed | pass | contracts/openapi.yaml — avoided — both operations are in the frozen contract |
| 9.6 | Checklist frozen in time | pass | docs/specs/README.md §12 rule 14 — avoided — escapes add lines |
| 10.1 | All groups ticked | pass | this record — groups 1–9 each answered |
| 10.2 | Exit ticks | partial | docs/specs/FEAT-009.md §13 — approved with conditions; ready for the build on 2026-12-23 (readiness line); still open: OQ-13 (4.9, 4.11, at the release) and the front-end decisions FE-S-01 and FE-D-01 (5.2 to 5.6, at Stop 1) |
