# FEAT-242 Edit a fetched value

| | |
|---|---|
| Feature | FEAT-242 Edit a fetched value |
| Spec version | 0.22.0 |
| Status | In review |
| Template | 1.0.0 |
| User story | As the owner, I want to correct or fill in a fetched fact with my own value and still see what the website says, so that my bond is saved with the facts I know to be right. |
| Page and design | Watchlist · `design/frontend/stitch/confirmed/watchlist/` · E9 Text input, E8 Buttons, E15 IconButton |
| Contract | `createBond` POST /bonds, `lookupIsin` GET /watch/lookup, `updateBond` PATCH /bonds/{bondId} — `contracts/openapi.yaml` |
| Tables | `bond_instrument` R, `bond_position` RU, `change_log` C — `design/db/schema.sql` |
| Glossary terms | Fetch, ISIN, Data Source, Bond Instrument, Bond website, Mismatch |
| NFR | NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003 |
| Security | SEC-01, SEC-03, SEC-05, SEC-09, SEC-12, SEC-14, SEC-15, SEC-16, SEC-18, SEC-20 |
| Interface | IR-001, IR-002, IR-003 |
| Constraints | DC-001, DC-005, DC-010, DC-011, DC-014, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude, helper Builder 2); the PM checks every section before review |
| Outline approval | PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2 |
| Reviewer | pending |
| Content hash | 84d6ee6cc834fdbedd855559c1f4a4f5ab906901245da6c1a15e4eb8be3b813f |

## 1. Goal and non-goals

- **Problem:** The owner sees a wrong or missing fact in the Add Bond form and cannot repair it, so a bond is saved with a fact the owner knows to be wrong, or with an empty one.
- **Goal:** Each box with a fetched fact has a pencil. The owner types an own value, sees the value of the website under it, and gets it back with one tap; no Fetch or Sync replaces the own value, and no own value switches off a warning.
- **Non-goals:**
  1. Changing the ISIN with a pencil — a changed ISIN needs a new Fetch.
  2. The screen for changing a saved bond — FEAT-035 Overflow bottom-sheet actions opens this form for it; the engine function stands here.
  3. Expected Yield, Target amount, quantity, broker and note — they are the owner's own fields (FEAT-013, FEAT-018, FEAT-020, FEAT-021).
  4. The messages under Rating, the box Security with its tag and window, "Already ended" and "No end date" from a website — FEAT-240 Rating messages and Security box.
  5. Saving the bond — FEAT-021 Source Note + Save + chips; storing the values of the websites — FEAT-237 Fetch merge.
  6. Sending an own value to a website, or sharing it (DC-011).

## 2. Acceptance criteria

### Terms used in the criteria

- **Boxes of fetched facts, 11:** Company Name, Rating, Rating Agency, Coupon, Face Value, Payout Cycle, Issuer Type, Listing Status, Maturity Date, Interest Credit Day, Security.
- **Own value:** the value that the owner entered for one of these boxes. **Website's value:** what the fetch merge gives for it.
- **Value that counts:** the own value, or else the website's value. Pages and calculations use it.
- **Risk sign:** the signs of FEAT-009 XC-31: Unrated, BB+ or lower, Unsecured (high) and At maturity, rating not known (amber); and the new signs Already ended (high) and Low asset cover (high): a known asset cover below 75 percent.
- **Ended:** the maturity date is before today. **Today** is the date in India (UTC+5:30) by the clock of the phone, as for the next interest date.
- **Watched:** the bond has a Watchlist Entry and no Holding. **Bought:** it has a Holding.
- **Bond A, the example:** ISIN INE000X01234, synthetic: Example Finance Limited, CARE AA-, coupon 9.50 percent, face value 1,00,000 rupees, monthly, secured, 19 Jan 2032.
- **Limits:** the table "Limits of every field" in §11.
- **Security:** the box that says whether the bond is secured: "Secured" or "Unsecured".
- **Tag, remark, valid rating, Danger, extra support (CE):** the terms of FEAT-240 §2.
- **Shown rating:** the rating of the websites that stands in the boxes Rating and Rating Agency. It is the lowest valid rating of the last two years, with equal grades the newest, whichever website answered. A rating without a day counts as one of the last two years. Only when every valid rating is older, the lowest of those shows. FEAT-237 builds this rule.

### Functional requirements

Each requirement is one behaviour, numbered inside this spec.

| FR | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-242.FR-001 | When a Fetch has ended with "Found", "Not Found", "Offline" or "No answer", the app shall show a pencil on each of the 11 boxes of fetched facts and none on the ISIN. | Must | FE-D-17; the Developer, 2026-12-26 (question 5) | no | a wrong or missing fact can be repaired on the spot | Draft | test | AC-1, AC-2 |
| FEAT-242.FR-002 | When the owner enters a valid value, the app shall show it as the owner's own and name the value of the website under it. | Must | FE-D-17 | no | the owner always sees both | Draft | test | AC-1, AC-2 |
| FEAT-242.FR-003 | When the owner taps Use it, empties the box or enters the value of the website, the app shall remove the own value. | Must | FE-D-17 | no | the way back is one tap | Draft | test | AC-3 |
| FEAT-242.FR-004 | When the same ISIN is fetched again, the app shall keep the own values, and when another ISIN is fetched it shall clear them. | Must | FE-D-17 | no | own values belong to one bond | Draft | test | AC-4 |
| FEAT-242.FR-005 | If an entered value breaks a limit of §11, then the app shall say what is allowed and keep the last valid value. | Must | SEC-18 | no | a typing mistake never becomes a fact | Draft | test | AC-5 |
| FEAT-242.FR-006 | When the owner changes Rating or Rating Agency, the app shall make both the owner's as one pair. | Must | the plan of 2026-12-26, reviewed by t2cx | no | a later Fetch never puts the owner's grade beside another agency | Draft | test | AC-6 |
| FEAT-242.FR-007 | The app shall show a risk sign when the website's value or the own value gives it. | Must | the Developer, 2026-12-26 (question 4) | no | the worse of the two counts, so a danger is never hidden | Draft | test | AC-7 |
| FEAT-242.FR-008 | While a bond is only watched, the engine shall store, change and delete its own values. | Must | the Developer, 2026-12-26 (question 3); DBC-24 | no | everything on the Watchlist can be changed | Draft | test | AC-8 |
| FEAT-242.FR-009 | When a bond is bought, the engine shall refuse every change of its own values. | Must | the Developer, 2026-12-26 (question 3); DBC-24 | no | from the Portfolio on entered data is never changed | Draft | test | AC-8 |
| FEAT-242.FR-010 | While the owner types a Face Value, the app shall set the commas of the Indian system by itself. | Should | the Developer, 2026-12-26 | no | 1,00,00,000 is read without counting zeros | Draft | test | XC-10 and AC-1 |
| FEAT-242.FR-011 | When an own value is stored, changed or removed, the engine shall write one Change Log row. | Must | DBC-24 | no | the owner can see later what was changed | Draft | test | XC-9 and AC-8 |
| FEAT-242.FR-012 | The engine shall give every page the value that counts, the website's value and whose value counts from one view. | Must | audit E35, AGY MINOR 1 | no | no page can forget an own value | Draft | test | XC-11 and AC-8 |
| FEAT-242.FR-013 | The app shall offer the same 26 grades that the engine compares, and Unrated. | Must | audit E35, AGY REAL 3 | no | a grade that a website can name can also be chosen by the owner | Draft | test | XC-12 and AC-5 |
| FEAT-242.FR-014 | When the owner opens Maturity Date, the app shall offer "No end date" beside the calendar. | Must | issue 523, FE-D-18 | no | a bond without an end date can be entered when no website says so | Draft | test | XC-13 and AC-2 |

**Product requirements** (PRD and RTM 1.6.0): FR-001 to FR-003 WL-C30 · FR-004 WL-C15 and WL-C30 · FR-006 WL-C30 and DS-10 · FR-010 and XC-10 WL-C30 · FR-013 and XC-12 WL-C30 · FR-012 and XC-11 DBC-27 and DBC-28 · FR-007 WL-C24 · FR-014 and XC-13 WL-C7 · XC-14 WL-C10 · XC-15 WL-C26 and WL-C37 · XC-19 WL-C45 · XC-20 NFR-UX-003, NFR-CMP-001 and WL-C45 · XC-6 NFR-UX-001 and NFR-UX-006 · XC-7 NFR-UX-002 and NFR-UX-003.

### Acceptance criteria

1. **FEAT-242.AC-1 Own value** (FR-001, FR-002, FR-010) — Given the form shows bond A after "Found", when the owner taps the pencil of Coupon, enters 9.60 and presses Enter, then (1) the box shows 9.60 as the owner's own, (2) under it stand "Website: 9.50" and the button "Use it", (3) every other box is unchanged, and (4) the ISIN has no pencil. Data: R E-bond_instrument.coupon_percent; the own value lives in the form until Save.
2. **FEAT-242.AC-2 Empty box** (FR-001, FR-002, FR-014) — Given a Fetch ended with "Found" without a maturity date, with "Not Found", with "Offline" or with "No answer", when the owner enters a value in an empty box, then (1) the box shows it as the owner's own, (2) under it stands "Website: nothing found" without a button, and (3) after "App error", before any Fetch and while "Checking" the boxes have no pencil. Data: none — nothing is stored before Save.
3. **FEAT-242.AC-3 Back to the website** (FR-003) — Given Coupon has the own value 9.60 and the website says 9.50, when the owner taps "Use it", empties the box or enters 9.5, then (1) the box shows 9.50 as the website's, and (2) the line and the button are gone. Data: R E-bond_instrument.coupon_percent; no own value is left.
4. **FEAT-242.AC-4 Fetch again** (FR-004) — Given Coupon has the own value 9.60 and the website said 9.50, when the owner fetches again, then (1) for the same ISIN the box shows 9.60 and the line "Website: 9.55" when the website now says 9.55, (2) after a failed Fetch of the same ISIN the own value stays, and (3) after a Fetch of another ISIN, or the cross in the ISIN field, no own value is left. Data: U E-bond_instrument.coupon_percent (by FEAT-237); the own value stays in the form.
5. **FEAT-242.AC-5 Wrong input** (FR-005, FR-013) — Given a box is open, when the owner enters a value outside the limits and presses Enter, then (1) the message of the limits table stands under the box, (2) the typed text stays in the box, and (3) the value that counts is the last valid one. Data: none — a wrong value is never stored.
6. **FEAT-242.AC-6 Rating pair** (FR-006) — Given the boxes show CARE AA-, when the owner chooses the rating AA, then (1) Rating shows AA and Rating Agency shows CARE, both as the owner's, (2) after a Fetch whose shown rating is ICRA A+ the boxes still show AA and CARE with "Website: A+" and "Website: ICRA", (3) "Use it" at either box brings both back, and (4) the line with the ratings of all agencies names only the websites' ratings. Data: R instrument_rating.grade (new), R instrument_rating.rating_agency (new).
7. **FEAT-242.AC-7 Warnings** (FR-007) — Given the website's value and the own value of a row below, when the form shows the bond, then (1) the sign or message of that row shows, and (2) the line that counts the risk signs counts it once. Data: R E-bond_instrument.is_secured, R E-bond_instrument.payout_cycle, R instrument_rating.grade (new); FEAT-009 XC-31.
8. **FEAT-242.AC-8 Watched and bought** (FR-008, FR-009, FR-011, FR-012) — Given bond A is watched at two brokers with the own coupon 9.60, when the engine is asked to change it, then (1) while the bond is watched the new value 9.70 is stored for both entries, (2) an emptied value is removed from both, (3) after the Move the engine refuses any change with the error `conflict` and the stored value stays, and (4) Remove of an entry leaves no own value of that entry behind. Data: C bond_position.own_values (new), U bond_position.own_values (new), D bond_position.own_values (new), C E-change_log.new_value; DBC-22, DBC-24.

The rows of AC-7. The rows m and o have no own value and stand in FEAT-240:

| Row | Website | Own value | Shown |
|---|---|---|---|
| a | BB+ | AAA | the red sign of BB+, and an orange box "Your rating AAA is better than the website: BB+" with "To keep you safe, the app uses BB+ for its warnings." |
| b | AA | D | the red sign of D |
| c | Unsecured | Secured | under "Found" the red line "1 risk sign: Unsecured" stays; no tag; under the box "Website: Unsecured" and in red "No assets protect your money." |
| d | Secured | Unsecured | the red sign "Unsecured"; the box is red with "No assets protect your money."; no More |
| e | At maturity | Annual | the amber sign "At maturity" |
| f | no rating known | AA | the amber sign, and "No website confirms this rating." |
| g | CARE lowered it from AA to AA- | AA | the red sign "Rating lowered" and the red box with "AA to AA-" stay |
| h | AA | AA+ | no sign, and an orange box "Your rating AA+ is better than the website: AA" with "To keep you safe, the app uses AA for its warnings." |
| i | maturity 14 Mar 2024 | 14 Mar 2030 | the red sign "Already ended" and the message with 14 Mar 2024 |
| j | maturity 14 Mar 2030, or none known | 14 Mar 2024 | the red sign "Already ended" and the message with 14 Mar 2024 |
| k | maturity 14 Mar 2024 | "No end date" | as row i, and the red sign "No end date" |
| l | maturity 14 Mar 2024 | 10 Jan 2023 | the message names the website's date, 14 Mar 2024 |
| n | Secured, assets cover 60 percent | Unsecured | the red sign "Unsecured" in place of "Low asset cover": one fact, one sign, the worse one |
| p | CARE watches AA with a negative direction | AAA | the orange early warning stays |

The rows of XC-14. Row 1, 6 and 9 are those of FEAT-240 XC-15: 110 percent of principal; Unsecured; not known.

| Row | What is known | Own value | Box | Tag | Remark | More |
|---|---|---|---|---|---|---|
| 10 | row 1 | Unsecured | Unsecured, own and red | none | "Website: Secured" with "Use it", then "No assets protect your money." | no |
| 11 | row 6 | Secured | Secured, own | none | "Website: Unsecured" with "Use it", then "No assets protect your money." in red | no |
| 12 | row 9, or a Fetch without "Found" | Secured | Secured, own | none | "Website: nothing found" | no |

### Cross-cutting criteria (security, accessibility, privacy, audit, performance)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-242.XC-1 | SEC-01, SEC-15 | Given the form with own values, when it reads or saves, then (1) every call goes through the engine with the nonce of this start, and (2) a call without the nonce answers 401 and changes nothing. |
| FEAT-242.XC-2 | SEC-03, SEC-12 | Given Hide amounts is on, when the form shows an own Face Value, then (1) it shows like the website's face value, because a fact of the market is no amount of the owner, and (2) the preview in the recent-apps view stays hidden on Android 13 and newer. |
| FEAT-242.XC-3 | SEC-09, SEC-18 | Given a request with an own coupon of 950, an unknown key, a rating without an agency or an own ISIN, when it reaches the engine, then (1) the answer is 400 `validationError` with the name of the field, (2) nothing of the request is stored, and (3) the answer holds neither the value nor an internal text. |
| FEAT-242.XC-4 | SEC-16 | Given a request that names an official fact outside `ownValues`, when it reaches `createBond` or `updateBond`, then (1) the answer is 400, and (2) the website's facts and the history of the websites are unchanged. |
| FEAT-242.XC-5 | privacy (DC-011), SEC-05, SEC-14, SEC-20 | Given own values are stored, when the owner uses the app and a Fetch runs, then (1) no request to a website holds an own value, (2) they stand only in the database and in the owner's backup, (3) every request to a website goes through the look-up of FEAT-009 with its HTTPS rule and its size cap (FEAT-009 XC-3 and XC-5), and (4) a website that answers a page of an unexpected shape changes no own value. |
| FEAT-242.XC-6 | accessibility: TalkBack and touch — (1) to (4) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given TalkBack is on, when the owner moves over the boxes, then (1) a box reads label, value, whose it is and "Edit", for example "Coupon, 9.60 percent, your value. Website: 9.50. Edit.", (2) after Enter the focus is on the same box and the new value is read, (3) a wrong input is read at once, (4) after "Use it" the focus is on the box, and (5) every box, pencil and button is at least 48 dp high and wide. |
| FEAT-242.XC-7 | accessibility: letters and contrast | Given letters at 200 percent and a width of 320 dp, when a box is closed, open, wrong or has an own value, then (1) no text is cut or covered, (2) the open box and its message stand above the keyboard, and (3) text has a contrast of at least 4.5:1 and the pencil of at least 3:1. |
| FEAT-242.XC-8 | performance (NFR-PERF-002) | Given the phone is offline after a Fetch, when the owner edits all 11 boxes, then (1) each edit shows within 100 ms on the reference phone, and (2) no call to the engine is made before Save. |
| FEAT-242.XC-9 | audit (DBC-24, NFR-OBS-003) | Given own values are saved, changed and removed while the bond is watched, when the Change Log is read, then (1) each entry of the bond has one row for each change with the fact, the earlier value and the new one, (2) no log line of the engine holds one of the values, and (3) two changes of one fact in the same millisecond, or after the clock was set back, are both stored, the later one with the later time. |
| FEAT-242.XC-10 | typing a Face Value | Given the Face Value box is open, when the owner types 10000000, then (1) the box shows 1,00,00,000 while typing, (2) the cursor stays behind the digit typed last, also in the middle of the number, and (3) the stored value is 1000000000 paise. |
| FEAT-242.XC-11 | one place to read | Given a bond watched at two brokers, with own values at none, one and all facts, with an own "No end date", with an own payout cycle "At maturity", and a bond of the old app, when a page reads `v_bond_fact`, then (1) each entry has one row, (2) each fact gives the value that counts and beside it the website's value, (3) `fact_sources` says "user" for exactly the own values, the key `rating` of an own rating pair included, (4) the maturity date is empty when no end date counts, and the credit day is empty when "At maturity" counts, and (5) no page reads a fact column of `bond_instrument` directly. |
| FEAT-242.XC-12 | one list of grades | Given the word list of the grades in the contract, when it is compared with the engine's table and the app's list, then (1) all three hold the same 26 grades in the same order, (2) the app adds Unrated at the end, (3) CCC+, CCC-, CC+, CC-, C+ and C- are accepted as own ratings and give the red sign, and (4) AAA+, D- and AAAA are refused with `validationError`. |
| FEAT-242.XC-13 | "No end date" of the owner (issue 523) | Given the Maturity Date box is open, when the owner chooses "No end date", then (1) the box reads "No end date" as the owner's own, (2) under it stands what the website says, and (3) no next interest date is worked out from a date. A tap on a year or a month of the calendar only turns the page; only a tap on a day is an answer. |
| FEAT-242.XC-14 | an own value of Security (FE-D-17, FE-D-26) | Given a bond of a row of the table "The rows of XC-14", when the form shows it, then (1) box, remark and "More" are those of the row, (2) there is no tag and no sign "Low asset cover", (3) "No assets protect your money." stands whenever the website or the own value says Unsecured, and (4) "Use it" brings tag, remark and "More" back. |
| FEAT-242.XC-15 | an own rating beside the messages (FE-D-28 to FE-D-31) | Given the owner entered an own rating, when the form shows the bond, then (1) every message about the websites' ratings stays, (2) the list of the ratings and the window Rating history do not name the own one, (3) the boxes Rating and Rating Agency stay red when the agency of the shown rating is in the red box, and (4) the grade in the box decides about "Extra support (CE)": an own AAA(CE) opens the box, an own AAA over the AAA(CE) of a website opens none. |
| FEAT-242.XC-16 | WL-D2, the outline of the company cards on the page of the own values (FE-D-38) | Given the ledger with a card in Danger, Maturing, Watching, Ended and one without a company name, when it shows, then (1) every card has a line of 2 dp in #7B8B9C on all four sides, and (2) the line of the card in Danger is red, and its thick red left edge stays. The space between the cards, the loading cards, the contrast and large letters stand in FEAT-022.AC-7 and FEAT-041.AC-1. |
| FEAT-242.XC-17 | AF-A14, one outer card for the whole app (FE-D-39) | Given the ledger, the Details, the Add form and a red problem box, when they show, then (1) each outer card is the shared `AppCard` with a line of 2 dp in #7B8B9C, (2) ALERTS with a lowered rating has a red line and no thick edge, the alert and the problem box have both, (3) 24 dp lie between two cards of Details, (4) with 320 dp and letters at 200 % nothing overflows, and the red line has a contrast of at least 3:1, and (5) no file of a page draws an outer card itself. A later page (Portfolio, Goals, Dashboard, Settings) takes this card. |
| FEAT-242.XC-18 | WL-C44, the form in five cards (FE-D-40) | Given the Add form or Edit target, before or after a Fetch, when it shows, then (1) five shared cards stand 24 dp apart: the lookup, A, B, C and D; Coupon and Expected Yield stand side by side at the start of B, (2) A to D begin with a band in #E3E9EE over the full width with a line of 1 dp under it; "Optional" is white with a line, and all words have a contrast of at least 4.5:1, (3) Save, "I already bought this bond" and Cancel stand below the cards, (4) Save with a wrong value puts the cursor in the first such box from top to bottom and brings it into view, in every card, also when the cursor is in it already, and (5) with 320 dp and letters at 200 % nothing overflows. |
| FEAT-242.XC-19 | WL-C45, values the owner changed (FE-D-43) | Given an own value in one of the 11 boxes, when form, Edit target or Details show, then (1) a value that differs from the website's has an orange box with "You changed this. Website: ..." and "Use it"; a red box of a danger stays red and has the same line, (2) above Save one orange box counts and names all of them, and Save works, (3) the same value as the website's, or a fact no website told, does not count, (4) a better own rating has the box "Your rating ... is better than the website: ...", also a grade better than BB+ beside Unrated, and the warnings stay those of the worse rating, (5) Details has the line "You typed this. Website: ..." under such a fact, and (6) with 320 dp and letters at 200 % nothing overflows. |
| FEAT-242.XC-20 | WL-C44, the layout is never touched (FE-D-48) | Given any page of the Watchlist, when a change moves, widens, narrows, adds or removes something on it, then (1) a test fails and names the part with its approved and its new place, and (2) the approved places change only in a commit with the line "Layout-approved: Developer", the date and the Developer's words (guard G-016). |
| FEAT-242.XC-21 | NFR-UX-003, NFR-CMP-001, WL-C45, every page as approved (test plan 9.11) | Given each state of the Watchlist pages at 360 and 412 dp and with letters at 100, 115 and 200 %, when a pull request changes the app, then (1) each page is compared with its approved picture, (2) any difference fails, and (3) a new picture counts only after somebody looked at it and approved it. |
| FEAT-242.XC-22 | NFR-UX-007, NFR-CMP-001, the main journeys in the whole app (test plan L5) | Given the whole app with its own engine on Android 9 and on the newest Android, and saved answers in place of the websites, when a pull request changes the app, then (1) every journey of TC-89 to TC-98 reaches its end, (2) Back closes only the uppermost thing, (3) without network and without the websites the saved bonds stay on the page, and (4) an app that is closed during Save has the whole bond or nothing after the next start. |
| FEAT-242.XC-23 | NFR-CMP-002, NFR-FLX-002, the update of an installed older app (test plan 9.6) | Given the first app that can save bonds (database version 3) with a bond at two brokers, a bond with an own value, and an alert, when the app of today is installed over it on Android 9 and on the newest Android, then (1) the Watchlist and Details show every bond, broker, own value and alert, (2) every row and value of the older database is still there and no row of the owner is doubled, (3) the safety copy holds the same rows, and (4) the next Save works. |
| FEAT-242.XC-24 | AF-A15, every company name in the blue of the ISIN (FE-D-52) | Given any place of the Watchlist that names a company (card, alert, Details, form, Edit target, windows, share picture, ISIN hint, list of bonds, message), when it shows, then (1) the name stands in the blue of the ISIN, #2A4A9C, weight 600, on #E7EDFB, with a contrast of at least 4.5:1, (2) in a sentence only the name has this look, whatever signs it holds, the full stop follows it directly, and the spoken text is the one of before, (3) a name the owner changed stays orange, a name a Sync changed stays blue, and "Company name missing", an ISIN in place of the name and the open field keep their look, (4) at 360 and 412 dp and with letters at 200 % a long name wraps and nothing is cut, and (5) a test finds a name without this look. A later page (Portfolio, Goals, Dashboard, Settings) uses the same shared part. |
| FEAT-242.XC-25 | SEC-09, SEC-18, IR-002, the engine and its contract (test plan 8.6) | Given the running engine with saved answers in place of the websites, when 100 requests for each built operation are made from `contracts/openapi.yaml`, right and broken ones, then (1) every answer has a status, a form and headers of the contract, (2) none is an error 500, (3) without the key of the app nothing is answered, (4) a request that is right by the contract is refused only by a rule between fields, and (5) each built operation gives its documented success at least once. |
| FEAT-242.XC-26 | SEC-09, SEC-14, SEC-18, the engine under attack (test plan 9.2) | Given the running engine with invented bonds in a network without a way out, when OWASP ZAP attacks every built operation, then (1) it has no finding, (2) each operation gave its success answer at least once, so that the attacks came through to its code, and (3) no website can be reached. |
| FEAT-242.XC-27 | NFR-CAP-001, NFR-CAP-002, the engine with the full data set (test plan 9.1, 9.16) | Given 500 bonds, 10,000 payments, 1,000 alerts and 5,000 cached bonds, all invented, in a network without a way out, when every operation of the pages runs 20 times and then 9 reads a second and a write every 2 seconds run for 60 seconds beside a Sync, then (1) each operation stays within its limit (reads 200 ms at p95 and 500 ms at p99, writes 300 ms and 800 ms), (2) the engine takes at most 150 MB and starts within 3.5 seconds, and (3) nothing is refused, locked or damaged. |
| FEAT-242.XC-28 | NFR-MNT-001, the strength of the engine tests (test plan 8.5) | Given the rules of every feature, when mutmut plants one small change after another in them, then (1) the tests notice at least 70 % of the changes, (2) the code of the app itself is not touched, and (3) the script fails under that share. |
| FEAT-242.XC-29 | NFR-PERF-001, NFR-CAP-001, the list without work it never shows | Given watched bonds of every kind, when the list is asked, then (1) every bond in it is the same, byte for byte, as in its Details, (2) a bond without a rating and without a fact of a website keeps its past, and (3) every write of trades shows in the next list. |
| FEAT-242.XC-30 | NFR-PERF-004, SEC-16, requests checked without the large library | Given the rules made from the contract, when a request arrives, then (1) it is refused or let through exactly as by the library, at the same places, by the same rules and in the same order, (2) the library is loaded for no request of the contract, (3) a kind of rule that the small check does not know goes to the library, and a test tells it, and (4) without the library such a request ends with an error and never passes unchecked. |
| FEAT-242.XC-31 | NFR-PERF-004, the engine compiled in the app | Given the source of one commit, when the app is built, then (1) it holds only compiled files of the engine and the start file main.py, the same in two builds, (2) a changed source gives new code, (3) a fault ends the build, and (4) an installed older app runs the new code after the update. |
| FEAT-242.XC-32 | NFR-PERF-004, NFR-CAP-001, worked-out facts kept for the list | Given a list that was asked before, when it is asked again, then (1) a bond with the same stored rows on the same day in India is not worked out again, (2) after every write and on another day, also with the clock set back, each answer is byte for byte the one without this memory, (3) one answer uses one day, and (4) at most 1,000 bonds are kept, only of one day. Details, Fetch and Save never use this memory. |

### Criteria that do not apply

- **Copy and localisation:** English only; the exact words stand in the criteria, in the limits table and in "Screen reader" of §11.
- **Defaults:** no own value; a closed box shows what the website said.
- **Lists:** the choices of the fixed boxes stand in the limits table, in that order; no paging.
- **Notifications:** none; Alerts go on with the websites' ratings.
- **Destructive actions:** "Use it" removes one typed value; no question is asked, because the owner can type it again.
- **Event-driven system behaviour:** written in EARS as the requirements above.

## 3. Edge cases

Each scene is testable; its mark is **Blocker**, **Accepted risk** (with its owner) or **Not applicable** (with the reason).

| # | Kind | Scene | Expected | Mark |
|---|---|---|---|---|
| 1 | Empty | The owner opens a box and presses Enter without a change; the owner empties a box whose website value is empty too. | No own value; no line under the box. | Blocker |
| 2 | Duplicate | The owner enters 9.5 while the website says 9.50, or "example finance limited" for "Example Finance Limited". | 9.5 is the same number: no own value. Another writing of a name is an own value. | Blocker |
| 3 | Permission | — | No permission of Android is used. | Not applicable — no permission |
| 4 | Outside-call failure | The Fetch ends with "Offline" and the owner fills 5 boxes. | The 5 own values show; "Website: nothing found" under each. | Blocker |
| 5 | Concurrency | The owner has a box open while the answer of a Fetch arrives. | The box stays open with the typed text; the line under it shows the new website value. | Blocker |
| 6 | Boundary values | Coupon 0, 100, 100.0001; credit day 1, 31, 32; Face Value 0.01 and 1,00,00,00,000.01; name of 120 and 121 characters; the days 1 Jan 1990 and 31 Dec 2199. | The last of the first three lists and the longer name are refused with their messages; both days are allowed. | Blocker |
| 7 | Malformed data | "9.5.5", "9,5", "abc" pasted into Coupon; "₹ 1,00,000" pasted into Face Value. | The first three show the message; the last is taken as 1,00,000. | Blocker |
| 8 | Timing and interruption | Android ends the app while a box is open and nothing is saved. | The form starts empty, as today; nothing half-saved exists. | Blocker |
| 9 | Special characters | A company name with an emoji, a Hindi word, two spaces and a line break pasted into it. | Emoji and Hindi stay; two spaces and a line break become one space. | Blocker |
| 10 | Three kinds of empty | The website said nothing, the owner emptied the box, the owner typed only spaces. | All three: no own value. | Blocker |
| 11 | Time | An own maturity date of 29 Feb 2032, of yesterday, and of today. | All three are allowed. The one of yesterday gives the sign "Already ended" and its message; the one of today gives nothing (FEAT-240 XC-14). | Blocker |
| 12 | Must-not rules | — | An own value must not change a website's value, must not be sent to a website, must not remove a risk sign, must not write a row in the websites' history, must not change after the Move, must not make a Fetch by itself. Each one has a case in §8. | Blocker |
| 13 | Blockers versus accepted risks | The owner types 83.4 for 8.34. | It is inside the limits and is taken; "Website: 8.34" stands under it. | Accepted risk — owner: the Developer; the line under the box shows the mistake |
| 14 | State check | Each of: before a Fetch, "Checking", "Found", "Not Found", "Offline", "No answer", "App error", waiting time. | Pencils after "Found", "Not Found", "Offline" and "No answer". While a new Fetch of the same ISIN runs or waits, own values stay visible and boxes stay closed. | Blocker |
| 15 | Network loss mid-action | The line is cut while the owner edits. | Nothing changes: editing needs no line. | Blocker |
| 16 | Scale limits | All 11 boxes have own values and 6 agencies rate the bond. | All boxes show, and of the agencies three and "and 3 more agencies"; the form scrolls without a jump. | Blocker |
| 17 | Role change mid-session | — | One owner, one role. | Not applicable — one role |
| 18 | Partial success | Save sends 11 own values and one is wrong. | Nothing is stored; the form goes to the wrong box (XC-3). | Blocker |
| 19 | Combined conditions | Own Payout Cycle "Monthly" while the website says "At maturity" and gives no credit day. | The amber sign stays; Interest Credit Day can now be filled; the next interest date is hidden until Save. | Blocker |
| 20 | Error copy | — | The messages of the limits table in §11, word for word; for a bought bond "This bond is in your Portfolio. Its values can no longer be changed." | Blocker |
| 21 | Offline and sync conflict | Own values were typed offline; then the same ISIN is found. | The own values stay and the website lines fill (AC-4). | Blocker |
| 22 | App lifecycle | The app goes to the background with a box open and comes back. | The box is still open with its text; on a restart by Android the form starts empty. | Blocker |
| 23 | Rate limit reached | The Fetch must wait 30 s. | The own values stay; editing goes on; no own value counts as a request. | Blocker |
| 24 | Edit conflict | The bond is bought in one view while an older view sends a change. | `conflict`; the stored value stays; the message for a bought bond shows. | Blocker |
| 25 | Other user's data | — | One owner on one phone. | Not applicable — one owner |
| 26 | Deep link into the feature | — | No link opens the form. | Not applicable — no deep links |
| 27 | Old app version | An app without this feature opens the database of version 3. | It refuses the newer file, as planned in FEAT-237. | Accepted risk — owner: the Developer; Android installs no older version over a newer one |

## 4. Business rules and dependencies

### Business rules

The rules live once in `design/db/coverage/business-rules.json` and `docs/planning/db_claude_core_rules_psrs_20261209.json`; the owner of all is the Developer. DBC-24, DBC-28, DBC-34, DBC-35 and DBC-39 get the new words of §11 before the build.

| Rule | Statement | Where this feature meets it |
|---|---|---|
| DBC-28 (B10), new words | The website's value is never edited; the owner can put an own value beside it. | AC-1, XC-4 |
| DBC-24 (B7), new words | On the Watchlist everything the owner entered can be changed and deleted; from the Portfolio on nothing. | AC-8 |
| DBC-22 (B6) | Remove leaves no trace. | AC-8 (4) |
| DBC-10 (B18) | The Move removes the entries at other brokers. | their own values go with them; those of the bought entry stay |
| DBC-34 | Credit day: Move form, else own value, else the website. | new words in §11 |
| DBC-39 | A failed Fetch never blocks Save. | AC-2 |
| DBC-03 (B1) | A company is known by its issuer code or its name. | an own name counts for this rule only when no website gave one |
| DBC-27 (C-SCHED) | The hint for a payout is face value, coupon and cycle times quantity. | uses the value that counts; new words in §11 |

### Dependencies

| Operation | Features that use it |
|---|---|
| `createBond` | FEAT-009, FEAT-011, FEAT-012, FEAT-013, FEAT-014, FEAT-020, FEAT-021, FEAT-042, FEAT-118, FEAT-242, FEAT-243, FEAT-246 |
| `lookupIsin` | FEAT-009, FEAT-010, FEAT-012, FEAT-199, FEAT-240, FEAT-242, FEAT-249 |
| `updateBond` | FEAT-018, FEAT-035, FEAT-042, FEAT-118, FEAT-242, FEAT-246 |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `bond_instrument` R | `applyLookup`, `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getPayments`, `getSyncState`, `getWatchDetail`, `getWatchMonths`, `markChangesSeen`, `moveBond`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `setWatchSort`, `triggerSync` |
| `bond_position` RU | `deleteWatchBond`, `getBondFacts`, `getBondHistory`, `getBonds`, `getDashboard`, `getGoalDetail`, `getGoals`, `getWatchDetail`, `getWatchMonths`, `moveBond`, `searchEntities`, `setWatchSort` |
| `change_log` C | `deleteWatchBond`, `getBondHistory`, `getWatchDetail`, `moveBond`, `searchEntities` |

| depends on → | FEAT-009 | FEAT-014 | FEAT-020 | FEAT-021 | FEAT-200 | FEAT-237 | FEAT-240 | FEAT-241 | FEAT-242 | FEAT-243 | FEAT-245 | FEAT-246 | FEAT-247 | FEAT-248 | FEAT-249 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FEAT-009 | — |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-014 |  | — |  |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-020 |  |  | — |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-021 |  |  |  | — |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-200 | ● |  |  |  | — |  |  |  |  |  |  |  |  |  |  |
| FEAT-237 |  |  |  |  |  | — |  |  |  |  |  |  |  |  |  |
| FEAT-240 | ● |  |  |  |  | ● | — |  |  |  |  |  |  |  |  |
| FEAT-241 | ● |  |  |  |  |  |  | — |  |  |  |  |  |  |  |
| FEAT-242 | ● |  | ● |  |  | ● | ● |  | — |  |  |  |  |  |  |
| FEAT-243 |  |  |  | ● |  |  | ● |  | ● | — |  |  |  |  |  |
| FEAT-245 |  |  |  |  |  |  |  |  |  |  | — |  | ● |  | ● |
| FEAT-246 |  |  |  | ● |  |  |  |  | ● |  |  | — |  |  |  |
| FEAT-247 |  | ● |  |  |  |  |  |  | ● |  |  |  | — |  |  |
| FEAT-248 | ● |  |  |  |  |  |  |  |  |  |  |  |  | — |  |
| FEAT-249 | ● |  |  |  |  |  | ● |  |  |  |  |  |  |  | — |

What crosses each link, and whether this feature's change crosses it:

- **FEAT-237 Fetch merge:** gives the websites' values, the check of their limits, the line for old data and database version 3. It must be built first. Crossed.
- **FEAT-240 Rating messages and Security box:** shows the messages, the tag and the window that stand under the own values. It must be built first. Crossed.
- **FEAT-021 Source Note + Save + chips:** builds `createBond` and sends `ownValues` with it. It calls the storing function of this feature.
- **FEAT-035 Overflow bottom-sheet actions:** builds the change after Save (see §11 "Changing after Save") through `updateBond`.
- **FEAT-030, FEAT-033 Move:** nothing to build for own values: the trigger locks them when the Holding exists.
- **FEAT-034, FEAT-036 Remove:** nothing to build for own values: they stand in the row that Remove deletes. When it was the last entry of the bond, Remove also calls the function of FEAT-237 that deletes the bond with its facts and ratings (DBC-32).
- **Every page that shows a bond** (FEAT-022, FEAT-025, FEAT-026, FEAT-103 and the Portfolio pages): reads the view `v_bond_fact` and not the columns of `bond_instrument`.

## 5. Paths

### Happy path

The owner sees a wrong coupon after a Fetch, types the right one, and the form shows both.

- **Starting state:** the form shows bond A after "Found".
- **Steps:**
  1. The owner taps the pencil of Coupon.
  2. The box opens with 9.50 in it and the number keyboard.
  3. The owner enters 9.60 and presses Enter.
  4. The app checks the value and closes the box.
  5. The box shows 9.60 as the owner's own, with "Website: 9.50" and "Use it" under it.
- **Finished when:** the box reads 9.60 as the owner's value and the website's value stands under it. The value is stored at Save (FEAT-021).

### Alternate routes (still a successful outcome)

| Route | What decides it | Steps | End state |
|---|---|---|---|
| A1 Fixed answers | the box is Rating, Rating Agency, Payout Cycle, Issuer Type, Listing Status or Security | the pencil opens the list; a choice closes it | the choice is the own value |
| A2 Date | the box is Maturity Date | the calendar opens, with the button "No end date" | a day, or "No end date" |
| A3 Empty box | no website has the fact | as the happy path | "Website: nothing found" |
| A4 Back | "Use it", an emptied box or the same value | one tap or Enter | the website's value |
| A5 No change | Android Back while a box is open | the box closes | the earlier value |
| A6 Without a Fetch that found the bond | "Not Found", "Offline" or "No answer" | the owner fills the boxes that are known | own values only |

### Error path for every step

| Step | Failure | What decides it | What the owner sees | What the owner can do |
|---|---|---|---|---|
| 1 | the box is Interest Credit Day of a bond that pays at maturity | the Payout Cycle that counts | "This bond pays at maturity. Change the Payout Cycle first." | change the Payout Cycle |
| 1 | the box is Rating Agency with an own rating Unrated | the pair | "None", without a pencil | change Rating |
| 2 | the keyboard covers the box | the size of the screen | the form scrolls until the box and its message stand above it | nothing is needed |
| 3 | a value outside the limits | the limits table | the message of that field; the text stays | correct it, or Android Back |
| 4 | the owner taps another pencil while a wrong text stands | the check | the first box stays open with its message | correct it, or empty it |
| 5 | Save is refused by the engine | 400 or 409 | the form goes to the named box, or the message for a bought bond | correct it |

### Failures the app handles

| Operation | Code | What the app does |
|---|---|---|
| `lookupIsin` | all | as FEAT-009; own values stay (AC-4) |
| `createBond` | 400 `validationError` | opens the named box with its message |
| `updateBond` | 400 `validationError` | the same |
| `updateBond` | 409 `conflict` | "This bond is in your Portfolio. Its values can no longer be changed." |
| `updateBond` | 412 | reads the bond again and shows the newer values |

### Screen states

| State | Shown |
|---|---|
| Idle | the form before a Fetch, without pencils |
| Loading | "Checking"; the boxes are closed |
| Empty | "—" or "Not known" with a pencil |
| Error | the message under the box |
| Partial | website's values and own values side by side, each marked |
| Success | the own value with the website's under it |
| Conflict | the message for a bought bond |
| Offline | pencils work; nothing is sent |

### Flow diagram

```mermaid
stateDiagram-v2
    [*] --> Website: Fetch ended
    Website --> Open: pencil
    Open --> Website: Back, empty or the same value
    Open --> Wrong: outside the limits
    Wrong --> Open: typing goes on
    Open --> Own: valid value
    Own --> Open: pencil
    Own --> Website: Use it
    Own --> Own: same ISIN fetched again
    Own --> [*]: another ISIN, cleared
    Own --> Stored: Save
    Stored --> Stored: changed while watched
    Stored --> Locked: Move to Portfolio
    Stored --> [*]: Remove
    Locked --> [*]
```

## 6. Flow edges

| Edge | Answer |
|---|---|
| Abandonment and return | The owner leaves the form: typed own values stay until the app is closed or another ISIN is fetched. |
| Prerequisites | A Fetch has ended with one of the four states of FR-001; the ISIN has the right form. |
| Multi-actor steps | none — only the owner. |
| Timing and expiry | none — an own value does not expire; it stays until the owner removes it or Remove deletes the entry. |
| Reversal | "Use it" at any time before the Move; after the Move none. |
| Cross-device continuation | Not supported: one phone. Stored own values are part of the backup. |
| End states | Not saved (in the form) · Stored (Watchlist) · Locked (Portfolio, "This bond is in your Portfolio. Its values can no longer be changed.") · Gone ("Use it", another ISIN, Remove). |

## 7. Roles and data

### Roles

- **Permission-based view:** one role, the owner.
- **New versus returning owner:** the same; a bond saved before this feature has no own values.

### Data collected and where it lives

| Input | Field | Rules | Where it lives |
|---|---|---|---|
| typed or chosen value | one of the 11 facts | the limits table of §11, checked in the app and in the engine | in the form until Save, then `bond_position.own_values` |
| choice "No end date" | Maturity Date | instead of a date | the same, as `"noEndDate"` |

### Data per criterion

| Criterion | Data (element, action, rule) |
|---|---|
| AC-1 | R E-bond_instrument.coupon_percent; the own value lives in the form until Save. |
| AC-2 | none — nothing is stored before Save. |
| AC-3 | R E-bond_instrument.coupon_percent; no own value is left. |
| AC-4 | U E-bond_instrument.coupon_percent (by FEAT-237); the own value stays in the form. |
| AC-5 | none — a wrong value is never stored. |
| AC-6 | R instrument_rating.grade (new), R instrument_rating.rating_agency (new). |
| AC-7 | R E-bond_instrument.is_secured, R E-bond_instrument.payout_cycle, R instrument_rating.grade (new); FEAT-009 XC-31. |
| AC-8 | C bond_position.own_values (new), U bond_position.own_values (new), D bond_position.own_values (new), C E-change_log.new_value; DBC-22, DBC-24. |

### New data elements

| Element | Meaning | Type and limits | Required | Owner and class |
|---|---|---|---|---|
| `bond_position.own_values` | the own values of this entry, one key for each fact | a JSON object of at most 1,000 characters, checked by the database; keys and values checked by the engine; empty = none | no | the Developer; internal, the owner's entry |
| `v_bond_fact` | a view: for each Bond Position the value that counts and whose it is, for each fact but the rating | worked out when read | — | the Developer |

The change request adds the row to `design/db/coverage/data-requirements-inventory.json` and to `design/db/governance/classification.json`.

### History and deletion

Each stored, changed or removed own value is one row of `change_log`, action `fieldFilled`, whose meaning becomes "a field was filled or changed". Remove deletes own values and their history with the entry (DBC-22). Of a bought bond both stay for good (DBC-23).

### Error paths, their tests and safe answers

Each row of the §5 error table has a case in §8. An answer names the field and the code, never the value.

## 8. Test cases

Every case verifies one criterion. Common to all unless a row says otherwise: **owner** the Developer; **test data** the synthetic bond A, never a real entry; **setup** the form with a stand-in for the engine, or an empty database of version 3; **after** the folder is deleted. Automated cases live in `apps/frontend/test/features/watchlist/feat242_*_test.dart` (TC-57 in `feat022_card_line_test.dart`) and `apps/backend/tests/test_feat242_*.py` and carry their IDs in their names. Each case is written before its code and fails first.

### Test cases

| TC | Criterion | Kind | Given | Steps | Then | Level | Tags | Priority |
|---|---|---|---|---|---|---|---|---|
| FEAT-242.TC-1 | AC-1 | positive | the form with bond A after "Found" | 1. Tap the pencil of Coupon. 2. Enter 9.60. 3. Press Enter. | 9.60 as own; "Website: 9.50" and "Use it"; the other boxes unchanged | widget | feature, regression · automated | critical |
| FEAT-242.TC-2 | AC-1 | positive | the same form | 1. Change each of the 11 boxes once, by typing, list or calendar. | 11 own values, each with its website line | widget | feature · automated | critical |
| FEAT-242.TC-3 | AC-1 | negative | the same form | 1. Look for a pencil at the ISIN and at Expected Yield. 2. Open Coupon. 3. Press Android Back. | no pencil at either; no own value after Back | widget | feature · automated | critical |
| FEAT-242.TC-4 | AC-2 | positive | "Found" without a maturity date; then "Not Found", "Offline" and "No answer" | 1. Fill an empty box in each state. | the own value with "Website: nothing found" and no button, 4 times | widget | feature, regression · automated | critical |
| FEAT-242.TC-5 | AC-2 | negative | before a Fetch, while "Checking", after "App error" | 1. Look for pencils. 2. Tap a box. | 0 pencils; no box opens | widget | feature · automated | critical |
| FEAT-242.TC-6 | AC-3 | positive | Coupon with the own value 9.60 | 1. Tap "Use it". | 9.50 as the website's; no line | widget | feature, regression · automated | critical |
| FEAT-242.TC-7 | AC-3 | negative | Coupon with the own value 9.60 and an empty website value | 1. Look for "Use it". 2. Empty the box. | no button; the box shows "—" | widget | feature · automated | scheduled |
| FEAT-242.TC-8 | AC-3 | boundary | Coupon with the own value 9.60, website 9.50 | 1. Enter 9.5, then 9.5000, then 9.5001. | no own value for the first two; an own value for the third | unit | feature · automated | critical |
| FEAT-242.TC-9 | AC-4 | positive | own coupon 9.60; the engine now says 9.55 | 1. Fetch the same ISIN. | 9.60 with "Website: 9.55" | widget | feature, regression · automated | critical |
| FEAT-242.TC-10 | AC-4 | negative | own coupon 9.60 | 1. Fetch another ISIN. 2. Start again and tap the cross. | no own value in both | widget | feature, regression · automated | critical |
| FEAT-242.TC-11 | AC-4 | boundary | own coupon 9.60; the ISIN is changed by one letter and back | 1. Fetch the first ISIN again. | 9.60 is back, because no other ISIN was fetched | widget | feature · automated | scheduled |
| FEAT-242.TC-12 | AC-5 | negative | each number and text field | 1. Enter the wrong values of edge cases 6 and 7. | the message of the field; the text stays; no own value | widget | feature, regression · automated | critical |
| FEAT-242.TC-13 | AC-5 | positive | Coupon open with 950 and its message | 1. Change it to 9.50 and press Enter. | the message is gone; the box is closed | widget | feature · automated | critical |
| FEAT-242.TC-14 | AC-5 | boundary | the boundary values of edge case 6 | 1. Check each in the app and in the engine. | the same answer in both for every value | unit | feature, regression · automated | critical |
| FEAT-242.TC-15 | AC-6 | positive | CARE AA- shown; then a Fetch with ICRA A+ as the shown rating | 1. Choose AA. 2. Fetch again. 3. Tap "Use it" at Rating Agency. | AA and CARE as own; the same after the Fetch, with "Website: A+" and "Website: ICRA"; then A+ and ICRA | widget | feature, regression · automated | critical |
| FEAT-242.TC-16 | AC-6 | negative | own rating AA by CARE | 1. Read the line with all ratings. | it names no own rating | widget | feature · automated | critical |
| FEAT-242.TC-17 | AC-6 | boundary | the owner chooses Unrated | 1. Look at Rating Agency. | "None", closed; the red sign of Unrated | widget | feature · automated | scheduled |
| FEAT-242.TC-18 | AC-7 | negative | rows a, c, e, f and g of AC-7 | 1. Show each bond. | the sign or line of the website stays, with the words of the row; at row c "1 risk sign: Unsecured" stands under "Found" before and after the own value "Secured" | widget | feature, regression · automated | critical |
| FEAT-242.TC-19 | AC-7 | positive | rows b and d of AC-7 | 1. Show each bond. | the sign of the own value shows, counted once | widget | feature, regression · automated | critical |
| FEAT-242.TC-20 | AC-7 | boundary | row h; BBB- against BB+ | 1. Show each bond. | no sign at BBB-, the red sign at BB+ | unit | feature · automated | critical |
| FEAT-242.TC-21 | AC-8 | positive | bond A watched at two brokers, own coupon 9.60 | 1. Store 9.70. 2. Store an emptied coupon. | 9.70 in both entries; then no own coupon in both | integration | feature, regression · automated | critical |
| FEAT-242.TC-22 | AC-8 | negative | bond A bought, own coupon 9.60 | 1. Store 9.70 through the engine. 2. Write it straight into the database. | `conflict`; the trigger refuses the second; 9.60 stays | integration | feature, regression · automated | critical |
| FEAT-242.TC-23 | AC-8 | boundary | bond A was bought and is finished; the same ISIN is watched again | 1. Store the own coupon 9.80 for the new entry. | 9.80 for the new entry; 9.60 stays with the finished one | integration | feature · automated | critical |
| FEAT-242.TC-24 | AC-8 | positive | bond A watched at two brokers with own values | 1. Remove one entry. | its row, own values and log rows are gone; the other entry is unchanged | integration | feature · automated | critical |
| FEAT-242.TC-25 | XC-1 | negative | a save with own values and no nonce | 1. Send it. | 401; 0 changes | integration | regression · automated | critical |
| FEAT-242.TC-26 | XC-2 | negative | Hide amounts on, an own Face Value | 1. Show the form. | the face value shows, the owner's amounts are masked | widget | regression · automated | scheduled |
| FEAT-242.TC-27 | XC-3 | negative | the four wrong requests of XC-3 | 1. Send each. | 400 with the field name; 0 changes; the value is not in the answer | contract | regression · automated | critical |
| FEAT-242.TC-28 | XC-4 | negative | `couponPercent` beside `ownValues` in both operations | 1. Send each. | 400; facts and history unchanged | contract | regression · automated | critical |
| FEAT-242.TC-29 | XC-5 | negative | own values stored; a Fetch with recorded requests, then a Fetch whose websites answer pages of an unexpected shape | 1. Look the ISIN up. 2. Look it up again. | none of the recorded requests holds an own value; after both the own values are unchanged | integration | regression · automated | critical |
| FEAT-242.TC-30 | XC-6 | positive | the semantics of all boxes in their states | 1. Read them. 2. Edit, use a wrong value, tap "Use it". | the words and the focus of XC-6; every target at least 48 dp | widget | feature, regression · automated | critical |
| FEAT-242.TC-31 | XC-6 | positive | Retired 2026-12-28, not run. Before: TalkBack on the Developer's phone, test app | 1. Edit Coupon by ear. | each step is spoken; no step needs sight | manual | feature · manual only | critical |
| FEAT-242.TC-32 | XC-7 | boundary | 200 percent letters, 320 dp, keyboard open | 1. Show each state of a box. | nothing is cut or covered; contrast values hold | widget | feature, regression · automated | critical |
| FEAT-242.TC-33 | XC-8 | positive | offline after a Fetch | 1. Edit all 11 boxes. 2. Count the calls. | 0 calls; each edit within 100 ms | widget | feature · automated | scheduled |
| FEAT-242.TC-34 | XC-9 | positive | store 9.60, change to 9.70, remove, for two entries | 1. Read `change_log` and the engine log. | 3 rows for each entry with earlier and new value; no value in the engine log | integration | feature, regression · automated | critical |
| FEAT-242.TC-35 | XC-10 | positive | the Face Value box | 1. Type 10000000. 2. Put a digit in the middle. 3. Delete one. | the commas are right after each key; the cursor stays behind the digit | widget | feature, regression · automated | critical |
| FEAT-242.TC-36 | XC-11 | positive | the entries of XC-11 | 1. Read the view for each entry. 2. Compare every column. | the values, website's values and sources of XC-11 | integration | feature, regression · automated | critical |
| FEAT-242.TC-37 | XC-11 | negative | a planted query that reads `coupon_percent` of `bond_instrument` for a page | 1. Run the check of the readers. | 1 violation with its file; the merge and the rating Alerts are allowed | static | regression · automated | critical |
| FEAT-242.TC-38 | XC-12 | positive | the word list of the contract, the engine's table and the app's list | 1. Compare them. 2. Store each of the 26 grades and Unrated. | equal in words and order; 27 stored | contract | feature, regression · automated | critical |
| FEAT-242.TC-39 | XC-12 | negative | AAA+, D-, AAAA, and AA with an ending that does not exist | 1. Send each as an own rating. | 400 with the field name; nothing stored | contract | feature · automated | critical |
| FEAT-242.TC-40 | XC-9 | boundary | a clock that stands still, then one that goes back 1 hour | 1. Store 9.60 and 9.70 at each clock. | 4 rows, each later than the one before; no error | integration | feature, regression · automated | critical |
| FEAT-242.TC-41 | AC-8 | boundary | all 11 facts with their longest values; the company name of 120 emoji | 1. Store them. 2. Read them. | stored inside the 1,000 characters and read back the same | integration | feature · automated | critical |
| FEAT-242.TC-42 | AC-7 | negative | rows i, k and l of AC-7 | 1. Show each bond. 2. Fetch it again. | sign, message with 14 Mar 2024 and red box stay beside the own value | widget | feature, regression · automated | critical |
| FEAT-242.TC-43 | AC-7 | positive | row j of AC-7, also after "Not Found" and "Offline" | 1. Enter 14 Mar 2024. 2. Tap "Use it" or empty the box. | sign and message come under the state line; after 2 they are gone | widget | feature, regression · automated | critical |
| FEAT-242.TC-44 | XC-14 | negative | rows 10, 11 and 12 of XC-14 | 1. Enter the own value. 2. Tap "Use it". | no tag, no line of the asset cover and no "More"; after 2 all is as before | widget | feature, regression · automated | critical |
| FEAT-242.TC-45 | XC-13 | positive | a bond whose end date nobody knows; then one with 19 Jan 2032 | 1. Choose "No end date" for each. | "No end date" as the owner's own, over "Website: nothing found" and over "Website: 19 Jan 2032"; no next interest date | widget | feature, regression · automated | critical |
| FEAT-242.TC-46 | AC-7 | negative | row n of AC-7 | 1. Show the bond. 2. Tap "Use it". | "Unsecured", counted once; after 2 "Low asset cover" again | widget | feature, regression · automated | critical |
| FEAT-242.TC-47 | AC-7 | negative | rows g and p of AC-7 | 1. Show each bond. 2. Tap "Use it". | the message of the website stays before and after | widget | feature, regression · automated | critical |
| FEAT-242.TC-48 | XC-14 | boundary | a cover of 60 percent with the own value Unsecured | 1. Show the bond. 2. Tap "Use it". | no tag; after 2 the red "60% covered" is back | widget | feature, regression · automated | critical |
| FEAT-242.TC-49 | XC-15 | negative | an own rating beside three agencies; an own AAA over the AAA(CE) of a website | 1. Show each bond. 2. Open the window. | the own rating is named in neither list nor window; no box of the support | widget | feature, regression · automated | critical |
| FEAT-242.TC-50 | XC-15 | positive | an own value AAA(CE); an own AA over CARE lowered from AA to AA- | 1. Show each bond. | the box of the support; the red box and the red Rating boxes stay | widget | feature, regression · automated | critical |
| FEAT-242.TC-51 | AC-4 | positive | own coupon 9.60 and own rating A are saved; the website now says 9.55 | 1. Fetch again. | the answer has the values of the website and the own ones beside them; the entry still counts the own ones | integration | feature, regression · | automated | critical |
| FEAT-242.TC-52 | AC-8 | positive | a bond watched at one broker with own values | 1. Save it at a second broker without own values. 2. Then at a third one with others. | the own values stay after 1 and are replaced for all after 2 | integration | feature · | automated | critical |
| FEAT-242.TC-53 | AC-8 | positive | a saved bond with an own payout cycle and maturity date | 1. Ask for its details. | the next interest date follows the values that count | integration | feature · | automated | critical |
| FEAT-242.TC-54 | AC-1 | negative | a bond that pays at maturity | 1. Tap the pencil of Interest Credit Day. | no box opens; "This bond pays at maturity. Change the Payout Cycle first." | widget | feature · | automated | critical |
| FEAT-242.TC-55 | XC-13 | positive | a bond with the end date 30 Sep 2028 | 1. Open the calendar. 2. Tap the year 2031. 3. Go to the next month. 4. Tap 17. | the calendar stays open after 2 and 3; after 4 the box reads 17 Oct 2031 | widget | feature, regression · automated | critical |
| FEAT-242.TC-56 | XC-13 | negative | the same bond | 1. Open the calendar. 2. Tap the year 2031, then the year 2028. 3. Go Back each time. | the box still reads 30 Sep 2028 and has no own value | widget | feature, regression · automated | critical |
| FEAT-242.TC-57 | XC-16 | positive | five company cards: Danger, Maturing, Watching, Ended and one without a company name | 1. Open the Watchlist. | each has a line of 2 dp in #7B8B9C on all four sides, the one in Danger in red | widget | feature, regression · automated | critical |
| FEAT-242.TC-58 | XC-17 | positive | the ledger, once with and once without a lowered rating | 1. Look at WATCHING and ALERTS. | both have the line; ALERTS is red without the thick edge when a rating is lowered | widget | feature, regression · automated | critical |
| FEAT-242.TC-59 | XC-17 | positive | an alert, and a list that cannot be read | 1. Open the Watchlist. | both boxes have the red line and the thick edge; the words stand where they stood | widget | feature, regression · automated | critical |
| FEAT-242.TC-60 | XC-17 | positive | a saved bond | 1. Open Details. | five cards with the line, 24 dp apart: A, B, C, D and Coming soon; the websites stand at the end of C | widget | feature, regression · automated | critical |
| FEAT-242.TC-61 | XC-17 | positive | the Add form | 1. Open it. | its cards are the shared card | widget | feature, regression · automated | critical |
| FEAT-242.TC-62 | XC-17 | negative | the files of all pages | 1. Search them for a card of their own. | none is found | unit | feature, regression · automated | critical |
| FEAT-242.TC-63 | XC-17 | negative | ledger, Details and Add form | 1. Look for a box with a line outside the shared card. | there is none; the search finds one that is put in on purpose | widget | feature, regression · automated | critical |
| FEAT-242.TC-64 | XC-17 | boundary | the red line on a red box | 1. Calculate the contrast. | at least 3:1 | unit | feature, regression · automated | critical |
| FEAT-242.TC-65 | XC-17 | boundary | 320 dp and letters at 200 % | 1. Open ledger, problem box, Details and Add form. | nothing overflows | widget | feature, regression · automated | critical |
| FEAT-242.TC-66 | XC-18 | positive | the Add form before and after a Fetch | 1. Open it. 2. Fetch. | five cards 24 dp apart; Save, "I already bought this bond" and Cancel below them | widget | feature, regression · automated | critical |
| FEAT-242.TC-67 | XC-18 | positive | the titles of A, B, C and D | 1. Look at the band. | full width, #E3E9EE, line under it; Optional is white with a line | widget | feature, regression · automated | critical |
| FEAT-242.TC-68 | XC-18 | boundary | the words of the band | 1. Calculate the contrast. | at least 4.5:1 | unit | feature, regression · automated | critical |
| FEAT-242.TC-69 | XC-18 | negative | no Fetch yet, and a wrong value in each card; the cursor is elsewhere | 1. Tap Save. | nothing is sent; the cursor stands in that box, in view | widget | feature, regression · automated | critical |
| FEAT-242.TC-70 | XC-18 | positive | a saved bond | 1. Open Edit target. | the same five cards; no "I already bought this bond" | widget | feature, regression · automated | critical |
| FEAT-242.TC-71 | XC-18 | boundary | 320 dp and letters at 200 % | 1. Open the Add form and Edit target. | nothing overflows | widget | feature, regression · automated | critical |
| FEAT-242.TC-72 | XC-18 | negative | a wrong value in each card; the cursor is still in the box | 1. Scroll down. 2. Tap Save. | nothing is sent; the box is in view, the cursor in it | widget | feature, regression · automated | critical |
| FEAT-242.TC-73 | XC-18 | boundary | letters at 200 %; the cursor in the box and elsewhere | 1. Scroll down. 2. Tap Save. | the wrong box is in view, the cursor in it | widget | feature, regression · automated | critical |
| FEAT-242.TC-74 | XC-18 | negative | Edit target; the cursor in the box and elsewhere | 1. Scroll down. 2. Tap Save changes. | the wrong box is in view, the cursor in it | widget | feature, regression · automated | critical |
| FEAT-242.TC-75 | XC-18 | negative | two boxes with a wrong value | 1. Tap Save. | the upper one is in view, the cursor in it | widget | feature, regression · automated | critical |
| FEAT-242.TC-76 | XC-19 | positive | each of the 11 boxes with the website's value and another one | 1. Compare them. | the other one counts as changed, the same one does not | unit | feature, regression · automated | critical |
| FEAT-242.TC-77 | XC-19 | positive | an own coupon beside the website's | 1. Show the form. 2. Tap "Use it". | orange box, line and the box above Save; after 2 all three are gone | widget | feature, regression · automated | critical |
| FEAT-242.TC-78 | XC-19 | positive | own Rating, Rating Agency and Coupon | 1. Show the form. 2. Tap Save. | "You changed 3 details" names the three; the bond is saved | widget | feature, regression · automated | critical |
| FEAT-242.TC-79 | XC-19 | negative | a value no website told, and the same value as the website's | 1. Type both. | neither box is orange, nothing is counted | widget | feature, regression · automated | critical |
| FEAT-242.TC-80 | XC-19 | positive | an own AA beside BBB, and beside Unrated | 1. Show each bond. | the box names both ratings; sign and wait stay those of the website | widget | feature, regression · automated | critical |
| FEAT-242.TC-81 | XC-19 | boundary | own ratings beside BBB, BB+ and Unrated | 1. Compare each pair. | only a better one is called better | unit | feature, regression · automated | critical |
| FEAT-242.TC-82 | XC-19 | positive | a saved bond with a changed coupon | 1. Open Details. 2. Open Edit target. | "You typed this. Website: 9.10%" under Coupon, with the percent sign; the box above Save changes | widget | feature, regression · automated | critical |
| FEAT-242.TC-83 | XC-19 | boundary | 320 dp and letters at 200 %, long names | 1. Show the form with changed values. | nothing overflows | widget | feature, regression · automated | critical |
| FEAT-242.TC-84 | XC-20 | positive | the ledger, the Add form empty, found and with red boxes, Details and Edit target; 411 dp with letters at 115 % and 360 dp | 1. Compare every part with the approved places. | nothing moved | widget | feature, regression · automated | critical |
| FEAT-242.TC-85 | XC-20 | negative | a wider box, and two boxes in another order | 1. Compare them. | both are found and named | unit | feature, regression · automated | critical |
| FEAT-242.TC-86 | XC-21 | positive | the ledger: full, empty, loading, list of the sort open, after a Sync | 1. Open the state on four phones. 2. Compare. | the same as the approved picture | widget | feature, regression · automated | critical |
| FEAT-242.TC-87 | XC-21 | positive | the form: empty, found, own values, no Expected Yield after Save, another bond of the company watched, list of agencies, Rating history, risk window at 26 seconds | 1. Open the state on four phones. 2. Compare. | the same as the approved picture | widget | feature, regression · automated | critical |
| FEAT-242.TC-88 | XC-21 | positive | a saved bond: Details, Details after a Sync, Edit target, Remove, share, the months box in six states | 1. Open the state on four phones. 2. Compare. | the same as the approved picture | widget | feature, regression · automated | critical |
| FEAT-242.TC-89 | XC-22 | positive | an empty app | 1. Fetch a bond. 2. Save without Expected Yield. 3. Fill it in. 4. Save. | the page goes to the empty box; then the bond stands in the ledger | integration | feature, regression · automated | critical |
| FEAT-242.TC-90 | XC-22 | negative | one saved bond | 1. Save it at a second broker. 2. The same broker again. 3. Another bond of the company. 4. An unknown ISIN. | 2 brokers; then the two refusals; then Not Found | integration | feature, regression · automated | critical |
| FEAT-242.TC-91 | XC-22 | positive | a bond with BBB | 1. Save. 2. Wait. 3. Confirm. | no button before the wait is over; then the bond is saved | integration | feature, regression · automated | critical |
| FEAT-242.TC-92 | XC-22 | positive | a saved bond | 1. Edit target. 2. An own Coupon. 3. Save changes. 4. Use it. | Details shows the own value beside the website's; then the website's alone | integration | feature, regression · automated | critical |
| FEAT-242.TC-93 | XC-22 | positive | a website lowers a rating | 1. Sync. 2. Dismiss. 3. Undo. 4. See details. 5. Back. | the alert comes, goes, comes back and opens Details; the blue line and New come, Details shows AAA → A, then both are gone | integration | feature, regression · automated | critical |
| FEAT-242.TC-94 | XC-22 | boundary | a ledger with two companies | 1. Filter. 2. Sort. 3. Back from the open list, the menu, Edit target, Details, the form and Search. | each Back closes only the uppermost thing | integration | feature, regression · automated | critical |
| FEAT-242.TC-95 | XC-22 | negative | a saved bond | 1. Open the share window. 2. Cancel. | no own amount and no note in it | integration | feature, regression · automated | critical |
| FEAT-242.TC-96 | XC-22 | positive | a saved bond | 1. Remove. 2. Type the ISIN. 3. Hold. | the bond is gone, the others stay | integration | feature, regression · automated | critical |
| FEAT-242.TC-97 | XC-22 | boundary | the websites are down; Wi-Fi and mobile data are off | 1. Fetch. 2. Sync. | No answer; Offline; the saved bonds stay | integration | feature, regression · automated | critical |
| FEAT-242.TC-98 | XC-22 | boundary | the phone ends the app while the engine writes a Save | 1. Start again. 2. Save again. | every earlier bond is there, nothing half saved, the second Save works | integration | feature, regression · automated | critical |
| FEAT-242.TC-99 | XC-22 | positive | the saved answers of the journeys | 1. Ask the engine without a phone. | each bond has all facts; a write that is cut stores nothing | integration | feature, regression · automated | critical |
| FEAT-242.TC-100 | XC-23 | positive | the older app with two bonds, three entries, an own value and an alert | 1. Install the app of today over it. 2. Open the Watchlist. 3. Compare the databases. | everything of before shows; every row and value is there, also in the safety copy | integration | feature, regression · automated | critical |
| FEAT-242.TC-101 | XC-23 | positive | the updated app | 1. Open the Details of the bond with the own value. 2. Fetch and Save one more bond. | the own value stands beside the website's; four entries | integration | feature, regression · automated | critical |
| FEAT-242.TC-102 | XC-23 | negative | an update that loses, changes or drops something, or an older app without bonds | 1. Compare the databases. | the comparison fails and names the table | integration | feature, regression · automated | critical |
| FEAT-242.TC-103 | XC-24 | positive | the colour of the name and six backgrounds | 1. Compare them. | at least 4.5:1 on each | unit | feature, regression · automated | critical |
| FEAT-242.TC-104 | XC-24 | positive | the 11 states that name a company | 1. Open the state. 2. Look at every text with the name. | each has colour, weight and background | widget | feature, regression · automated | critical |
| FEAT-242.TC-105 | XC-24 | negative | a name in plain letters, without its weight, without its background | 1. Look at every text with the name. | all three are found | widget | feature, regression · automated | critical |
| FEAT-242.TC-106 | XC-24 | boundary | the message with a plain name, one with dots, one with the signs of a search pattern, one that is also a word of the sentence | 1. Tap Save. | only the name has the look; the rest stays red, the spoken text is the same | widget | feature, regression · automated | critical |
| FEAT-242.TC-107 | XC-24 | negative | no name, an own name, the open field, a name changed by a Sync, a missing name | 1. Show each. | ISIN look, orange, plain, blue, dark | widget | feature, regression · automated | critical |
| FEAT-242.TC-108 | XC-24 | boundary | a long name; 360 and 412 dp, letters at 200 % | 1. Open the ledger, Details and the message. | it wraps, nothing is cut | widget | feature, regression · automated | critical |
| FEAT-242.TC-109 | XC-25 | positive | the engine with a bond and an alert | 1. Ask each built operation 100 times, with requests made from the contract. | every answer is one of the contract; each operation gives its success at least once; the engine, the contract and the test name the same operations | integration | feature, regression · automated | critical |
| FEAT-242.TC-110 | XC-25 | negative | an answer of getHealth with a renamed field | 1. Compare it with the contract. | the comparison fails and names the field | integration | feature, regression · automated | critical |
| FEAT-242.TC-111 | XC-26 | positive | the engine with a bond and an alert | 1. `config/scripts/attack_scan.sh`. | no finding; every operation reached. On every pull request pytest checks only that the scan reaches every operation; the scan runs by command | integration | feature, regression · automated | scheduled |
| FEAT-242.TC-112 | XC-26 | negative | an engine that puts the search of the bonds into the SQL | 1. `config/scripts/attack_scan.sh fault`. | the scan names SQL Injection at that address. On every pull request pytest checks only that a quote breaks this engine | integration | feature, regression · automated | scheduled |
| FEAT-242.TC-113 | XC-27 | positive | the full data set | 1. `config/scripts/speed_test.sh`. | every number within its limit, no damaged row. On every pull request pytest checks only a small data set; the full one runs by command | integration | feature, regression · automated | scheduled |
| FEAT-242.TC-114 | XC-27 | negative | an engine that answers getAlerts 500 ms later and keeps 150 MB more | 1. `config/scripts/speed_test.sh fault`. | the test names both. On every pull request pytest checks only that a number over its limit is named | integration | feature, regression · automated | scheduled |
| FEAT-242.TC-115 | XC-28 | positive | the rules of every feature | 1. `config/scripts/strength_test.py`. | at least 70 % of the planted changes are noticed. On every pull request pytest checks only how the share is counted | integration | feature, regression · automated | scheduled |
| FEAT-242.TC-116 | XC-28 | negative | nearly all tests are left out | 1. `config/scripts/strength_test.py fault`. | the share is below 70 % and the script fails. On every pull request pytest checks only that a share under the limit is one | integration | feature, regression · automated | scheduled |
| FEAT-242.TC-117 | XC-28 | boundary | an old amount of 0.125 rupees and a percent of 0.00125 | 1. read both. | both are rounded up to 13 | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-118 | XC-28 | boundary | a phone on Indian time | 1. read an old time and the time of a news feed. | both are the same moment as on a computer with UTC | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-119 | XC-28 | boundary | the months 09 to 12 | 1. count the months. | 9, 10, 11 and 12 | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-120 | XC-28 | negative | an old goal that ends on its first day, before it, on no date, or without a real amount | 1. check the goal. | each has its own reason; one that ends a day later has none | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-121 | XC-28 | boundary | a refusal with two colons | 1. read the reason. | only the name of the rule stands in it | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-122 | XC-28 | boundary | a coupon with a second line of text | 1. read the percent. | 8.5 | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-123 | XC-28 | boundary | two bonds of different companies, one or both without a name | 1. compare the companies. | they are not of one company; with the same code or name they are | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-124 | XC-28 | positive | a bond that is watched, watched at another broker, of the same company, or bought | 1. ask for the reason of the refusal. | the reason of the contract for each | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-125 | XC-28 | boundary | a bond that ended yesterday, ends today, or ends on the first day of Maturing | 1. read the status. | Matured, Maturing, Maturing; a day earlier On-going | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-126 | XC-28 | boundary | the ratings at the borders of the three levels, and an own rating beside that of the website | 1. read the risk. | the level of each; the weaker rating counts and keeps its agency | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-127 | XC-28 | boundary | a payment day of a website with another payment cycle | 1. join the facts. | the day is left out, also for a bond that pays at its end | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-128 | XC-28 | boundary | 0, 0.5 and 1 in the old file | 1. read the quantity and the payment. | 0 is no quantity and no payment, 1 is one | unit | feature, regression · automated | every pull request |
| FEAT-242.TC-129 | XC-25 | negative | an engine that answers every GET /bonds with a correct refusal (400) | 1. Ask it 100 times with requests made from the contract. | each answer alone is one of the contract, and the test still fails and names getBonds | integration | feature, regression · automated | critical |
| FEAT-242.TC-130 | XC-25 | negative | a contract in which getBonds has another operationId | 1. Compare the names of the contract with those of the test. | the comparison names both | integration | feature, regression · automated | critical |
| FEAT-242.TC-131 | XC-29 | positive | 100 bonds of every kind | 1. ask the list and the Details of each bond. | each bond is the same in both | integration | feature, regression · automated | critical |
| FEAT-242.TC-132 | XC-29 | boundary | a bond whose only rating was lowered and then ended, and a rated bond | 1. work both out for the list. | the first keeps its story, so its rating is not missing; the second has none | unit | feature, regression · automated | critical |
| FEAT-242.TC-133 | XC-29 | boundary | every payment cycle, days 1 to 31, 70 end months | 1. count the payments. | the same number as with a loop over the months | unit | feature, regression · automated | critical |
| FEAT-242.TC-134 | XC-29 | positive | 30 trading days in memory | 1. do each of the four writes of trades. 2. ask again. | the answer of an engine that kept nothing; no other place in the code writes trades | integration | feature, regression · automated | critical |
| FEAT-242.TC-135 | XC-29 | negative | a reader that began before a write | 1. write a trading day. 2. let the old reader ask. 3. ask again. | the old reader gets the old days, the next one the new days; the trades are read once | integration | feature, regression · automated | critical |
| FEAT-242.TC-136 | XC-30 | positive | every operation and part of the contract with right and wrong values, one fault and two or more at once | 1. check each by the small check and by the library. | the same places and rules in the same order | unit | feature, regression · automated | critical |
| FEAT-242.TC-137 | XC-30 | negative | the small check without one kind of rule, each of the 13 | 1. compare again. | a difference is found for each | unit | feature, regression · automated | critical |
| FEAT-242.TC-138 | XC-30 | boundary | 11 rules that the small check does not know, also in an object in an object and in "one of" | 1. send a wrong value. | the library refuses it | unit | feature, regression · automated | critical |
| FEAT-242.TC-139 | XC-30 | positive | a fresh engine | 1. send a wrong request to every built operation. 2. check a right and a wrong one of every operation of the contract. 3. save a bond, change it, ask the list. | the wrong ones are refused, the right ones work, the library is not loaded | integration | feature, regression · automated | critical |
| FEAT-242.TC-140 | XC-30 | positive | the contract | 1. look for a kind of rule that the small check does not know. | there is none | unit | feature, regression · automated | critical |
| FEAT-242.TC-141 | XC-30 | negative | a library that cannot be loaded | 1. save a wrong bond. 2. save a right one. 3. send a request with an unknown kind of rule. | the first is 400, the second is saved, the third ends with an error | integration | feature, regression · automated | critical |
| FEAT-242.TC-142 | XC-31 | positive | the whole engine in two folders with different names | 1. compile both. | the same bytes, no source file but main.py, no folder name of the computer; the start file runs as in the app, as text; a fault still names file and line | integration | feature, regression · automated | critical |
| FEAT-242.TC-143 | XC-31 | positive | a source that changed between two builds | 1. build and run both. | each runs its own code | integration | feature, regression · automated | critical |
| FEAT-242.TC-144 | XC-31 | negative | a compiled file from before, a wrong source, no main.py | 1. compile. | each ends the build with its reason; the build script compiles after the folder is new and before the app is made | integration | feature, regression · automated | critical |
| FEAT-242.TC-145 | XC-30 | boundary | the kinds of rules of a Save: one of (none, one or two fit), object in object, fixed value, two allowed types, null, at least one field, write only | 1. check each by both. | the result that is written down, by both | unit | feature, regression · automated | critical |
| FEAT-242.TC-146 | XC-30 | negative | eight planted faults in the small check, three of them in "one of" | 1. check the values of TC-145 again. | each fault is found | unit | feature, regression · automated | critical |
| FEAT-242.TC-147 | XC-30 | positive | the list of the packages in the app | 1. compare it with what the library loads. | the library and all it needs are in the app, with the same versions | integration | feature, regression · automated | critical |
| FEAT-242.TC-148 | XC-32 | positive | bonds of every kind, one at two brokers, and a list that was asked | 1. do each of the 12 writes: Save, own value, own note, Remove, Details seen, five kinds of Fetch and Sync, a buy, trading days; then a clean-up. 2. ask every order, group, search and page. | each answer is the one without memory | integration | feature, regression · automated | critical |
| FEAT-242.TC-149 | XC-32 | positive | a list that was asked | 1. ask again. 2. change a note. 3. fetch other facts of one bond, then another rating of a second one. 4. block the memory; ask the Details, fetch, change, save and remove. | nothing is worked out for the first two; then only what changed; all of step 4 works without the memory | integration | feature, regression · automated | critical |
| FEAT-242.TC-150 | XC-32 | boundary | 23:59:59 in India on the last day of a bond; a rating on its last day of two years | 1. ask. 2. one second later ask again. 3. set the clock back and ask. | the bond is Matured, the other rating counts, every bond is worked out anew; back again, the first answer | integration | feature, regression · automated | critical |
| FEAT-242.TC-151 | XC-32 | boundary | midnight comes while the list is made | 1. ask. | the whole answer is of the day on which it began | integration | feature, regression · automated | critical |
| FEAT-242.TC-152 | XC-32 | negative | two readers beside 25 Fetches of one bond | 1. ask all the time. | no reader sees an older value than the last stored one | integration | feature, regression · automated | critical |
| FEAT-242.TC-153 | XC-32 | boundary | 1,000 lists; then a limit of 3 bonds | 1. compare the memory before and after. 2. ask with the limit. | the memory is unchanged; with the limit the answers are right | integration | feature, regression · automated | critical |
| FEAT-242.TC-154 | XC-32 | negative | a memory without the day, without the ratings or without the facts | 1. compare again after a change. | each fault is found | integration | feature, regression · automated | critical |

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-1, TC-2 | TC-3 | not applicable — the criterion has no range |
| AC-2 | TC-4 | TC-5 | not applicable — the criterion has no range |
| AC-3 | TC-6 | TC-7 | TC-8 |
| AC-4 | TC-9 | TC-10 | TC-11 |
| AC-5 | TC-13 | TC-12 | TC-14 |
| AC-6 | TC-15 | TC-16 | TC-17 |
| AC-7 | TC-19, TC-43 | TC-18, TC-42, TC-46, TC-47 | TC-20 |
| AC-8 | TC-21, TC-24 | TC-22 | TC-23, TC-41 |
| XC-1 | not applicable — the case of the other kind proves the criterion | TC-25 | not applicable — the case of the other kind proves the criterion |
| XC-2 | not applicable — the case of the other kind proves the criterion | TC-26 | not applicable — the case of the other kind proves the criterion |
| XC-3 | not applicable — the case of the other kind proves the criterion | TC-27 | not applicable — the case of the other kind proves the criterion |
| XC-4 | not applicable — the case of the other kind proves the criterion | TC-28 | not applicable — the case of the other kind proves the criterion |
| XC-5 | not applicable — the case of the other kind proves the criterion | TC-29 | not applicable — the case of the other kind proves the criterion |
| XC-6 | TC-30, TC-31 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-7 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion | TC-32 |
| XC-8 | TC-33 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-9 | TC-34 | not applicable — the case of the other kind proves the criterion | TC-40 |
| XC-10 | TC-35 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-11 | TC-36 | TC-37 | not applicable — the case of the other kind proves the criterion |
| XC-12 | TC-38 | TC-39 | not applicable — the case of the other kind proves the criterion |
| XC-13 | TC-45, TC-55 | TC-56 | not applicable — the case of the other kind proves the criterion |
| XC-14 | not applicable — the case of the other kind proves the criterion | TC-44 | TC-48 |
| XC-15 | TC-50 | TC-49 | not applicable — the case of the other kind proves the criterion |
| XC-16 | TC-57 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-17 | TC-58, TC-59, TC-60, TC-61 | TC-62, TC-63 | TC-64, TC-65 |
| XC-18 | TC-66, TC-67, TC-70 | TC-69, TC-72, TC-74, TC-75 | TC-68, TC-71, TC-73 |
| XC-20 | TC-84 | TC-85 | not applicable — the pages of TC-84 are shown on two widths |
| XC-19 | TC-76, TC-77, TC-78, TC-80, TC-82 | TC-79 | TC-81, TC-83 |
| XC-21 | TC-86, TC-87, TC-88 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-22 | TC-89, TC-91, TC-92, TC-93, TC-96, TC-99 | TC-90, TC-95 | TC-94, TC-97, TC-98 |
| XC-23 | TC-100, TC-101 | TC-102 | not applicable — the start and the end of an update are the cases of FEAT-237 AC-8 |
| XC-24 | TC-103, TC-104 | TC-105, TC-107 | TC-106, TC-108 |
| XC-25 | TC-109 | TC-110, TC-129, TC-130 | not applicable — the requests hold the limits of each field themselves |
| XC-26 | TC-111 | TC-112 | not applicable — the scan tries the limits of each field itself |
| XC-27 | TC-113 | TC-114 | TC-114 (exactly at the limit and just over it) |
| XC-28 | TC-115, TC-124 | TC-116, TC-120 | TC-117, TC-118, TC-119, TC-121, TC-122, TC-123, TC-125, TC-126, TC-127, TC-128 |
| XC-29 | TC-131, TC-134 | TC-135 | TC-132, TC-133 |
| XC-30 | TC-136, TC-139, TC-140, TC-147 | TC-137, TC-141, TC-146 | TC-138, TC-145 |
| XC-31 | TC-142, TC-143 | TC-144 | not applicable — the code is compiled or the build ends |
| XC-32 | TC-148, TC-149 | TC-152, TC-154 | TC-150, TC-151, TC-153 |

Known coverage gaps: none — every criterion has at least one case.

### Results

| TC | Status | Environment | Date | Tester | Defect |
|---|---|---|---|---|---|
| TC-1 … TC-85 but TC-31 | pass | GitHub, code-checks run 52367645784 on 6899e98d (3,663 engine tests, 894 app tests) | 2026-12-28 | Claude (automated run) | all red cases of run 52365755450 repaired in 6899e98d |
| TC-31 | retired, not run | retired by the Developer, 2026-12-28 | — | — | — |

A run updates this table and the traceability matrix in the same change. A changed criterion marks its cases "reassess".

### Exploratory charter

Not required while the risk class is Normal (Test Plan §9.10). The Developer tries the form at Stop 1.

## 9. Open questions, assumptions and decisions

### Open questions

None blocking. The four questions of the outline are answered (§13). These points have a proposal that is built unless the Developer says otherwise; they are shown at Stop 1:

1. **An own value:** the grade in the box decides. An own AAA over AAA(CE) shows no box; "Website: AAA(CE)" stands under it. Proposal: keep it.
2. **For FEAT-021, answered on 2026-12-26:** Save refuses a bond whose maturity date that counts is before today. The rule is in the decision log below.

### Decision log

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-12-26 | the Developer | Pencil on every fetched box; own values stay on a new Fetch; "Use it"; "No end date". | FE-D-17, FE-D-18 |
| 2026-12-26 | the Developer | Everything on the Watchlist can be edited, changed and deleted, also after Save; from the Portfolio on nothing. | question 3 of the plans |
| 2026-12-26 | the Developer | The worse of website's and own value counts for every warning. | a danger is never hidden |
| 2026-12-26 | the Developer | A bond that already ended shows the sign "Already ended" and a message at the top, always; an own date never switches it off; a bond that ends today shows nothing. | FE-D-20 |
| 2026-12-26 | the PM (Claude, main terminal); the Developer knows it | "Save to Watchlist" refuses a bond that already ended and shows the red message of FEAT-240 FR-015. Save looks at the value that counts: the own date if there is one, else the date of the website. If it is before today in India, Save refuses. Website 14 Mar 2024 and own date 14 Mar 2030: the sign and the message stay, and Save works. FEAT-021 builds and tests the refusal, in the form and in the engine; this feature builds only the sign and the message. | nobody saves a bond that cannot be bought any more; the pencil exists because a website can be wrong |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | "Already ended" stands first in the line of the signs, and the message names the website's date when both dates are past. | the message belongs directly under it; the website's date is the confirmed one |
| 2026-12-26 | the Developer | Pencils also after "Not Found" and "Offline"; no call date now. | the bond can be saved then |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | "No answer" is treated like "Offline"; "App error" has no pencils. | the question named it; after an app error the engine could not save |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | Own values stand on the entry (`bond_position`), not on the bond as version 0.1.0 said. | the Move locks an entry and Remove deletes it; §11 |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | The change after Save is built by FEAT-035, whose Edit target opens this form. | one form for both, as the note of FE-S-07 proposed |
| 2026-12-26 | the main terminal | Confirmed as technical points: no tag for an own "Secured", and the sign "Unsecured" of the website stays under "Found"; an own "Unsecured" takes the place of "Low asset cover". The exception for government bonds of this day fell on 2026-12-27. | the worse of the website's value and the own value counts (AC-7) |
| 2026-12-26 | the main terminal | With the same agency, grade and day the spelling with (CE) or (SO) wins over the plain one; (SO) gets no box; an own value decides by its own ending. | a website is more likely to leave an ending out than to invent one |
| 2026-12-27 | the Developer | FEAT-240 is built before the test: first what the websites say (step 1), then the edit icon and own values (step 2). `You should complete everything fully, then we need to go for testing.` | one test with every locked design; §11 "Two steps" |
| 2026-12-26 | the Developer | Only bonds on the Watchlist or in the Portfolio keep their facts and ratings (DBC-32). | §11 follows |
| 2026-12-27 | the main terminal | The edit icon and own values, until now the second step of FEAT-240, get their own feature number: FEAT-242. The numbers of requirements, criteria and test cases start new. | a feature is complete when its own cases have tests |
| 2026-12-27 | the Developer | One rule for every bond, no exception for government bonds. | `We will have common rules for everything, government, private. We don't want to give partiality. Everything treated as the same, the same rule, same logic.` |
| 2026-12-27 | the Developer | A clear outline of the company cards: 2 dp in #7B8B9C, in Danger red on all sides together with the thick left edge, 24 dp between two cards. | FE-D-38 · `I think design is locked. All good.` |
| 2026-12-27 | the Developer | One outer card for the whole app; every page, also a later one, uses it. | FE-D-39 · `Outer box concept is really good ... we need to follow and update in all the pages, the whole app, including details, in upcoming portfolio, goals everywhere ... it should be centralized. We need to update for all the cards.` |
| 2026-12-27 | the Developer | The Add form and Edit target in five cards, A to D with a grey title. | FE-D-40 · `2. Split, with a grey title ... This theme is really good, locked this.` |
| 2026-12-28 | the Developer | Changed values are orange, are named above Save, and never block it; new words for a better own rating. | FE-D-43 · `Design locks and complete all the things` |
| 2026-12-29 | the Developer | Every company name of the app has the blue and the soft background of the ISIN; only the look changes. Olive was looked at and not taken. | FE-D-52 · `OK, we will go for blue itself.` |

### Assumptions

1. We assume the shared formatter for amounts, which Builder 1 makes for #521, can be used for Face Value with 2 decimals. If that is not true, XC-10 must be revisited.
2. We assume that the owner wants one coupon for one bond, whatever the broker. If that is not true, AC-8 (1) must be revisited.

### Unknowns

None that changes the design.

### Boundaries for the builder

1. Do not write a website's value from the form.
2. Do not add a pencil to the ISIN, and do not change Expected Yield, targets, broker or note here.
3. Do not make a second list of limits: app and engine tests read the same table of cases.
4. Do not build Save (FEAT-021) or the change after Save (FEAT-035) here; build the function they call.
5. Do not change the older locked boards.
6. Do not start before the change request for the rules, the contract and the schema has the Developer's yes.

## 10. Review record

### Review record

| Field | Value |
|---|---|
| Spec version reviewed | none in full; 0.9.1 not audited |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0 |
| Reviewers by role | Kimi — developer and tester; AGY — security reviewer and tester; the Developer — product owner; the Developer — designer at Stop 1 |
| Where | the audit before the build and the pull request into `feat` |
| In review → verdict | in review since 2026-12-29, PROVISIONAL; no verdict yet: the audit of the final commit is open |
| Outcome | pending |
| Rationale | pending |
| Open risks | see §11 "Risks" |
| Conditions and deadlines | the change request (schema, contract, rules) has the Developer's yes before the first line of code |
| Follow-ups | the size |

### Review items

The author's own check; the reviewers decide.

| Item | Status | Note |
|---|---|---|
| Clarity | pass | terms and the example bond stand at the top of §2 |
| Completeness | pass | every step has its error path; 27 edge kinds |
| Consistency | accepted risk | the places of §11 say "read-only" until the change request; owner: the Developer |
| Correctness | pass | limits from `design/db/schema.sql` and the locked boards |
| Testability | pass | 85 cases, TC-31 retired, each for one criterion |
| Scope | pass | 6 named non-goals |
| Contracts and data | accepted risk | the contract waits for the yes; `own_values` stands in database version 3; owner: the Developer |
| Release safety | pass | an empty column only, which version 3 has already |
| Dependencies | pass | after FEAT-237 and FEAT-240; before or with FEAT-021 |

## 11. Four-layer outline

- **Front end:** page Watchlist, locked board `design/frontend/stitch/confirmed/watchlist/`; components E9 Text input, E8 Buttons, E15 IconButton; states — E9: default · focused · filled · invalid · disabled; edge: long text truncates; E8: default · pressed · focused · disabled; edge: long label ellipsis, missing value; E15: default · pressed · focused · disabled; edge: long label ellipsis, missing value.
- **Contract:** `createBond` POST /bonds, request: Idempotency-Key (header, required); body {isin*, amount, watchState*, expectedYieldPercent, qty, broker, sourceNote, ownValues, confirmedRisk} → 201, 400, 401, 409, 413, 415, 422, 500; `lookupIsin` GET /watch/lookup, request: isin (query, required) → 200, 400, 401, 429, 500, 502; `updateBond` PATCH /bonds/{bondId}, request: bondId (path, required); If-Match (header); Idempotency-Key (header, required); body {amount, expectedYieldPercent, qty, broker, sourceNote, ownValues} → 200, 400, 401, 404, 409, 412, 413, 415, 422, 500 (* = required) — linked, never copied: `contracts/openapi.yaml`.
- **Database:** `bond_instrument` R, `bond_position` RU, `change_log` C; all existing tables of the locked schema (`design/db/schema.sql`); migration: yes, §12.
- **Back end:** controller → service `watchlist_service` → repository; each write is one transaction (NFR-CAP-002); authorization: the nonce guard (SEC-15) before routing, then the service rules. Outside call: Source gateways.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.json`).
- **Security:** SEC-01, SEC-03, SEC-05, SEC-09, SEC-12, SEC-14, SEC-15, SEC-16, SEC-18, SEC-20.
- **Non-functional:** NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-010, DC-011, DC-014, DC-023.
- **Domain entities:** Bond Instrument, Bond Position, Change Log.
- **Observability:** `request_summary` per operation; the outbound-call events of the gateway (`design/backend/errors-logs/errors-detail.json` event catalog); no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.
- **Tables, more exactly:** `bond_position` has the new column `own_values` in database version 3 (see "How both values are stored" and §12); this feature needs no database change of its own.
- **Size:** tier L of `sizeTiers` (`tools/sequence/work-order.json`). The amount of work is that of tier M, but the feature changes a security control, which is a tier L trigger: SEC-16 says today that no caller can write an official bond fact. It also reopens four locks: contract, schema, rule DBC-28 and the board of the form. So this spec gets all 13 sections.
- **Build order:** after FEAT-237 (it stores the values of the websites) and after the last child of #521 (same form files), before FEAT-021 (its Save carries the own values). FEAT-240 is built first, because the pencil of Rating stands above its messages.
- **What this feature builds:** the pencils and boxes of the form, the check of an own value in app and engine, the function that stores, changes and removes own values, the lock at the Move, and the view. FEAT-021 and FEAT-035 call the function.

### What the owner sees

| State | The box |
|---|---|
| Before a Fetch, while "Checking", after "App error" | as today, without a pencil |
| "Not Found", "Offline" or "No answer" | empty boxes, each with a pencil; an own value stands over "Website: nothing found" |
| Fact from a website | grey, with a pencil at the right end |
| No website has the fact | "—" ("Not known" for the rating), with a pencil |
| Pencil or box tapped | the box opens for typing, with the shown value in it and the keyboard that fits; fixed answers open a list, the maturity date opens the calendar with a button "No end date" |
| Own value that differs from the website | orange; under it "You changed this. Website: 8.34" and the button "Use it" at the right (FE-D-43) |
| Own value, and the website told nothing | white with a green line and "Website: nothing found", without the button; it does not count as changed |
| Own rating better than the website's | the red or amber sign of the website stays, and an orange box says "Your rating AA is better than the website: BBB" and "To keep you safe, the app uses BBB for its warnings." (FE-D-43) |
| Own rating although no website knows one | the own rating with the line "No website confirms this rating." |
| The bond already ended | the red box Maturity Date; at the top, under the state, the line of the risk signs with "Already ended" and directly under it "This bond already ended on 14 Mar 2024. You cannot buy it any more." (board FE-D-20, `watchlist_ended_bond.html`) |

- "Website: …" under Rating and Rating Agency names the rating the boxes would show without the own one: the lowest valid one of the last two years, with equal grades the newest. The list with the ratings of all agencies stays below and names only what the websites say.
- Enter, a tap outside and a chosen list entry keep the value. Android Back closes the box and keeps the earlier value.
- An emptied box, or the same value as the website's, removes the own value.
- One box is open at a time. A long press on a closed box still offers Copy (FEAT-009 FR-020).
- A risk sign shows when the website's value or the own value gives it: the worse of the two counts. So the line that counts the signs never gets shorter through an own value, and an own value can add a sign.
- "Already ended" is worked out in the app, from both dates and the day in India, because own values change without a call to the engine. No field of the contract is needed. The engine already gives no next interest date for such a bond.
- Interest Credit Day of a bond that pays at maturity reads "At maturity". Its pencil opens no field but the message "This bond pays at maturity. Change the Payout Cycle first."
- The line with the next interest date goes away while an own Payout Cycle, Interest Credit Day or Maturity Date stands, because the engine worked it out from the website's values. After Save the engine works it out from the own values.

### What an own rating means

Several agencies can rate one bond, and the boxes show one of these ratings.

| Way | Judgement |
|---|---|
| The pencil edits the row of one agency | the word of the agency would be lost, and a warning with it (rule 3) |
| The own rating becomes one more row in the list | it would look like the word of an agency |
| **The own rating stands apart: one pair of rating and agency for the bond** | **recommended** |

- The two boxes are one pair. A pencil on either one makes both the owner's: a changed Rating keeps the agency shown at that moment, a changed Agency keeps the rating. Otherwise a later Fetch with a weaker rating by CARE would turn the owner's "AA of ICRA" into "AA of CARE".
- "Use it" at either box brings both back.
- The boxes show the pair. No row of an agency changes, and the line "All ratings" or "Agencies differ" does not name the own one.
- An own rating worse than the website's gives its own sign: "D" is red although the website says AA. It is no "lowered" rating, because only agencies lower.
- "Your rating ... is better than the website" compares with the weakest rating of the websites, and Alerts go on for every agency.
- A rating that an agency lowered stays red, with "lowered from AA", also under an own value (FEAT-237, "A lowered rating"). An own rating is never compared as a step up or down.

### Limits of every field

| Field | How it is entered | Allowed | Message for a wrong input |
|---|---|---|---|
| Company Name | text | 1 to 120 characters after outer and double spaces are removed; no line break | "Use at most 120 characters." |
| Rating | list | the 26 grades of the engine and Unrated: `AAA`; `AA`, `A`, `BBB`, `BB`, `B`, `CCC`, `CC` and `C`, each with `+`, plain and with `-` (the hyphen, not the minus sign); `D`. A website's grade with an ending, such as "AA(CE)", stands first; the engine accepts a grade with the ending (CE) or (SO) | — |
| Rating Agency | list | CRISIL, ICRA, CARE, Acuité, India Ratings, Other; with Rating "Unrated" it reads "None" and is closed | — |
| Coupon (%) | number keyboard with a point | 0 to 100, at most 4 decimals | "Enter a number from 0 to 100, for example 8.34." |
| Face Value (₹) | number keyboard | more than 0, at most ₹1,00,00,00,000, at most 2 decimals; the commas of the Indian system come by themselves while typing (the shared formatter for amounts of Builder 1); pasted ₹ and commas are accepted | "Enter an amount from ₹0.01 to ₹1,00,00,00,000." |
| Payout Cycle | list | Monthly, Quarterly, Half-yearly, Annual, At maturity | — |
| Issuer Type | list | Corporate bond, NCD, SDI, Government, FD, NBFC | — |
| Listing Status | list | Listed, Unlisted | — |
| Maturity Date | calendar, or "No end date" | 1 Jan 1990 to 31 Dec 2199, and not before the start date when a website gave one | the calendar offers only allowed days |
| Interest Credit Day | number keyboard | 1 to 31, whole; 31 means the last day of a month | "Enter a day from 1 to 31." |
| Security | list | Secured, Unsecured | — |

- A wrong input stays in the box with its message, a sign and a red line; it is never cut or rounded without a word. It does not become the own value, and Save (FEAT-021) goes to that box first.
- Other digits than 0 to 9, a minus sign and letters cannot be typed in a number box; pasted text is checked by the same rule.
- The engine checks the same limits again, with the function that FEAT-237 builds for the values of the websites. A value outside the limits is a 400 `validationError` that names the field.
- "Government" as Issuer Type is only a fact: the signs, the waits and the company rule are the same for every bond (the Developer, 2026-12-27).
- **The boards show only a part.** The list in `watchlist_edit_icon.html` is an example with 15 grades: `BB-`, `B+`, `B-` and the signs and grades from `CCC+` to `C-` are missing there. The list of this table counts; the board is not edited.
- **`watchlist_final_add_form.html` has no box for it, and `watchlist_edit_icon.html` calls it "Secured bond".** It wins over the older boards for the lines under Rating only (its entry in `STITCH_LOCK_REGISTRY.json`). For this box `watchlist_security_box.html` wins over every older board: label "Security", the words "Secured" and "Unsecured", the remark and "More".
- An own company name never switches off the company rule (DBC-03): the rule uses the issuer code and the website's name, and the own name only when no website gave one.

### Screen reader, touch and large letters

Retired 2026-12-28 by the Developer: what is read aloud and where the focus of TalkBack goes (the first two points). The other points stay.

- A closed box is one button and reads "Coupon, 8.34 percent, from the website. Edit." With an own value: "Coupon, 8.5 percent, your value. Website: 8.34. Edit." An empty one: "Coupon, not found. Edit." "Use it" reads "Use the website's value for Coupon".
- After Enter the focus goes back to the box and the new value is spoken; a wrong input is spoken at once. After "Use it" the focus goes to the box, because the button is gone.
- Own and website values differ by words and by the line under the box, never by colour alone. The pencil has a contrast of at least 3:1, text at least 4.5:1.
- The box and "Use it" are at least 48 dp high; the boxes of today are 36 dp, so the form grows.
- From 130 % letter size the pairs stand below each other, as today. At 200 % the pencil keeps its size and its place, the value wraps, and "Use it" goes to its own line. Nothing is cut at 320 dp.
- With the keyboard open, the open box and its message stay in view.

### What happens at each step

| Step | Own values |
|---|---|
| Fetch of the same ISIN | stay; the line "Website: …" shows the new answer, also when it is now equal |
| The ISIN is changed in the field | the facts go, as today; the own values are remembered with their ISIN and come back when that ISIN is fetched again |
| Fetch of another ISIN, or the cross in the field | cleared |
| Fetch fails for the same ISIN | stay |
| Fetch of a bond that is already watched with own values | the answer of the lookup carries them, and the boxes show them. Saving it at a second broker stores the set for both entries |
| The form is closed and opened again | stay until the app is closed, like the typed ISIN |
| Save (FEAT-021) | sent with the bond and stored in the same transaction: all or nothing |
| Later Sync, or a Fetch of the saved bond | the merge changes only the website's value and its history; the own value stays |
| After Save, on every page | the own value shows. Next payout, expected interest and maturity reminders are worked out with it. For the credit day of a bought bond the value typed in the Move form still comes first (DBC-34) |
| Change after Save, while watched | stored for all watched entries of the bond in one transaction, with a Change Log row for each entry |
| Move to Portfolio | locks them: a change is refused with 409 `conflict`; the own values of the bought entry stay as they are |
| Risk signs | the worse of website's and own value |
| Rating Alerts, "Rating lowered" (DBC-29), the rating audit | use the websites' ratings only |
| Remove of an entry | gone with the entry, because they stand in its row (DBC-22); nothing to build |

### How both values are stored

| Way | Good | Weak |
|---|---|---|
| A. One JSON column `own_values` on `bond_instrument`, beside `field_sources` | the website's columns stay as they are, so the merge has 1 column to leave alone; one row is read; a bond has one truth for all its entries; no new table | the bond row can stay after a Remove, because another broker still has it, so Remove needs an extra step; the Move locks an entry but not this row: after a sale the owner could not change the values of the newly watched bond without changing the finished one |
| B. A table with one row for each own value | the database can check field name, time and link | a new table, a join in every reader, and values of different types in one text column, so they are not checked either |
| **C. One JSON column `own_values` on `bond_position`** (the entry at one broker) | the merge never writes that table; Remove deletes the values by itself; the Move locks them with the trigger that locks the other entered values; a bond watched again after a sale starts fresh; adding an empty column needs no rebuild | two entries of one bond at two brokers could show two coupons; so the engine always writes all watched entries of the bond together. The database checks only that it is a JSON object |
| D. The own value replaces the fact | no new column | the website's value is lost: rules 2 and 3 cannot be kept |

**Recommendation: C, changed from A in version 0.2.0.** The answer that own values can change until the Move decides it: lock and Remove work on the entry, and the bond row is shared by all entries; it goes when the last entry is gone (DBC-32). Stored as text in the units of the columns, for example `{"coupon_percent": 83400, "maturity_on": "noEndDate", "rating": {"grade": "AA", "agency": "icra"}}`. No key means no own value, and an empty column means none at all.

- **The keys of `own_values`** are the names of the columns, 10 for the 11 boxes: `company_name`, `rating` (an object with `grade` and `agency`; for Unrated `{"grade": "unrated", "agency": null}`), `coupon_percent`, `face_value_minor`, `payout_cycle`, `issuer_type`, `listing_status`, `maturity_on`, `credit_day`, `is_secured` (0 or 1).
- **Stored without escapes:** the longest set of all 11 facts, with a company name of 120 emoji written as `\u…`, takes 1,737 characters and breaks the limit of 1,000. As plain letters the longest set takes 537 at most (measured), so the engine writes plain letters (`ensure_ascii=False`).
- **One place to read:** a view `v_bond_fact` in the same version gives, for each Bond Position, the value that counts for each fact and says whether it is the owner's (columns below). The shown rating is worked out by one function of the engine beside it, because the two-year limit depends on today. Every page and calculation reads these two, the risk signs with both values; the rating Alerts and the merge read the tables. So no reader can forget the own value.
- **The lock:** the trigger B7 of `bond_position` is replaced. Target amount, planned quantity, broker, expected yield, note and own values can change while the entry has no Holding. With a Holding a filled value never changes, and own values not at all.
- **"No end date"** needs a place too: an empty `maturity_on` means "not known". Version 3 adds `has_no_end_date` to `bond_instrument` and `source_snapshot`. The first website in the fixed order that names a date or says "no end date" wins.
- **Database version 3 together with FEAT-237:** `is_unrated`, `has_no_end_date`, `bond_position.own_values`, the table `instrument_rating`, an empty `last_fetched_at`, and the view. One change request. Existing rows get no own values and keep every value.
- **Two edits in one millisecond:** `uq_change_log_1` allows one row for each entry, action, field and time. The engine writes `logged_at` = the later of now and 1 ms after the newest row of the same entry, action and field, the rule of FEAT-237 for two runs. So the order also stays right when the clock goes back.
- **History: not in `instrument_change`.** That table is the history of what the websites said; each row needs a website, a row stays as long as the bond is in use (B11, DBC-32), and DBC-29 reads "Rating lowered" from it. A typed "AAA" would count there as an upgrade and end a real Danger. Instead the engine writes one row of `change_log` for each own value that is stored, changed or removed: action `fieldFilled`, the fact, the value that counted before, the new one, actor `user`. The table allows this today; the word list says from now on "filled or changed". Remove deletes the rows with the entry.
- **Privacy of own values:** they are the owner's entries. They stay on the phone and in the owner's backup, and the log never holds them.

### The view `v_bond_fact`

One row for each Bond Position, joined with its bond and its company. Tried on `design/db/schema.sql` in memory. `json_extract` is used, because the operator `->>` needs a newer SQLite than the 3.37 the app asks for.

| Column | Value |
|---|---|
| `bond_position_id`, `bond_instrument_id` | the entry and its bond |
| `company_name` | own value, else `issuer_company.company_name` |
| `issuer_type`, `listing_status`, `is_secured`, `face_value_minor`, `coupon_percent`, `payout_cycle` | own value, else the column of `bond_instrument` |
| `credit_day` | empty when the payout cycle that counts is `atMaturity`; else own value, else the column |
| `maturity_on` | empty when the own value is `noEndDate`; else own value, else the column |
| `has_no_end_date` | without an own maturity: the column; with one: 1 for `noEndDate`, 0 for a date |
| `website_` + each of the ten names above from `company_name` on | the website's value, unchanged |
| `fact_sources` | the JSON of `field_sources`, with "user" for each key of `own_values` |

- The keys of `fact_sources` are the column names, as in `field_sources`. A bond of the old app has the one key `all` with "oldApp": a reader takes the key of the fact first and `all` second.
- **The rating is not in the view, but its sign is:** with an own pair `fact_sources` holds the one key `rating` with "user", for grade and agency together; in the contract both `rating` and `agency` then say "user". Without an own pair the website of the rating comes from `instrument_rating`. One engine function gives it: the own pair, or the shown rating from `instrument_rating`, and the website's one beside it.
- **Who reads what:** pages, sums and dates read the view. The merge and the rating Alerts read the tables. The risk signs read both values from the view and take the worse.
- **In the contract** the column names become the names of today (`couponPercent`, `maturityDate` …), and `fact_sources` becomes `fieldSources`.

### Changes of the contract

One change set, together with the ones of FEAT-237:
1. `createBond` gets the optional object `ownValues` with the 11 facts, no other key allowed; rating and agency come together or not at all. An official fact beside it is still a 400, so a caller cannot pass an own value off as the website's.
2. `lookupIsin` and `applyLookup` answer with `ownValues` (empty when the bond has none) and `noEndDate`. The facts in the answer stay those of the websites.
3. `Bond`, `BondMaster` and the bond detail give the value that counts, `noEndDate`, and for each own value the website's value. `fieldSources` has the word `user` already.
4. `createBond` and `updateBond` have a field `company` today. With `ownValues.company` there are two ways to say the same, so `company` leaves both requests. No version of the app sends it yet.
5. `updateBond` gets `ownValues` too: a key that is sent changes, `null` removes the own value, a key that is not sent stays. For a bought bond the answer is 409. The other fields lose the words "fill-once" for a watched bond, and `null` empties them.
6. **A word list for the grades** (26, in the order of the engine) stands once in `contracts/shared-conventions.json`. The engine's table and the app's list are compared with it by a test (XC-12).
7. `assetCover` in the answers of `getBondDetail` and `getBondFacts` is null while an own value of Security stands. No request takes it: sent to `createBond` or `updateBond` it is a 400, like every official fact.

### Changing after Save

The Developer, 2026-12-26: everything on the Watchlist can be edited, changed and deleted by the owner, also after Save. **FEAT-035 Overflow bottom-sheet actions builds it:** its action "Edit target" is no longer COMING SOON. It opens this form with the saved values and saves through `updateBond`: the 11 boxes with pencils, Target Invested, Planned Quantity, Expected Yield, broker and note. The ISIN stays closed; another bond is a new entry, and this one goes with Remove. One form for both keeps one set of limits and messages. "View history" stays COMING SOON. Whether the action keeps its name "Edit target" is shown to the Developer with the picture of FEAT-035.

### Dates: can a website say when the bank can pay back first?

Decided by the Developer on 2026-12-26: not now. The finding stays for later. I looked only at the saved answers in `apps/backend/tests/fixtures/`.

| Website | Field in its answer | In the saved answers |
|---|---|---|
| Bond Central | `option_call_put_call_put`, `call_description`, `put_description` | empty or "N.A." in all 7 |
| CDSL | "Call Option", "Call Option Dates" | "Not Applicable", no date |
| India Bonds | "Call date", "Put date" on the page of a bond on sale | "-" |
| EZBond | "Put: … Call: …" in a sentence | empty or "N.A." |
| NSDL India Bond Info | `putCallOth` in the payment list | empty, also for the perpetual bond INE020B08FP0 |

**Answer:** four websites have a field for it and a fifth has a field that can hold it, but no saved answer holds a call date. One old page of India Bonds shows a put date ("21/06/2025 (Put Date)"): the day from which the investor can ask for the money, which is something else. Whether the fields are filled for a bond like INE062A08413 is not known; one Fetch on the phone answers it. India Bond Info writes 28 Feb 2099 for its perpetual bond, together with "perpetual: Yes": the word counts, not only the year 9999.

### Every place that says "the owner never edits official facts"

To be changed after the review, in one commit with the code; nothing outside the two specs is changed now.

| Place | Today, in short | New words |
|---|---|---|
| `db_claude_core_rules_psrs_20261209.json` DBC-28, and its copies in the RTM and `non-functional-requirements.md` | facts come only from web scraping and are read-only to the user; the app never invents or estimates them | "The website's value of a bond fact SHALL come only from web scraping, and nobody SHALL edit it; the app never invents or estimates one. The owner MAY enter an own value beside it: the own value shows and counts, the website's value stays visible, and risk signs and Alerts use the website's value." |
| DBC-28 acceptance and TC-DBC-28, also in the RTM | official facts are shown read-only with their source | "each fact shows the website's value with its source, or the own value with the website's value under it; a Fetch changes only the website's value" |
| DBC-34 | official credit day, read-only, as AUTO; Move form first | "… (2) an OPTIONAL own value on the Add form; (3) an OPTIONAL day typed in the Move form. The backend uses (3), else (2), else (1)." |
| DBC-39 | facts are filled by a later fetch | add: "or by the owner's own values" |
| DBC-24, its acceptance and TC-DBC-24, also in the RTM | entered data is never edited; an empty field may be filled once and then locks | "Everything the owner entered on the Watchlist CAN be changed and deleted by the owner. From the Move to the Portfolio on, entered data SHALL never be edited; an empty field (e.g. goal) MAY be filled once and then locks. Every fill and every change writes a Change Log row." New acceptance row: a watched bond with the target 50,000 · the owner enters 60,000 · 60,000 is saved with a Change Log row; after the Move the same change is refused |
| DBC-35, the rule of the Target Parameters, and its acceptance | each may be filled once later through Edit target | "Both are optional and start empty; each can be filled, changed and emptied while the bond is watched; the Move locks them." |
| WL-F2 (PRD, both files), its acceptance, FE-S-07 and inventory FEAT-035 | View history and Edit target are disabled with COMING SOON | "View history, disabled with COMING SOON; Edit target, which opens the form with the saved values; and Remove." No share or send action, as today |
| B7 in `business-rules.json`, `L4_integrity_rules.json`, `P2_constraints_triggers.json`, `domain-model.md`, and the trigger of `bond_position` | entered values fill-once | "entered values can change while the entry is only watched; fill-once from the Move on" |
| Contract `updateBond` and `createBond`, `catalog.json` line 541 to 543: "fill-once (DBC-24)" on five fields | a filled field cannot be changed (409) | "can be changed while the bond is watched; 409 once it is in the Portfolio" |
| DBC-27 | the payout hint is worked out from official facts | "from the value that counts: the own value, else the website's" |
| `supersedes_items` for AF-14 and ILF-05 | typing official facts is replaced by DBC-28 | add: "partly back since 2026-12-26: own values beside the website's (FEAT-242)" |
| FEAT-009 goal and term "Official bond facts" | the facts cannot be edited; read-only | "… cannot be edited by this feature; FEAT-242 puts an own value beside them" |
| FEAT-009 non-goal 6 | editing the official bond facts — read-only | "Own values for bond facts — FEAT-242 Edit a fetched value." |
| FEAT-009 §4, row DBC-28 | the owner never edits them | "The website's values are written only by the fetch merge; an own value is stored beside them (FEAT-242)." |
| FEAT-009 XC-7, TC-36 and its widget test | the field shows read-only, no keyboard opens | (1) "a tap on the box opens it for an own value and leaves the website's value unchanged"; TC-36 moves to FEAT-242 |
| FEAT-009 XC-7 (2), TC-28 | a save with an official fact is a 400 | stays; add "outside `ownValues`" |
| FEAT-009 XC-26 | after Copy the fact stays read-only | "(2) the fact is unchanged and the box stays closed" |
| FEAT-009 edge cases 11 and 12 | no date shows "—"; must not let the owner edit an official bond fact | 11: "shows "No end date""; 12: "must not change a website's value through an own value" |
| WL-C5 (PRD) | identity fields fill from fetch and are read-only | "… SHALL auto-fill from fetch; the owner MAY enter an own value; the ISIN SHALL show once, in the ISIN field, without a pencil." |
| WL-C6 (PRD) | fetched facts stand read-only under "Fetched facts" | "Fetched facts SHALL stand under the title "Fetched facts", each with a pencil; an own value SHALL look different and SHALL name the website's value." |
| WL-C7 | issuer type, listing status and maturity date auto-fill | add: "and MAY get an own value; a bond without an end date SHALL read "No end date"." |
| WL-C8 | credit day read-only AUTO, never user-entered | "… SHALL show Interest Credit Day from fetch; the owner MAY enter an own value; the Move credit day stays a Move-form field." |
| WL-C9 | Default History is disabled, COMING SOON | no change: it is no fetched fact |
| WL-C5 to WL-C10 in `watchlist_psrs_20261126.json` | older words of the same rules | the same new words |
| B10 in `business-rules.json`, `domain-model.md`, `L4_integrity_rules.json`, `P2_constraints_triggers.json` | official facts written only by the fetch merge | "the website's facts are written only by the fetch merge; own values stand in `bond_position` and never change a fact; ISIN and issuer link never change". The database triggers of B10 stay |
| `design/db/conventions.json`, the JSON use rule and rule S8 | the one JSON column is `field_sources` | "`field_sources`, `bond_position.own_values` (keys differ from entry to entry; the engine checks them) and `source_snapshot.all_ratings` (a raw copy of one day)" |
| `quality-rules.json`, `history-and-audit.json` | official facts only from fetch; kept as fetched | add: "own values are kept apart, in `bond_position.own_values`" |
| Contract `createBond`, also its 400 text | facts come only from the sync and are read-only; sending one is a 400 | "The website's facts come only from the sync. The owner's own values go in `ownValues`; a fact outside it is a 400." |
| Contract `updateBond` | official bond facts are read-only and not in this body | "The website's facts are not in this body; own values go in `ownValues` while the bond is watched; for a bought bond a change is a 409." |
| Contract `setListingStatus` | listing status is an official read-only fact | "an own listing status goes in `ownValues`"; it stays deprecated |
| Contract `BondMaster`, `Bond.listingStatus`, `ratingAudit.bondRating` | never user-edited; read-only | "the value that counts; `fieldSources` says whose it is"; `ratingAudit` stays the website's |
| WL-C10 | the box Security of FEAT-240 | its last sentence: "It MAY get an own value, which never removes the sign "Unsecured"." |
| `security-requirements.md`, `security-design.json` (SEC-16, mass assignment) | official facts cannot be written by any caller | "the website's facts cannot be written by any caller; own values are accepted only in `ownValues`, checked field by field" |
| `glossary.csv`: Bond Instrument, BondMaster | fetched, never typed by the user | "The merged facts of one bond from the websites, and beside them the owner's own values"; new terms "Own value" and "Website's value" |
| Inventory FEAT-012 | company, rating and agency are filled and read-only | "… are filled; each can get an own value; the ISIN cannot" |
| Inventory FEAT-014 | issuer type, listing status and maturity date are filled and read-only | "… are filled; each can get an own value; without an end date it reads "No end date"" |
| Inventory FEAT-015, and its widget test TC-1 | credit day is filled and read-only, with help text | "… is filled, with its help text, and can get an own value" |

Many of these words are changed already (CR-031 to CR-034): check each place against its file before the build.

### Risks

1. **Two values, one mistake.** A page that reads the website's column shows another coupon than the form. The view and a test that no page reads the column directly guard against it.
2. **A wrong own value stays for good** and hides a later correction of the website. The line "Website: …" is the only sign of it on the form; each page that shows an own value has to show it too.
3. **Calculated money.** An own coupon, face value or cycle changes the expected payouts. A typing mistake such as 83.4 for 8.34 is inside the limits.
4. **Form files:** FEAT-240 changes the same ones; building starts after it has landed.

## 12. Impact and launch

### Breaking-change test

| Condition | This feature |
|---|---|
| Removes or renames a field, endpoint or parameter | yes: `company` leaves the requests of `createBond` and `updateBond`; `ownValues` takes its place |
| Adds a required input | no — `ownValues` is optional |
| Tightens validation | no |
| Changes a field's type or meaning | yes: a fact of a bond is the value that counts, and `fieldSources` says whose it is |
| Alters status codes, error shapes or event behaviour | no — 400, 409 and 412 exist; 409 comes now only for a bought bond |

Result: breaking in form. No released app sends or reads these fields: `createBond` and `updateBond` are not built. So the contract stays below 1.0.0 and gets a new MINOR version with a changelog line.

### Parallel window

Not applicable — no client of the removed field exists, and engine and app ship in one APK.

### Data migration

| Point | Answer |
|---|---|
| What it does | part of version 3 (FEAT-237 §12): adds the empty column `own_values` to `bond_position`, replaces the trigger B7 of that table, makes the view `v_bond_fact` |
| Existing rows | unchanged; no own values |
| Trigger B7 | target amount, planned quantity, broker, expected yield, note and own values can change while the entry has no Holding; with a Holding a filled one never changes, as today; ISIN link, saved time, goal and limit override stay as they are |
| Reversible, backup, rehearsal, lock time | as FEAT-237 §12 |

### Downstream impact

| Area | Impact | Decision |
|---|---|---|
| Tests to change | FEAT-009 TC-36, FEAT-012, FEAT-014 and FEAT-015 widget tests that say read-only; the database test of B7 | do — in the feature branch |
| Criteria to rewrite | the list "Every place" in §11 | do — with the change request |
| Stored-data volume | at most 1,000 characters for each entry | accept |
| Security | SEC-16 gets new words; one new checked object in two requests | mitigate — XC-3, XC-4 |
| Privacy | the owner's typed values, on the phone and in the backup | accept |
| Store and legal | none | accept |
| Cost | 0 money per month | accept |
| Support and docs | the README of `features/watchlist` | do — in the feature branch |
| Old app versions | as FEAT-237 | accept |

Every decision: Claude for the Developer, 2026-12-26, PROVISIONAL.

### Additive changes

1. No existing field removed or renamed — no: `company` leaves two requests that nothing sends.
2. No existing parameter made required — yes, confirmed.
3. No existing behaviour altered — no: boxes that were read-only can be edited, as the Developer decided.

### Launch records

| Record | This feature |
|---|---|
| Analytics events | none — the app sends no analytics (ADR-OBS-0001) |
| Success metric | the Developer repairs one wrong and one missing fact on the phone without help, 2 of 2, at Stop 1 |
| Rollout | no flag; with version 1 |
| Post-launch review date | 7 days after the version 1 release |
| Guardrail metrics | 0 website's values changed by an own value; 0 warnings lost |
| Experiment | not applicable — one user |
| Health signals and alerts | `validationError` and `conflict` counts of the two operations in the engine log |
| Rollback path | roll forward with a new APK; without own values the form works as today |
| Flag removal date | not applicable — no flag |
| Rollout stages | not applicable — installed by hand from GitHub Releases |
| Kill switch tested | not applicable — no flag |
| Store review lead time | not applicable — no store |
| User communication | one release-note line: "Tap the pencil to correct a fetched value. The website's value stays visible." |
| Support briefed | the Developer is the only support |
| Localised before launch | English only |
| Sunset plan | not applicable — stays |

## 13. Approval and version history

- **Outline approval:** PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2.
- **Approval of the whole spec:** pending; an audit comes first.
- **Readiness:** built with Save (FEAT-021) and own values, contract CR-API-26 to CR-API-31; the audit of the final commit, the walk of the Developer on the phone (Stop 1) and the final signature are open.
- **Version history:**
  16. 0.9.1 · 2026-12-29 · status In review, the results of the run on GitHub, and the readiness as it is now; no criterion and no test case changes.
  1. 0.2.0 · 2026-12-27 · built: 6 test cases more (TC-51 to TC-56); the words of the locked page (FE-D-34) for a better own rating; one rule for every bond; two criteria that stood among the open questions by mistake are out.
  2. 0.1.0 · 2026-12-27 · taken out of FEAT-240 0.11.0 without a new decision: 14 requirements, 8 criteria, 15 cross-cutting criteria and 50 test cases, all with new numbers.
  3. 0.2.1 · 2026-12-27 · the dependency lines and the table of §4 follow the final Watchlist page (FEAT-244 to FEAT-250 are new); no criterion and no test case changes.
  4. 0.2.2 · 2026-12-27 · the list of operations in §4: getLiquidity leaves the line of bond_position, a duplicate key of the contract had put it under Load More (FEAT-044); no criterion and no test case changes.
  5. 0.3.0 · 2026-12-27 · one criterion (XC-16) and one test case (TC-57) more: the outline of the company cards (FE-D-38).
  6. 0.4.0 · 2026-12-27 · one criterion (XC-17) and eight test cases (TC-58 to TC-65) more: one outer card for the whole app (FE-D-39).
  7. 0.5.0 · 2026-12-27 · one criterion (XC-18) and six test cases (TC-66 to TC-71) more: the form in five cards (FE-D-40).
  8. 0.6.0 · 2026-12-27 · XC-18 says it exactly and has four test cases (TC-72 to TC-75) more: Save always brings the first box with a wrong value into view, also when the cursor is still in it. Before, the page stayed where it was.
  9. 0.7.0 · 2026-12-28 · one criterion (XC-19) and eight test cases (TC-76 to TC-83) more: values the owner changed (FE-D-43); the rows a, h and k of AC-7 have the new words.
  10. 0.7.1 · 2026-12-28 · XC-18 (1) names the place of Expected Yield, under Fetch (FE-D-45); no criterion and no test case more.
  11. 0.8.0 · 2026-12-28 · Expected Yield is back beside Coupon (the Developer: only the page goes to the box); XC-20, TC-84 and TC-85 are new: the layout lock.
  12. 0.8.1 · 2026-12-28 · Details has the groups and boxes of the Add form (FE-D-49): TC-60 names its five cards; no criterion and no test case more.
  13. 0.8.2 · 2026-12-28 · Details shows its facts without More (FE-D-50): the approved places of the page Details are new; no criterion and no test case more.
  14. 0.8.3 · 2026-12-28 · the lines of §4 name markChangesSeen (FE-D-51, FEAT-047); no criterion and no test case more.
  15. 0.9.0 · 2026-12-28 · TalkBack is retired by the Developer (the owner is the only user and does not use it): XC-6 (1) to (4), TC-31 and the first two points of "Screen reader" in §11; touch size, contrast and large letters stay; no number is deleted.
  16. 0.10.0 · 2026-12-28 · one criterion (XC-21) and three test cases (TC-86 to TC-88) more: every page is compared with its approved picture, also the ledger and Details after a Sync.
  17. 0.11.0 · 2026-12-29 · one criterion (XC-22) and eleven test cases (TC-89 to TC-99) more: the main journeys in the whole app on Android 9 and the newest Android.
  18. 0.12.0 · 2026-12-29 · one criterion (XC-23) and three test cases (TC-100 to TC-102) more: the update of an installed older app keeps every bond.
  19. 0.12.1 · 2026-12-29 · no criterion and no test case more: an error answer names its address as a correct URI reference, `/bonds/%7BbondId%7D`; the contract said so before, the real number stays hidden (SEC-09).
  20. 0.13.0 · 2026-12-29 · one criterion (XC-24) and six test cases (TC-103 to TC-108) more: every company name in the blue of the ISIN (FE-D-52); TC-87 has one picture more.
  21. 0.14.0 · 2026-12-29 · one criterion (XC-25) and two test cases (TC-109, TC-110) more: requests made from the contract are sent to every built operation.
  22. 0.15.0 · 2026-12-29 · one criterion (XC-26) and two test cases (TC-111, TC-112) more: the attack scan of the engine.
  23. 0.16.0 · 2026-12-29 · one criterion (XC-27) and two test cases (TC-113, TC-114) more: speed and memory of the engine with the full data set.
  24. 0.17.0 · 2026-12-29 · one criterion (XC-28) and 14 test cases (TC-115 to TC-128) more: the share of planted changes that the engine tests notice, and the edges of the rules that no quick test looked at.
  25. 0.17.1 · 2026-12-29 · XC-25 has an outcome (5) and two test cases (TC-129, TC-130) more, after audit E69: each operation gives its success at least once, and a renamed operation is found.
  26. 0.18.0 · 2026-12-29 · one criterion (XC-29) and five test cases (TC-131 to TC-135) more: the list no longer works out the rating story, which it never shows.
  27. 0.19.0 · 2026-12-29 · one criterion (XC-30) and six test cases (TC-136 to TC-141) more: the first list comes without the library that checks the requests.
  28. 0.20.0 · 2026-12-29 · one criterion (XC-31) and three test cases (TC-142 to TC-144) more: the engine goes into the app compiled.
  29. 0.20.1 · 2026-12-29 · XC-31 and TC-142 corrected: the start file main.py stays as source, because the app reads it as text; the journeys on GitHub found that the engine did not start without it.
  30. 0.21.0 · 2026-12-30 · XC-30 with TC-136 to TC-141 rewritten and three test cases (TC-145 to TC-147) more: no request of the contract needs the large library; its later loading, which delayed one answer on the phone by 1.3 s, is gone.
  31. 0.22.0 · 2026-12-30 · one criterion (XC-32) and seven test cases (TC-148 to TC-154) more: what was worked out of a bond stays in memory for the list, as long as its stored rows and the day are the same.

### Old and new numbers

| Old, in FEAT-240 0.11.0 | New, here |
|---|---|
| FR-001 to FR-010 | FR-001 to FR-010 |
| FR-012 to FR-014 | FR-011 to FR-013 |
| FR-011, the part of the owner | FR-014 |
| AC-1 to AC-8 | AC-1 to AC-8, the same numbers |
| XC-1 to XC-9 | XC-1 to XC-9 |
| XC-11 to XC-13 | XC-10 to XC-12 |
| XC-10, the part of the owner | XC-13 |
| XC-15 rows 10 to 12, XC-19 and an own value | XC-14 |
| XC-21 (3), XC-23 (9), XC-29 (5) | XC-15 |
| TC-1 to TC-34 | TC-1 to TC-34 |
| TC-37 to TC-43 | TC-35 to TC-41 |
| TC-47 to TC-48 | TC-42 to TC-43 |
| TC-51 | TC-44 |
| TC-35, TC-70 row n, TC-88 rows g and p, TC-65, the own ratings of TC-78, TC-98 and TC-99 | TC-45 to TC-50 |

### Decided by the Developer, 2026-12-26

1. Every box with a fetched fact gets a pencil, also an empty one. The ISIN gets none.
2. The own value stays when the same ISIN is fetched again; only the line "Website: …" changes. Another ISIN clears the own values. "Use it" brings the value of the website back.
3. A better rating typed by the owner never switches off a warning: alerts and risk signs use the one of the website.
4. A bond without an end date reads "No end date" instead of "—" (issue 523).

### Questions, all answered by the Developer on 2026-12-26

| No. | Question | Answer |
|---|---|---|
| 1 | Can an own value be changed after the bond is saved? DBC-24 says that entered data is never changed. | **Yes, on the Watchlist everything** can be edited, changed and deleted, also after Save. From the Portfolio on nothing: the Move locks it. FEAT-035 builds the change after Save. |
| 2 | Rule 3 covers a better rating. Does the same hold for "Unsecured" and "At maturity", and what happens when the owner types something worse than the website? | **Yes, the worse of the two counts for every warning.** |
| 3 | Do the pencils also show after "Not Found", "Offline" or "No answer", when no fact came? | **Yes.** |
| 4 | Is the first date on which the company can pay back early wanted as a fact of its own? | **Not now.** |
