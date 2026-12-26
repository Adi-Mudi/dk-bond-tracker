# FEAT-240 Edit a fetched value

| | |
|---|---|
| Feature | FEAT-240 Edit a fetched value |
| Spec version | 0.6.1 |
| Status | Draft |
| Template | 1.0.0 |
| User story | As the owner, I want to correct or fill in a fetched fact with my own value and still see what the website says, so that my bond is saved with the facts I know to be right. |
| Page and design | Watchlist · `design/frontend/stitch/confirmed/watchlist/` · E9 Text input, E8 Buttons, E15 IconButton |
| Contract | `createBond` POST /bonds, `lookupIsin` GET /watch/lookup, `updateBond` PATCH /bonds/{bondId} — `contracts/openapi.yaml` |
| Tables | `bond_instrument` R, `bond_position` RU, `change_log` C — `design/db/schema.sql` |
| Glossary terms | Fetch, ISIN, Data Source, Bond Instrument, Bond website, Mismatch |
| NFR | NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003, NFR-UX-006 |
| Security | SEC-01, SEC-03, SEC-09, SEC-12, SEC-15, SEC-16, SEC-18 |
| Interface | IR-001, IR-002, IR-011 |
| Constraints | DC-001, DC-005, DC-011, DC-014, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude, helper Builder 2); the PM checks every section before review |
| Outline approval | PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2 |
| Reviewer | pending |
| Content hash | 58379073199d6ad1cb3a87aca81dd8b39a9614230bdd980a7812359ce0c19113 |

## 1. Goal and non-goals

- **Problem:** The owner sees a wrong or missing fact in the Add Bond form and cannot repair it, so a bond is saved with a fact the owner knows to be wrong, or with an empty one.
- **Goal:** Each box with a fetched fact has a pencil. The owner types an own value, sees the value of the website under it, and gets it back with one tap; no Fetch or Sync replaces the own value, and no own value switches off a warning. The box Security says how much of the money the pledged assets cover.
- **Non-goals:**
  1. Changing the ISIN with a pencil — a changed ISIN needs a new Fetch.
  2. The screen for changing a saved bond — FEAT-035 Overflow bottom-sheet actions opens this form for it; the engine function stands here.
  3. Expected Yield, Target amount, quantity, broker and note — they are the owner's own fields (FEAT-013, FEAT-018, FEAT-020, FEAT-021).
  4. The line with the ratings of all agencies and the choice of the shown one — issue 525 (FEAT-009), built by the main terminal; storing them — FEAT-237.
  5. Saving the bond — FEAT-021 Source Note + Save + chips; storing the values of the websites — FEAT-237 Fetch merge.
  6. Sending an own value to a website, or sharing it (DC-011).
  7. The asset cover from another website than India Bond Info — GoldenPi names one too ("1.1x Security Cover"), but it is a seller; no field of Bond Central holds one.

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
- **Security:** the box that says whether the bond is secured: "Secured" or "Unsecured". Until now it was the tick "Secured bond".
- **Pledged assets:** things of value that the company set aside for the bond. If the company cannot pay, they can be sold to pay the owner back.
- **Asset cover:** how much the pledged assets are worth, as a percentage of the principal, or of principal and interest. **Principal:** the money the owner lends, without interest. **Steps of the asset cover:** green from 100 percent, orange from 75 to below 100 percent, red below 75 percent, and orange when it is not known.
- **Cover tag:** the small tag in the box Security with the step of the asset cover, for example "110% covered".
- **Cover facts:** the asset cover (percentage and what it covers) and the text of the website about the pledged assets. They come from one website together.
- **Remark:** the one line under the box Security.

### Functional requirements

Each requirement is one behaviour, numbered inside this spec.

| FR | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-240.FR-001 | When a Fetch has ended with "Found", "Not Found", "Offline" or "No answer", the app shall show a pencil on each of the 11 boxes of fetched facts and none on the ISIN. | Must | FE-D-17; the Developer, 2026-12-26 (question 5) | no | a wrong or missing fact can be repaired on the spot | Draft | test | AC-1, AC-2 |
| FEAT-240.FR-002 | When the owner enters a valid value, the app shall show it as the owner's own and name the value of the website under it. | Must | FE-D-17 | no | the owner always sees both | Draft | test | AC-1, AC-2 |
| FEAT-240.FR-003 | When the owner taps Use it, empties the box or enters the value of the website, the app shall remove the own value. | Must | FE-D-17 | no | the way back is one tap | Draft | test | AC-3 |
| FEAT-240.FR-004 | When the same ISIN is fetched again, the app shall keep the own values, and when another ISIN is fetched it shall clear them. | Must | FE-D-17 | no | own values belong to one bond | Draft | test | AC-4 |
| FEAT-240.FR-005 | If an entered value breaks a limit of §11, then the app shall say what is allowed and keep the last valid value. | Must | SEC-18 | no | a typing mistake never becomes a fact | Draft | test | AC-5 |
| FEAT-240.FR-006 | When the owner changes Rating or Rating Agency, the app shall make both the owner's as one pair. | Must | the plan of 2026-12-26, reviewed by t2cx | no | a later Fetch never puts the owner's grade beside another agency | Draft | test | AC-6 |
| FEAT-240.FR-007 | The app shall show a risk sign when the website's value or the own value gives it. | Must | the Developer, 2026-12-26 (question 4) | no | the worse of the two counts, so a danger is never hidden | Draft | test | AC-7 |
| FEAT-240.FR-008 | While a bond is only watched, the engine shall store, change and delete its own values. | Must | the Developer, 2026-12-26 (question 3); DBC-24 | no | everything on the Watchlist can be changed | Draft | test | AC-8 |
| FEAT-240.FR-009 | When a bond is bought, the engine shall refuse every change of its own values. | Must | the Developer, 2026-12-26 (question 3); DBC-24 | no | from the Portfolio on entered data is never changed | Draft | test | AC-8 |
| FEAT-240.FR-010 | While the owner types a Face Value, the app shall set the commas of the Indian system by itself. | Should | the Developer, 2026-12-26 | no | 1,00,00,000 is read without counting zeros | Draft | test | XC-11 and AC-1 |
| FEAT-240.FR-011 | Where a website says that a bond has no end date, the app shall show "No end date", and the owner shall be able to choose it. | Must | issue 523, FE-D-18 | no | "—" would mean not known | Draft | test | XC-10 and AC-2 |
| FEAT-240.FR-012 | When an own value is stored, changed or removed, the engine shall write one Change Log row. | Must | DBC-24 | no | the owner can see later what was changed | Draft | test | XC-9 and AC-8 |
| FEAT-240.FR-013 | The engine shall give every page the value that counts, the website's value and whose value counts from one view. | Must | audit E35, AGY MINOR 1 | no | no page can forget an own value | Draft | test | XC-12 and AC-8 |
| FEAT-240.FR-014 | The app shall offer the same 26 grades that the engine compares, and Unrated. | Must | audit E35, AGY REAL 3 | no | a grade that a website can name can also be chosen by the owner | Draft | test | XC-13 and AC-5 |
| FEAT-240.FR-015 | When the maturity date of the website or the own one is before today, the app shall show the risk sign "Already ended" and directly under it a message with that date. | Must | FE-D-20; the Developer, 2026-12-26 | no | nobody can buy a bond that has ended | Draft | test | XC-14 and AC-7 |
| FEAT-240.FR-016 | When a Fetch has ended with "Found", the app shall show the box Security with "Secured" or "Unsecured" and one remark under it. | Must | FE-D-26; the Developer, 2026-12-26 (issue 535) | no | the owner sees at a glance what stands behind the bond | Draft | test | XC-15 and AC-7 |
| FEAT-240.FR-017 | When the owner taps More under the box Security, the app shall open a window that explains the pledged assets and shows the text of the website. | Must | FE-D-26; the Developer, 2026-12-26 (issue 535) | no | the form stays short and the detail is one tap away | Draft | test | XC-16 and AC-7 |
| FEAT-240.FR-018 | When India Bond Info answers, the engine shall read, check, store and send the cover facts of the bond. | Must | issue 535 | no | the remark shows only what a website said | Draft | test | XC-17 and AC-7 |
| FEAT-240.FR-019 | When the box Security shows "Secured" from a website, the app shall show the cover tag in it, in the colour of its step. | Must | FE-D-27; the Developer, 2026-12-26 | no | the owner sees at a glance how much of the money is covered | Draft | test | XC-19 and AC-7 |
| FEAT-240.FR-020 | When the asset cover is known and below 75 percent, the app shall show the risk sign "Low asset cover" under "Found". | Must | FE-D-27; the Developer, 2026-12-26 | no | a bond whose assets cover little is a danger before buying | Draft | test | XC-20 and AC-7 |

### Acceptance criteria

1. **FEAT-240.AC-1 Own value** (FR-001, FR-002, FR-010) — Given the form shows bond A after "Found", when the owner taps the pencil of Coupon, enters 9.60 and presses Enter, then (1) the box shows 9.60 as the owner's own, (2) under it stand "Website: 9.50" and the button "Use it", (3) every other box is unchanged, and (4) the ISIN has no pencil. Data: R E-bond_instrument.coupon_percent; the own value lives in the form until Save.
2. **FEAT-240.AC-2 Empty box** (FR-001, FR-002, FR-011) — Given a Fetch ended with "Found" without a maturity date, with "Not Found", with "Offline" or with "No answer", when the owner enters a value in an empty box, then (1) the box shows it as the owner's own, (2) under it stands "Website: nothing found" without a button, and (3) after "App error", before any Fetch and while "Checking" the boxes have no pencil. Data: none — nothing is stored before Save.
3. **FEAT-240.AC-3 Back to the website** (FR-003) — Given Coupon has the own value 9.60 and the website says 9.50, when the owner taps "Use it", empties the box or enters 9.5, then (1) the box shows 9.50 as the website's, and (2) the line and the button are gone. Data: R E-bond_instrument.coupon_percent; no own value is left.
4. **FEAT-240.AC-4 Fetch again** (FR-004) — Given Coupon has the own value 9.60 and the website said 9.50, when the owner fetches again, then (1) for the same ISIN the box shows 9.60 and the line "Website: 9.55" when the website now says 9.55, (2) after a failed Fetch of the same ISIN the own value stays, and (3) after a Fetch of another ISIN, or the cross in the ISIN field, no own value is left. Data: U E-bond_instrument.coupon_percent (by FEAT-237); the own value stays in the form.
5. **FEAT-240.AC-5 Wrong input** (FR-005, FR-014) — Given a box is open, when the owner enters a value outside the limits and presses Enter, then (1) the message of the limits table stands under the box, (2) the typed text stays in the box, and (3) the value that counts is the last valid one. Data: none — a wrong value is never stored.
6. **FEAT-240.AC-6 Rating pair** (FR-006) — Given the boxes show CARE AA-, when the owner chooses the rating AA, then (1) Rating shows AA and Rating Agency shows CARE, both as the owner's, (2) after a Fetch whose weakest rating is ICRA A+ the boxes still show AA and CARE with "Website: A+" and "Website: ICRA", (3) "Use it" at either box brings both back, and (4) the line with the ratings of all agencies names only the websites' ratings. Data: R instrument_rating.grade (new), R instrument_rating.rating_agency (new).
7. **FEAT-240.AC-7 Warnings** (FR-007, FR-015, FR-020) — Given the website's value and the own value of a row below, when the form shows the bond, then (1) the sign of that row shows, and (2) the line that counts the risk signs counts it once. Data: R E-bond_instrument.is_secured, R E-bond_instrument.payout_cycle, R instrument_rating.grade (new); FEAT-009 XC-31.
8. **FEAT-240.AC-8 Watched and bought** (FR-008, FR-009, FR-012, FR-013) — Given bond A is watched at two brokers with the own coupon 9.60, when the engine is asked to change it, then (1) while the bond is watched the new value 9.70 is stored for both entries, (2) an emptied value is removed from both, (3) after the Move the engine refuses any change with the error `conflict` and the stored value stays, and (4) Remove of an entry leaves no own value of that entry behind. Data: C bond_position.own_values (new), U bond_position.own_values (new), D bond_position.own_values (new), C E-change_log.new_value; DBC-22, DBC-24.

The rows of AC-7:

| Row | Website | Own value | Shown |
|---|---|---|---|
| a | BB+ | AAA | the red sign of BB+, and "Better than the website says. Alerts still use BB+." |
| b | AA | D | the red sign of D |
| c | Unsecured | Secured | under "Found" the red line "1 risk sign: Unsecured" stays; no tag; under the box "Website: Unsecured" and in red "No assets protect your money." |
| d | Secured | Unsecured | the red sign "Unsecured"; the box is red with "No assets protect your money."; no More |
| e | At maturity | Annual | the amber sign "At maturity" |
| f | no rating known | AA | the amber sign, and "No website confirms this rating." |
| g | CARE lowered it from AA to AA- | AA | the red line "Danger: CARE lowered it from AA to AA-" stays |
| h | AA | AA+ | no sign, and "Better than the website says. Alerts still use AA." |
| i | maturity 14 Mar 2024 | 14 Mar 2030 | the red sign "Already ended" and the message with 14 Mar 2024 |
| j | maturity 14 Mar 2030, or none known | 14 Mar 2024 | the red sign "Already ended" and the message with 14 Mar 2024 |
| k | maturity 14 Mar 2024 | "No end date" | as row i |
| l | maturity 14 Mar 2024 | 10 Jan 2023 | the message names the website's date, 14 Mar 2024 |
| m | Secured, assets cover 60 percent | — | the red sign "Low asset cover" |
| n | Secured, assets cover 60 percent | Unsecured | the red sign "Unsecured" in place of "Low asset cover": one fact, one sign, the worse one |

The rows of XC-15. Rows 1, 2, 3, 6, 15 and 16 stand on the two locked boards (FE-D-26, FE-D-27), rows 4, 8 and 17 are rulings of the Developer sent by the main terminal; the others are a proposal (§9). The remark is grey where no colour is named.

| Row | What is known | Own value | Box | Tag | Remark | More |
|---|---|---|---|---|---|---|
| 1 | Secured, 110 percent of principal | — | Secured | green "110% covered" | "Assets cover 110% of principal." | yes |
| 2 | Secured, 100 percent of principal and interest | — | Secured | green "100% covered" | "Assets cover 100% of principal and interest." | yes |
| 3 | Secured, no cover fact | — | Secured | orange "Cover not known" | "Asset details not known." | no |
| 4 | Secured, only the text | — | Secured | orange "Cover not known" | "Asset cover not known." | yes, with the text |
| 5 | Secured, the asset cover without a text | — | Secured | as its step | as its asset cover | yes, without the part "Text of the website:" |
| 6 | Unsecured, also with cover facts in the answer | — | Unsecured, red with the sign | none | "No assets protect your money." in red | no |
| 7 | one website says Secured with cover facts, another one Unsecured | — | as row 6 | none | as row 6 | no |
| 8 | a government bond that a website calls Unsecured | — | Unsecured, without colour and sign | none | none, because the State stands behind it (FEAT-009 XC-31) | no |
| 9 | nobody knows whether it is secured | — | "—" with a pencil | none | none | no |
| 10 | row 1 | Unsecured | Unsecured, own and red | none | "Website: Secured" with "Use it", then "No assets protect your money." | no |
| 11 | row 6 | Secured | Secured, own | none | "Website: Unsecured" with "Use it", then "No assets protect your money." in red | no |
| 12 | row 9, or a Fetch without "Found" | Secured | Secured, own | none | "Website: nothing found" | no |
| 13 | a bond of row 1 that already ended, or that pays no interest or only at maturity | — | Secured | as row 1 | as row 1; its other signs stay | yes |
| 14 | Secured, 99.999 percent of principal | — | Secured | orange "99.99% covered" | "Assets cover 99.99% of principal.": rounded down, never up | yes |
| 15 | Secured, 80 percent of principal, or of principal and interest | — | Secured | orange "80% covered" | "Assets cover 80% of principal." or "Assets cover 80% of principal and interest." | yes |
| 16 | Secured, 60 percent of principal, or of principal and interest | — | Secured | red "60% covered" | "Assets cover 60% of principal." or "Assets cover 60% of principal and interest." | yes |
| 17 | a government bond that a website calls Secured | — | Secured | none, and no risk sign | as its cover facts | as its cover facts |

### Cross-cutting criteria (security, accessibility, privacy, audit, performance)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-240.XC-1 | SEC-01, SEC-15 | Given the form with own values, when it reads or saves, then (1) every call goes through the engine with the nonce of this start, and (2) a call without the nonce answers 401 and changes nothing. |
| FEAT-240.XC-2 | SEC-03, SEC-12 | Given Hide amounts is on, when the form shows an own Face Value, then (1) it shows like the website's face value, because a fact of the market is no amount of the owner, and (2) the preview in the recent-apps view stays hidden on Android 13 and newer. |
| FEAT-240.XC-3 | SEC-09, SEC-18 | Given a request with an own coupon of 950, an unknown key, a rating without an agency or an own ISIN, when it reaches the engine, then (1) the answer is 400 `validationError` with the name of the field, (2) nothing of the request is stored, and (3) the answer holds neither the value nor an internal text. |
| FEAT-240.XC-4 | SEC-16 | Given a request that names an official fact outside `ownValues`, when it reaches `createBond` or `updateBond`, then (1) the answer is 400, and (2) the website's facts and the history of the websites are unchanged. |
| FEAT-240.XC-5 | privacy (DC-011) | Given own values are stored, when the owner uses the app and a Fetch runs, then (1) no request to a website holds an own value, and (2) they stand only in the database and in the owner's backup. |
| FEAT-240.XC-6 | accessibility: TalkBack and touch | Given TalkBack is on, when the owner moves over the boxes, then (1) a box reads label, value, whose it is and "Edit", for example "Coupon, 9.60 percent, your value. Website: 9.50. Edit.", (2) after Enter the focus is on the same box and the new value is read, (3) a wrong input is read at once, (4) after "Use it" the focus is on the box, and (5) every box, pencil and button is at least 48 dp high and wide. |
| FEAT-240.XC-7 | accessibility: letters and contrast | Given letters at 200 percent and a width of 320 dp, when a box is closed, open, wrong or has an own value, then (1) no text is cut or covered, (2) the open box and its message stand above the keyboard, and (3) text has a contrast of at least 4.5:1 and the pencil of at least 3:1. |
| FEAT-240.XC-8 | performance (NFR-PERF-002) | Given the phone is offline after a Fetch, when the owner edits all 11 boxes, then (1) each edit shows within 100 ms on the reference phone, and (2) no call to the engine is made before Save. |
| FEAT-240.XC-9 | audit (DBC-24, NFR-OBS-003) | Given own values are saved, changed and removed while the bond is watched, when the Change Log is read, then (1) each entry of the bond has one row for each change with the fact, the earlier value and the new one, (2) no log line of the engine holds one of the values, and (3) two changes of one fact in the same millisecond, or after the clock was set back, are both stored, the later one with the later time. |
| FEAT-240.XC-10 | no end date (issue 523) | Given a website says that the bond has no end date, or the owner chooses it, when the form shows the bond, then (1) Maturity Date reads "No end date", (2) "—" stands only when nobody knows a date, and (3) no next interest date is worked out from a year such as 2099 of a perpetual bond. |
| FEAT-240.XC-11 | typing a Face Value | Given the Face Value box is open, when the owner types 10000000, then (1) the box shows 1,00,00,000 while typing, (2) the cursor stays behind the digit typed last, also in the middle of the number, and (3) the stored value is 1000000000 paise. |
| FEAT-240.XC-12 | one place to read | Given a bond watched at two brokers, with own values at none, one and all facts, with an own "No end date", with an own payout cycle "At maturity", and a bond of the old app, when a page reads `v_bond_fact`, then (1) each entry has one row, (2) each fact gives the value that counts and beside it the website's value, (3) `fact_sources` says "user" for exactly the own values, the key `rating` of an own rating pair included, (4) the maturity date is empty when no end date counts, and the credit day is empty when "At maturity" counts, and (5) no page reads a fact column of `bond_instrument` directly. |
| FEAT-240.XC-13 | one list of grades | Given the word list of the grades in the contract, when it is compared with the engine's table and the app's list, then (1) all three hold the same 26 grades in the same order, (2) the app adds Unrated at the end, (3) CCC+, CCC-, CC+, CC-, C+ and C- are accepted as own ratings and give the red sign, and (4) AAA+, D- and AAAA are refused with `validationError`. |
| FEAT-240.XC-14 | a bond that already ended (FE-D-20) | Given bond A with the maturity date 14 Mar 2024, when the form shows it after "Found", then (1) the line under "Found" reads "1 risk sign: Already ended" in red, with other signs it names "Already ended" first, (2) directly under that line, above "A. IDENTITY", stands "This bond already ended on 14 Mar 2024. You cannot buy it any more.", (3) neither of them can be closed, and TalkBack reads them once after "Found", (4) the Maturity Date box is red, (5) a bond that ends today, or has no end date, or whose date nobody knows shows none of it, (6) today changes at 00:00 in India, whatever time zone the phone has, also while the form is open, and (7) a government bond shows it too. |
| FEAT-240.XC-15 | the box Security (FE-D-26) | Given a bond of a row of the table "The rows of XC-15", when the form shows it, then (1) the box has the label "Security" and the value of the row, with a pencil, (2) in it stands the tag of the row and under it exactly the remark of the row, (3) "More" stands beside the remark only where the row says so, and (4) neither a tick nor the old text "Backed by assets of the issuer, which are used first to repay these bondholders." is left. |
| FEAT-240.XC-16 | the window "How is it secured?" (FE-D-26) | Given a bond with "More", when the owner taps it, then (1) the window has the title "How is it secured?" and the text "The company pledged assets for this bond. If it cannot pay, these assets can be sold to pay you back.", (2) below it stands "Text of the website:" with the stored text, word for word, and neither of the two when no text is known, (3) a long text scrolls inside the window while title and Close stay in view, (4) Close, Android Back and a tap beside the window close it and change nothing, (5) it opens within 100 ms without a call to the engine or a website, and (6) a web address in the text is plain text and opens nothing. |
| FEAT-240.XC-17 | SEC-09, SEC-18: reading and keeping the cover facts | Given an answer of India Bond Info, when the engine reads it, then (1) the percentage, what it covers and the text go through the rules of "The cover facts" in §11, (2) a cover fact outside its rule counts as not sent, one log line names the field and the rule but not the value, and every other fact of the answer stays, (3) the bond has no cover facts when the result is Unsecured or not known, also when a website sent them, (4) a Fetch without cover facts keeps the stored ones, and the line for old data then names "Security", and (5) the three operations of §11 send them in `assetCover`, or null when nothing is known. |
| FEAT-240.XC-18 | accessibility of Security and its window | Given TalkBack is on, or letters at 200 percent and a width of 320 dp, when the owner uses the box and the window, then (1) the box reads "Security, Secured, 110% covered, from the website. Edit.", with the words of its tag, and the remark is read after it, (2) the button reads "More. How is it secured?", (3) an open window reads its title first and keeps the focus inside, (4) after closing the focus is on "More", (5) the tag goes under the word "Secured", never over or under the pencil, and "More" goes under the remark when they do not fit in one line, and nothing is cut, (6) "More", the pencil and Close are at least 48 dp high and wide, and (7) Unsecured differs by its sign and words, not by red alone. |
| FEAT-240.XC-19 | the cover tag (FE-D-27) | Given a bond that a website calls Secured, no own value of Security and no government bond, when the form shows it, then (1) from 100 percent the tag is green, (2) from 75 to below 100 percent it is orange, 75 itself included, (3) below 75 percent it is red, (4) without a known percentage it is orange and reads "Cover not known", (5) with a percentage it reads that number and "covered", the same for principal and for principal and interest, and the remark stays grey, (6) the stored percentage is compared, before it is rounded for the screen, (7) the shown number never contradicts the colour and is the same in tag and remark: 99.6 is orange and reads 99.6%, 74.9 is red and reads 74.9%, and (8) the words of the tag have a contrast of at least 4.5:1. |
| FEAT-240.XC-20 | the risk sign "Low asset cover" (FE-D-27, WL-C24) | Given a Fetch ended with "Found", when the form shows a bond with a known asset cover below 75 percent, then (1) the line under "Found" reads "1 risk sign: Low asset cover" in red, (2) with other signs it is counted once and stands where "Unsecured" would stand, (3) an orange tag, "Cover not known" included, gives no sign, (4) a government bond has none, and (5) TalkBack reads it with the other signs. |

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
| 6 | Boundary values | Coupon 0, 100, 100.0001; credit day 1, 31, 32; Face Value 0.01 and 1,00,00,00,000.01; name of 120 and 121 characters; the days 1 Jan 1990 and 31 Dec 2199. An asset cover of 74.99, 74.9999, 75, 99.99, 99.9999 and 100 percent. An asset cover of 9.9999, 10, 1,000 and 1,000.0001 percent; a website text of 1,000 and 1,001 characters. | The last of the first three lists and the longer name are refused with their messages; both days are allowed. The covers read 74.99% and 74.99% (red), 75%, 99.99% and 99.99% (orange), and 100% (green). 9.9999 and 1,000.0001 count as not known; the longer text is cut as §11 says. | Blocker |
| 7 | Malformed data | "9.5.5", "9,5", "abc" pasted into Coupon; "₹ 1,00,000" pasted into Face Value. A website sends the asset cover "abc", -5, 1.1, or "Interest" as what it covers. | The first three show the message; the last is taken as 1,00,000. Each of the four asset covers counts as not known; the text and the other facts stay. | Blocker |
| 8 | Timing and interruption | Android ends the app while a box is open and nothing is saved. | The form starts empty, as today; nothing half-saved exists. | Blocker |
| 9 | Special characters | A company name with an emoji, a Hindi word, two spaces and a line break pasted into it. A website text all in capitals with typing errors, with `<b>` and `&amp;`, a control character and a web address. | Emoji and Hindi stay; two spaces and a line break become one space. The website text keeps its capitals and errors; marks and control characters are gone, `&amp;` reads "&", the address is plain text. | Blocker |
| 10 | Three kinds of empty | The website said nothing, the owner emptied the box, the owner typed only spaces. | All three: no own value. | Blocker |
| 11 | Time | An own maturity date of 29 Feb 2032, of yesterday, and of today. | All three are allowed. The one of yesterday gives the sign "Already ended" and its message; the one of today gives nothing (XC-14). | Blocker |
| 12 | Must-not rules | — | An own value must not change a website's value, must not be sent to a website, must not remove a risk sign, must not write a row in the websites' history, must not change after the Move, must not make a Fetch by itself. Each one has a case in §8. | Blocker |
| 13 | Blockers versus accepted risks | The owner types 83.4 for 8.34. | It is inside the limits and is taken; "Website: 8.34" stands under it. | Accepted risk — owner: the Developer; the line under the box shows the mistake |
| 14 | State check | Each of: before a Fetch, "Checking", "Found", "Not Found", "Offline", "No answer", "App error", waiting time. | Pencils after "Found", "Not Found", "Offline" and "No answer". While a new Fetch of the same ISIN runs or waits, own values stay visible and boxes stay closed. | Blocker |
| 15 | Network loss mid-action | The line is cut while the owner edits. | Nothing changes: editing needs no line. | Blocker |
| 16 | Scale limits | All 11 boxes have own values and 6 agencies rate the bond. | Everything shows; the form scrolls without a jump. | Blocker |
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
| 27 | Old app version | An app without this feature opens the database of version 4. | It refuses the newer file, as planned in FEAT-237. | Accepted risk — owner: the Developer; Android installs no older version over a newer one |

## 4. Business rules and dependencies

### Business rules

The rules live once in `design/db/coverage/business-rules.csv` and `docs/planning/db_claude_core_rules_psrs_20261209.json`; the owner of all is the Developer. DBC-24, DBC-28, DBC-34, DBC-35 and DBC-39 get the new words of §11 before the build.

| Rule | Statement | Where this feature meets it |
|---|---|---|
| DBC-28 (B10), new words | The website's value is never edited; the owner can put an own value beside it. | AC-1, XC-4 |
| DBC-24 (B7), new words | On the Watchlist everything the owner entered can be changed and deleted; from the Portfolio on nothing. | AC-8 |
| DBC-22 (B6) | Remove leaves no trace. | AC-8 (4) |
| DBC-10 (B18) | The Move removes the entries at other brokers. | their own values go with them; those of the bought entry stay |
| DBC-29 | Danger, reason Rating lowered, follows each agency. | AC-7 row g |
| DBC-28 (B10): never invents a fact | The remark says only what the website said; nothing is worked out or guessed. | XC-15, XC-17 |
| DBC-34 | Credit day: Move form, else own value, else the website. | new words in §11 |
| DBC-39 | A failed Fetch never blocks Save. | AC-2 |
| DBC-03 (B1) | A company is known by its issuer code or its name. | an own name counts for this rule only when no website gave one |
| DBC-27 (C-SCHED) | The hint for a payout is face value, coupon and cycle times quantity. | uses the value that counts; new words in §11 |

### Dependencies

| Operation | Features that use it |
|---|---|
| `createBond` | FEAT-009, FEAT-011, FEAT-012, FEAT-013, FEAT-014, FEAT-020, FEAT-021, FEAT-118, FEAT-240 |
| `lookupIsin` | FEAT-009, FEAT-010, FEAT-012, FEAT-022, FEAT-199, FEAT-240 |
| `updateBond` | FEAT-018, FEAT-035, FEAT-118, FEAT-240 |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `bond_instrument` R | `applyLookup`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getPayments`, `getWatchMonths`, `moveBond`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync` |
| `bond_position` RU | `deleteWatchBond`, `getBondFacts`, `getBondHistory`, `getBonds`, `getDashboard`, `getGoalDetail`, `getGoals`, `getWatchMonths`, `moveBond`, `searchEntities` |
| `change_log` C | `deleteWatchBond`, `getBondHistory`, `moveBond`, `searchEntities` |

| depends on → | FEAT-009 | FEAT-020 | FEAT-200 | FEAT-237 | FEAT-240 |
|---|---|---|---|---|---|
| FEAT-009 | — |  |  |  |  |
| FEAT-020 |  | — |  |  |  |
| FEAT-200 | ● |  | — |  |  |
| FEAT-237 |  |  |  | — |  |
| FEAT-240 | ● | ● |  | ● | — |

What crosses each link, and whether this feature's change crosses it:

- **FEAT-237 Fetch merge:** gives the websites' values, the check of their limits, the line for old data and database version 3. It must be built first. This feature adds the cover facts to its merge and makes database version 4. Crossed.
- **Issue 525 (FEAT-009):** builds the lines under Rating on the same boxes. This feature starts after it. Crossed.
- **FEAT-021 Source Note + Save + chips:** builds `createBond` and sends `ownValues` with it. It calls the storing function of this feature.
- **FEAT-035 Overflow bottom-sheet actions:** builds the change after Save (see §11 "Changing after Save") through `updateBond`.
- **FEAT-030, FEAT-033 Move:** nothing to build for own values: the trigger locks them when the Holding exists.
- **FEAT-034, FEAT-036 Remove:** nothing to build: own values stand in the row that Remove deletes.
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
| A7 How is it secured? | the bond has cover facts | "More" opens the window; Close, Android Back or a tap beside it closes it | the form, unchanged |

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
| `bond_instrument.cover_percent`, `source_snapshot.cover_percent` | the asset cover in percent | whole number in ten-thousandths of a percent, 100,000 to 10,000,000 (10 to 1,000 percent); only together with `cover_kind`; empty = not known | no | the Developer; public fact of a website |
| `bond_instrument.cover_kind`, `source_snapshot.cover_kind` | what the asset cover refers to | `principal` or `principalAndInterest` | no | the same |
| `bond_instrument.cover_text`, `source_snapshot.cover_text` | the text of the website about the pledged assets | 1 to 1,000 characters | no | the same |
| `v_bond_fact` | a view: for each Bond Position the value that counts and whose it is, for each fact but the rating | worked out when read | — | the Developer |

The change request adds the row to `design/db/coverage/data-requirements-inventory.csv` and to `design/db/governance/classification.csv`.

### History and deletion

Each stored, changed or removed own value is one row of `change_log`, action `fieldFilled`, whose meaning becomes "a field was filled or changed". Remove deletes own values and their history with the entry (DBC-22). Of a bought bond both stay for good (DBC-23).

### Error paths, their tests and safe answers

Each row of the §5 error table has a case in §8. An answer names the field and the code, never the value.

## 8. Test cases

Every case verifies one criterion. Common to all unless a row says otherwise: **owner** the Developer; **test data** the synthetic bond A, never a real entry; **setup** the form with a stand-in for the engine, or an empty database of version 4; **after** the folder is deleted. Automated cases live in `apps/frontend/test/features/watchlist/feat240_*_test.dart` and `apps/backend/tests/test_feat240_*.py` and carry their IDs in their names. Each case is written before its code and fails first.

### Test cases

| TC | Criterion | Kind | Given | Steps | Then | Level | Tags | Priority |
|---|---|---|---|---|---|---|---|---|
| FEAT-240.TC-1 | AC-1 | positive | the form with bond A after "Found" | 1. Tap the pencil of Coupon. 2. Enter 9.60. 3. Press Enter. | 9.60 as own; "Website: 9.50" and "Use it"; the other boxes unchanged | widget | feature, regression · automated | critical |
| FEAT-240.TC-2 | AC-1 | positive | the same form | 1. Change each of the 11 boxes once, by typing, list or calendar. | 11 own values, each with its website line | widget | feature · automated | critical |
| FEAT-240.TC-3 | AC-1 | negative | the same form | 1. Look for a pencil at the ISIN and at Expected Yield. 2. Open Coupon. 3. Press Android Back. | no pencil at either; no own value after Back | widget | feature · automated | critical |
| FEAT-240.TC-4 | AC-2 | positive | "Found" without a maturity date; then "Not Found", "Offline" and "No answer" | 1. Fill an empty box in each state. | the own value with "Website: nothing found" and no button, 4 times | widget | feature, regression · automated | critical |
| FEAT-240.TC-5 | AC-2 | negative | before a Fetch, while "Checking", after "App error" | 1. Look for pencils. 2. Tap a box. | 0 pencils; no box opens | widget | feature · automated | critical |
| FEAT-240.TC-6 | AC-3 | positive | Coupon with the own value 9.60 | 1. Tap "Use it". | 9.50 as the website's; no line | widget | feature, regression · automated | critical |
| FEAT-240.TC-7 | AC-3 | negative | Coupon with the own value 9.60 and an empty website value | 1. Look for "Use it". 2. Empty the box. | no button; the box shows "—" | widget | feature · automated | scheduled |
| FEAT-240.TC-8 | AC-3 | boundary | Coupon with the own value 9.60, website 9.50 | 1. Enter 9.5, then 9.5000, then 9.5001. | no own value for the first two; an own value for the third | unit | feature · automated | critical |
| FEAT-240.TC-9 | AC-4 | positive | own coupon 9.60; the engine now says 9.55 | 1. Fetch the same ISIN. | 9.60 with "Website: 9.55" | widget | feature, regression · automated | critical |
| FEAT-240.TC-10 | AC-4 | negative | own coupon 9.60 | 1. Fetch another ISIN. 2. Start again and tap the cross. | no own value in both | widget | feature, regression · automated | critical |
| FEAT-240.TC-11 | AC-4 | boundary | own coupon 9.60; the ISIN is changed by one letter and back | 1. Fetch the first ISIN again. | 9.60 is back, because no other ISIN was fetched | widget | feature · automated | scheduled |
| FEAT-240.TC-12 | AC-5 | negative | each number and text field | 1. Enter the wrong values of edge cases 6 and 7. | the message of the field; the text stays; no own value | widget | feature, regression · automated | critical |
| FEAT-240.TC-13 | AC-5 | positive | Coupon open with 950 and its message | 1. Change it to 9.50 and press Enter. | the message is gone; the box is closed | widget | feature · automated | critical |
| FEAT-240.TC-14 | AC-5 | boundary | the boundary values of edge case 6 | 1. Check each in the app and in the engine. | the same answer in both for every value | unit | feature, regression · automated | critical |
| FEAT-240.TC-15 | AC-6 | positive | CARE AA- shown; then a Fetch with ICRA A+ as the weakest | 1. Choose AA. 2. Fetch again. 3. Tap "Use it" at Rating Agency. | AA and CARE as own; the same after the Fetch, with "Website: A+" and "Website: ICRA"; then A+ and ICRA | widget | feature, regression · automated | critical |
| FEAT-240.TC-16 | AC-6 | negative | own rating AA by CARE | 1. Read the line with all ratings. | it names no own rating | widget | feature · automated | critical |
| FEAT-240.TC-17 | AC-6 | boundary | the owner chooses Unrated | 1. Look at Rating Agency. | "None", closed; the red sign of Unrated | widget | feature · automated | scheduled |
| FEAT-240.TC-18 | AC-7 | negative | rows a, c, e, f and g of AC-7 | 1. Show each bond. | the sign or line of the website stays, with the words of the row; at row c "1 risk sign: Unsecured" stands under "Found" before and after the own value "Secured" | widget | feature, regression · automated | critical |
| FEAT-240.TC-19 | AC-7 | positive | rows b and d of AC-7 | 1. Show each bond. | the sign of the own value shows, counted once | widget | feature, regression · automated | critical |
| FEAT-240.TC-20 | AC-7 | boundary | row h; BBB- against BB+ | 1. Show each bond. | no sign at BBB-, the red sign at BB+ | unit | feature · automated | critical |
| FEAT-240.TC-21 | AC-8 | positive | bond A watched at two brokers, own coupon 9.60 | 1. Store 9.70. 2. Store an emptied coupon. | 9.70 in both entries; then no own coupon in both | integration | feature, regression · automated | critical |
| FEAT-240.TC-22 | AC-8 | negative | bond A bought, own coupon 9.60 | 1. Store 9.70 through the engine. 2. Write it straight into the database. | `conflict`; the trigger refuses the second; 9.60 stays | integration | feature, regression · automated | critical |
| FEAT-240.TC-23 | AC-8 | boundary | bond A was bought and is finished; the same ISIN is watched again | 1. Store the own coupon 9.80 for the new entry. | 9.80 for the new entry; 9.60 stays with the finished one | integration | feature · automated | critical |
| FEAT-240.TC-24 | AC-8 | positive | bond A watched at two brokers with own values | 1. Remove one entry. | its row, own values and log rows are gone; the other entry is unchanged | integration | feature · automated | critical |
| FEAT-240.TC-25 | XC-1 | negative | a save with own values and no nonce | 1. Send it. | 401; 0 changes | integration | regression · automated | critical |
| FEAT-240.TC-26 | XC-2 | negative | Hide amounts on, an own Face Value | 1. Show the form. | the face value shows, the owner's amounts are masked | widget | regression · automated | scheduled |
| FEAT-240.TC-27 | XC-3 | negative | the four wrong requests of XC-3 | 1. Send each. | 400 with the field name; 0 changes; the value is not in the answer | contract | regression · automated | critical |
| FEAT-240.TC-28 | XC-4 | negative | `couponPercent` beside `ownValues` in both operations | 1. Send each. | 400; facts and history unchanged | contract | regression · automated | critical |
| FEAT-240.TC-29 | XC-5 | negative | own values stored; a Fetch with recorded requests | 1. Look the ISIN up. | none of the recorded requests holds an own value | integration | regression · automated | critical |
| FEAT-240.TC-30 | XC-6 | positive | the semantics of all boxes in their states | 1. Read them. 2. Edit, use a wrong value, tap "Use it". | the words and the focus of XC-6; every target at least 48 dp | widget | feature, regression · automated | critical |
| FEAT-240.TC-31 | XC-6 | positive | TalkBack on the Developer's phone, test app | 1. Edit Coupon by ear. | each step is spoken; no step needs sight | manual | feature · manual only | critical |
| FEAT-240.TC-32 | XC-7 | boundary | 200 percent letters, 320 dp, keyboard open | 1. Show each state of a box. | nothing is cut or covered; contrast values hold | widget | feature, regression · automated | critical |
| FEAT-240.TC-33 | XC-8 | positive | offline after a Fetch | 1. Edit all 11 boxes. 2. Count the calls. | 0 calls; each edit within 100 ms | widget | feature · automated | scheduled |
| FEAT-240.TC-34 | XC-9 | positive | store 9.60, change to 9.70, remove, for two entries | 1. Read `change_log` and the engine log. | 3 rows for each entry with earlier and new value; no value in the engine log | integration | feature, regression · automated | critical |
| FEAT-240.TC-35 | XC-10 | positive | a perpetual bond of the saved answers with the year 2099; then the choice "No end date" | 1. Show each. | "No end date"; no next interest date from 2099 | widget | feature, regression · automated | critical |
| FEAT-240.TC-36 | XC-10 | negative | a bond whose end date nobody knows | 1. Show it. | "—" | widget | feature · automated | critical |
| FEAT-240.TC-37 | XC-11 | positive | the Face Value box | 1. Type 10000000. 2. Put a digit in the middle. 3. Delete one. | the commas are right after each key; the cursor stays behind the digit | widget | feature, regression · automated | critical |
| FEAT-240.TC-38 | XC-12 | positive | the entries of XC-12 | 1. Read the view for each entry. 2. Compare every column. | the values, website's values and sources of XC-12 | integration | feature, regression · automated | critical |
| FEAT-240.TC-39 | XC-12 | negative | a planted query that reads `coupon_percent` of `bond_instrument` for a page | 1. Run the check of the readers. | 1 violation with its file; the merge and the rating Alerts are allowed | static | regression · automated | critical |
| FEAT-240.TC-40 | XC-13 | positive | the word list of the contract, the engine's table and the app's list | 1. Compare them. 2. Store each of the 26 grades and Unrated. | equal in words and order; 27 stored | contract | feature, regression · automated | critical |
| FEAT-240.TC-41 | XC-13 | negative | AAA+, D-, AAAA, and AA with an ending that does not exist | 1. Send each as an own rating. | 400 with the field name; nothing stored | contract | feature · automated | critical |
| FEAT-240.TC-42 | XC-9 | boundary | a clock that stands still, then one that goes back 1 hour | 1. Store 9.60 and 9.70 at each clock. | 4 rows, each later than the one before; no error | integration | feature, regression · automated | critical |
| FEAT-240.TC-43 | AC-8 | boundary | all 11 facts with their longest values; the company name of 120 emoji | 1. Store them. 2. Read them. | stored inside the 1,000 characters and read back the same | integration | feature · automated | critical |
| FEAT-240.TC-44 | XC-14 | positive | bond A with 14 Mar 2024; then the same bond that is also Unsecured | 1. Show the form. | "1 risk sign: Already ended", then "2 risk signs: Already ended, Unsecured"; the message directly under the line; the box red; no button to close it | widget | feature, regression · automated | critical |
| FEAT-240.TC-45 | XC-14 | boundary | the maturity dates yesterday, today and tomorrow; the clock at 18:29:59 and 18:30:00 UTC; the phone in the zone of New York | 1. Ask for the sign. 2. Let the clock pass 18:30:00 UTC with the form open. | yes, no, no by the day in India; the sign of a bond that ended today comes at 18:30:00 UTC | unit | feature, regression · automated | critical |
| FEAT-240.TC-46 | XC-14 | negative | "No end date"; no date known; a government bond with 14 Mar 2024 | 1. Show each. | nothing for the first two; sign and message for the third | widget | feature · automated | critical |
| FEAT-240.TC-47 | AC-7 | negative | rows i, k and l of AC-7 | 1. Show each bond. 2. Fetch it again. | sign, message with 14 Mar 2024 and red box stay beside the own value | widget | feature, regression · automated | critical |
| FEAT-240.TC-48 | AC-7 | positive | row j of AC-7, also after "Not Found" and "Offline" | 1. Enter 14 Mar 2024. 2. Tap "Use it" or empty the box. | sign and message come under the state line; after 2 they are gone | widget | feature, regression · automated | critical |
| FEAT-240.TC-49 | XC-15 | positive | rows 1, 2, 5, 13 and 14 of XC-15 | 1. Show each bond. | box, tag, remark and "More" of the row, word for word; no tick | widget | feature, regression · automated | critical |
| FEAT-240.TC-50 | XC-15 | negative | rows 3, 6, 7, 8, 9 and 17 of XC-15 | 1. Show each bond. 2. Look for "More". | box, tag and remark of the row; no "More" at rows 3 and 6 to 9; the red sign at rows 6 and 7 only | widget | feature, regression · automated | critical |
| FEAT-240.TC-51 | XC-15 | negative | rows 10, 11 and 12 of XC-15 | 1. Enter the own value. 2. Tap "Use it". | no tag, no line of the asset cover and no "More"; after 2 all is as before | widget | feature, regression · automated | critical |
| FEAT-240.TC-52 | XC-15 | boundary | row 4 of XC-15; a cover of 110, 99.999 and 133.3333 percent | 1. Show each bond. | "Asset cover not known." with "More"; then 110%, 99.99% and 133.33% | widget | feature, regression · automated | critical |
| FEAT-240.TC-53 | XC-16 | positive | the saved answer with 110 percent of principal and its text | 1. Tap "More". 2. Read the window. 3. Close it with Close, with Android Back and with a tap beside it. | title, sentence and text of the website; the form unchanged each time; 0 calls | widget | feature, regression · automated | critical |
| FEAT-240.TC-54 | XC-16 | boundary | a text of 1,000 characters at 200 percent letters and 320 dp; then a bond without a text | 1. Open the window. 2. Scroll to the end. | title and Close stay in view, the last word can be read; without a text no "Text of the website:" | widget | feature, regression · automated | critical |
| FEAT-240.TC-55 | XC-16 | negative | a text with a web address and `<a href>` | 1. Open the window. 2. Tap the address. | plain text; nothing opens | widget | regression · automated | critical |
| FEAT-240.TC-56 | XC-17 | positive | the 9 saved answers of India Bond Info in `apps/backend/tests/fixtures/indiabondinfo/` that hold a bond | 1. Read, store and send each. | 4 bonds Secured with percentage, what it covers and text, as in the file; 5 bonds Unsecured with null | integration | feature, regression · automated | critical |
| FEAT-240.TC-57 | XC-17 | negative | answers with the wrong covers of edge case 7; Unsecured with cover facts; one website Secured with cover facts, another one Unsecured | 1. Read each. 2. Read the log. | no asset cover, the other facts are there; null for the last two; a log line with field and rule, without the value | unit | feature, regression · automated | critical |
| FEAT-240.TC-58 | XC-17 | boundary | the covers and texts of edge case 6 and the text of edge case 9 | 1. Read each. 2. Write each into the database. | 10 and 1,000 percent are stored; the text of 1,001 characters is cut between two words and ends with "…"; the database refuses what the engine refuses | unit | feature, regression · automated | critical |
| FEAT-240.TC-59 | XC-17 | positive | stored cover facts; then a Fetch where the website is down, one where it sends another cover, one where it says Unsecured | 1. Fetch three times. | first the old facts and "Security" in the line for old data; then the new ones and one history row for each changed value; then none | integration | feature, regression · automated | critical |
| FEAT-240.TC-60 | XC-17 | positive | a database of version 3 with a secured, an unsecured and an unknown bond, two entries and own values | 1. Upgrade it to version 4. 2. Compare every row. | every row and value kept, the 6 new columns empty, the view answers | integration | regression · automated | critical |
| FEAT-240.TC-61 | XC-18 | positive | the semantics of the box, the remark, "More" and the window; 200 percent letters at 320 dp | 1. Read them. 2. Open and close the window. | the words and the focus of XC-18; targets at least 48 dp; nothing cut | widget | feature, regression · automated | critical |
| FEAT-240.TC-62 | XC-18 | positive | TalkBack on the Developer's phone, test app | 1. Read the box, open "More" and close it by ear. | each step is spoken; no step needs sight | manual | feature · manual only | scheduled |
| FEAT-240.TC-63 | XC-19 | positive | covers of 110, 80 and 60 percent, each of principal and of principal and interest; rows 3 and 4 of XC-15 | 1. Show each bond. | green, orange and red with the number; twice orange "Cover not known"; the remark grey; the contrast of XC-19 | widget | feature, regression · automated | critical |
| FEAT-240.TC-64 | XC-19 | boundary | covers of 74.9, 74.99, 74.9999, 75, 99.6, 99.99, 99.9999 and 100 percent | 1. Show each bond. | red 74.9%, 74.99%, 74.99%; orange 75%, 99.6%, 99.99%, 99.99%; green 100%; the same number in tag and remark | widget | feature, regression · automated | critical |
| FEAT-240.TC-65 | XC-19 | negative | a cover of 60 percent with the own value Unsecured; rows 6 to 9, 11, 12 and 17 of XC-15 | 1. Show each bond. 2. Tap "Use it" at the first. | no tag; after 2 the red "60% covered" is back | widget | feature, regression · automated | critical |
| FEAT-240.TC-66 | XC-20 | positive | a cover of 60 percent; then the same bond that is also Unrated | 1. Show the form. 2. Read the semantics. | "1 risk sign: Low asset cover"; then "2 risk signs" with both names, each once; both are spoken | widget | feature, regression · automated | critical |
| FEAT-240.TC-67 | XC-20 | negative | covers of 80 and 110 percent, "Cover not known", a government bond with 60 percent | 1. Show each bond. | no sign "Low asset cover" | widget | feature, regression · automated | critical |
| FEAT-240.TC-68 | XC-20 | boundary | covers of 74.99, 74.9999 and 75 percent | 1. Ask for the signs. | yes, yes, no | unit | feature, regression · automated | critical |
| FEAT-240.TC-69 | XC-18 | boundary | the longest tag "Cover not known" and "99.99% covered" at 200 percent letters and 320 dp | 1. Show the box. | the tag stands under the word; the pencil is free and at least 48 dp; nothing is cut | widget | feature, regression · automated | critical |
| FEAT-240.TC-70 | AC-7 | negative | rows m and n of AC-7 | 1. Show each bond. 2. Tap "Use it" at row n. | "Low asset cover"; then "Unsecured", counted once; after 2 "Low asset cover" again | widget | feature, regression · automated | critical |

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-1, TC-2 | TC-3 | not applicable — the criterion has no range |
| AC-2 | TC-4 | TC-5 | not applicable — the criterion has no range |
| AC-3 | TC-6 | TC-7 | TC-8 |
| AC-4 | TC-9 | TC-10 | TC-11 |
| AC-5 | TC-13 | TC-12 | TC-14 |
| AC-6 | TC-15 | TC-16 | TC-17 |
| AC-7 | TC-19, TC-48 | TC-18, TC-47, TC-70 | TC-20 |
| AC-8 | TC-21, TC-24 | TC-22 | TC-23, TC-43 |
| XC-1 | not applicable — the case of the other kind proves the criterion | TC-25 | not applicable — the case of the other kind proves the criterion |
| XC-2 | not applicable — the case of the other kind proves the criterion | TC-26 | not applicable — the case of the other kind proves the criterion |
| XC-3 | not applicable — the case of the other kind proves the criterion | TC-27 | not applicable — the case of the other kind proves the criterion |
| XC-4 | not applicable — the case of the other kind proves the criterion | TC-28 | not applicable — the case of the other kind proves the criterion |
| XC-5 | not applicable — the case of the other kind proves the criterion | TC-29 | not applicable — the case of the other kind proves the criterion |
| XC-6 | TC-30, TC-31 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-7 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion | TC-32 |
| XC-8 | TC-33 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-9 | TC-34 | not applicable — the case of the other kind proves the criterion | TC-42 |
| XC-10 | TC-35 | TC-36 | not applicable — the case of the other kind proves the criterion |
| XC-11 | TC-37 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-12 | TC-38 | TC-39 | not applicable — the case of the other kind proves the criterion |
| XC-13 | TC-40 | TC-41 | not applicable — the case of the other kind proves the criterion |
| XC-14 | TC-44 | TC-46 | TC-45 |
| XC-15 | TC-49 | TC-50, TC-51 | TC-52 |
| XC-16 | TC-53 | TC-55 | TC-54 |
| XC-17 | TC-56, TC-59, TC-60 | TC-57 | TC-58 |
| XC-18 | TC-61, TC-62 | not applicable — the case of the other kind proves the criterion | TC-69 |
| XC-19 | TC-63 | TC-65 | TC-64 |
| XC-20 | TC-66 | TC-67 | TC-68 |

Known coverage gaps: none — every criterion has at least one case.

### Results

| TC | Status | Environment | Date | Tester | Defect |
|---|---|---|---|---|---|
| TC-1 … TC-70 | unexecuted | — | — | — | — |

A run updates this table and the traceability matrix in the same change. A changed criterion marks its cases "reassess".

### Exploratory charter

Not required while the risk class is Normal (Test Plan §9.10). The Developer tries the form at Stop 1.

## 9. Open questions, assumptions and decisions

### Open questions

None blocking for this feature. The four questions of the outline are answered (§13). The board of the box Security leaves these points open; each has a proposal that is built unless the Developer says otherwise. They are shown at Stop 1:

1. **Only the text is known, no percentage** (accepted by the main terminal): the orange tag "Cover not known", the line "Asset cover not known." and "More". Otherwise the text would be lost, and "Asset details not known." would be untrue.
2. **A website says Unsecured and sends cover facts too, or two websites disagree:** Unsecured wins; the cover facts are not stored and not shown. The worse of the two counts, as for every warning.
3. **An own value:** the tag, the line of the asset cover and "More" go, because they explain the word of the website. An own "Secured" gets no tag, also not "Cover not known": that tag tells what a website left out, and an own "Secured" is only possible when the website says Unsecured or nothing. "Website: Unsecured" with its red sign, or "Website: nothing found", stands under the box and says more. "Website: …" and "Use it" stand there. "No assets protect your money." stands whenever the website or the own value says Unsecured.
4. **A long or broken text:** marks, control characters and double spaces are removed; at most 1,000 characters, cut between two words with "…". Capitals and typing errors stay, because it is the text of the website. The longest of the saved answers has 404 characters.
5. **Zero coupon and matured bonds:** nothing special; the box says what the website said, and the signs "At maturity" and "Already ended" stand beside it.
6. **An own "Unsecured" over a cover below 75 percent:** the sign "Unsecured" takes the place of "Low asset cover". Both speak of the same fact, so the worse one counts once, as with two ratings; the line under "Found" does not get shorter.
7. **A percentage below 10** counts as not known: a website can mean "1.1 times" with 1.1, and the app never guesses.
8. **A government bond** (no tag: ruling of the Developer): "Unsecured" without red and without the remark, as its signs today; a low asset cover gives no sign.

9. **For FEAT-021, answered on 2026-12-26:** Save refuses a bond whose maturity date that counts is before today. The rule is in the decision log below.

### Decision log

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-12-26 | the Developer | Pencil on every fetched box; own values stay on a new Fetch; "Use it"; "No end date". | FE-D-17, FE-D-18 |
| 2026-12-26 | the Developer | Everything on the Watchlist can be edited, changed and deleted, also after Save; from the Portfolio on nothing. | question 3 of the plans |
| 2026-12-26 | the Developer | The worse of website's and own value counts for every warning. | a danger is never hidden |
| 2026-12-26 | the Developer | A bond that already ended shows the sign "Already ended" and a message at the top, always; an own date never switches it off; a bond that ends today shows nothing. | FE-D-20 |
| 2026-12-26 | the PM (Claude, main terminal); the Developer knows it | "Save to Watchlist" refuses a bond that already ended and shows the red message of FR-015. Save looks at the value that counts: the own date if there is one, else the date of the website. If it is before today in India, Save refuses. Website 14 Mar 2024 and own date 14 Mar 2030: the sign and the message stay, and Save works. FEAT-021 builds and tests the refusal, in the form and in the engine; this feature builds only the sign and the message. | nobody saves a bond that cannot be bought any more; the pencil exists because a website can be wrong |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | "Already ended" stands first in the line of the signs, and the message names the website's date when both dates are past. | the message belongs directly under it; the website's date is the confirmed one |
| 2026-12-26 | the Developer | Pencils also after "Not Found" and "Offline"; no call date now. | the bond can be saved then |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | "No answer" is treated like "Offline"; "App error" has no pencils. | the question named it; after an app error the engine could not save |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | Own values stand on the entry (`bond_position`), not on the bond as version 0.1.0 said. | the Move locks an entry and Remove deletes it; §11 |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | The change after Save is built by FEAT-035, whose Edit target opens this form. | one form for both, as the note of FE-S-07 proposed |
| 2026-12-26 | the Developer | The box Security with one remark, "More" and the window "How is it secured?" with Close: "security-final.html - Design, locked and update all the documents, including glossary." | FE-D-26, issue 535; board `watchlist_security_box.html` |
| 2026-12-26 | the Developer | The cover tag in the box Security, green from 100 percent, orange from 75 to below 100 and when the cover is not known, red below 75 with the risk sign "Low asset cover": "design locked asset-cover-final.html". Earlier pictures with coloured lines and strips are dropped. | FE-D-27; board `watchlist_asset_cover.html` |
| 2026-12-26 | the main terminal | Confirmed as technical points: no tag for an own "Secured", and the sign "Unsecured" of the website stays under "Found"; an own "Unsecured" takes the place of "Low asset cover"; a government bond has neither tag nor that sign. | the worse of the website's value and the own value counts (AC-7) |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | The proposals 1 to 5, 7 and 8 above, and the rows 5, 7 and 9 to 14 of XC-15. | the boards show six states; the rest follows its words and the rules of the risk signs |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | The cover facts get columns of their own in a new database version 4, not in version 3. | version 3 belongs to FEAT-237, which is built and audited without them |

### Assumptions

1. We assume the shared formatter for amounts, which Builder 1 makes for #521, can be used for Face Value with 2 decimals. If that is not true, XC-11 must be revisited.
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
7. Do not work out or guess an asset cover, and do not correct the text of a website.
8. Do not leave the texts "Secured bond" and "Backed by assets of the issuer …" in the app, its text file or a test.

## 10. Review record

### Review record

| Field | Value |
|---|---|
| Spec version reviewed | none yet |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0 |
| Reviewers by role | Kimi — developer and tester; AGY — security reviewer and tester; the Developer — product owner; the Developer — designer at Stop 1 |
| Where | the audit before the build and the pull request into `feat` |
| In review → verdict | not started |
| Outcome | pending |
| Rationale | pending |
| Open risks | see §11 "Risks" |
| Conditions and deadlines | the change request (schema, contract, rules) has the Developer's yes before the first line of code |
| Follow-ups | the size, and the feature number in the inventory lists |

### Review items

The author's own check; the reviewers decide.

| Item | Status | Note |
|---|---|---|
| Clarity | pass | terms and the example bond stand at the top of §2 |
| Completeness | pass | every step has its error path; 27 edge kinds |
| Consistency | accepted risk | the places of §11 say "read-only" until the change request; owner: the Developer |
| Correctness | pass | limits from `design/db/schema.sql` and the locked boards |
| Testability | pass | 70 cases, each for one criterion |
| Scope | pass | 7 named non-goals |
| Contracts and data | accepted risk | contract and the database versions 3 and 4 wait for the yes; owner: the Developer |
| Release safety | pass | empty columns only; forward only; version 4 tried in memory on version 3 |
| Dependencies | pass | after FEAT-237, issue 525 and #521; before FEAT-021 |

## 11. Four-layer outline

- **Front end:** page Watchlist, locked board `design/frontend/stitch/confirmed/watchlist/`; components E9 Text input, E8 Buttons, E15 IconButton; states — E9: default · focused · filled · invalid · disabled; edge: long text truncates; E8: default · pressed · focused · disabled; edge: long label ellipsis, missing value; E15: default · pressed · focused · disabled; edge: long label ellipsis, missing value.
- **Contract:** `createBond` POST /bonds, request: Idempotency-Key (header, required); body {isin*, company, name, amount, watchState*, expectedYieldPercent, qty, broker, sourceNote} → 201, 400, 401, 409, 413, 415, 422, 500; `lookupIsin` GET /watch/lookup, request: isin (query, required) → 200, 400, 401, 429, 500, 502; `updateBond` PATCH /bonds/{bondId}, request: bondId (path, required); If-Match (header); Idempotency-Key (header, required); body {company, name, amount, expectedYieldPercent, qty, broker, sourceNote} → 200, 400, 401, 404, 409, 412, 413, 415, 422, 500 (* = required) — linked, never copied: `contracts/openapi.yaml`.
- **Database:** `bond_instrument` R, `bond_position` RU, `change_log` C; all existing tables of the locked schema (`design/db/schema.sql`); migration: yes, §12.
- **Back end:** controller → service `watchlist_service` → repository; each write is one transaction (NFR-CAP-002); authorization: the nonce guard (SEC-15) before routing, then the service rules.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.csv`).
- **Security:** SEC-01, SEC-03, SEC-09, SEC-12, SEC-15, SEC-16, SEC-18.
- **Non-functional:** NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003, NFR-UX-006; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-011, DC-014, DC-023.
- **Domain entities:** Bond Instrument, Bond Position, Change Log.
- **Observability:** `request_summary` per operation; no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.
- **Tables, more exactly:** `bond_position` gets one new column in database version 3 (see "How both values are stored" and §12); `bond_instrument` and `source_snapshot` get three each in version 4 (see "The cover facts"). The merge of FEAT-237 writes them at a Fetch, so the operation of this feature on `bond_instrument` stays R.
- **Size:** tier L of `sizeTiers` (`tools/sequence/work-order.json`). The amount of work is that of tier M, but the feature changes a security control, which is a tier L trigger: SEC-16 says today that no caller can write an official bond fact. It also reopens four locks: contract, schema, rule DBC-28 and the board of the form. So this spec gets all 13 sections.
- **Build order:** after FEAT-237 (it stores the values of the websites) and after the last child of #521 (same form files), before FEAT-021 (its Save carries the own values). The line of issue 525 under Rating is built first.
- **What this feature builds:** the pencils and boxes of the form, the check of an own value in app and engine, the function that stores, changes and removes own values, the lock at the Move, and the view; the box Security with its window, and the cover facts from the website to the form. FEAT-021 and FEAT-035 call the function.

### What the owner sees

| State | The box |
|---|---|
| Before a Fetch, while "Checking", after "App error" | as today, without a pencil |
| "Not Found", "Offline" or "No answer" | empty boxes, each with a pencil; an own value stands over "Website: nothing found" |
| Fact from a website | grey, with a pencil at the right end |
| No website has the fact | "—" ("Not known" for the rating), with a pencil |
| Pencil or box tapped | the box opens for typing, with the shown value in it and the keyboard that fits; fixed answers open a list, the maturity date opens the calendar with a button "No end date" |
| Own value | white with a green line; under it "Website: 8.34" and the button "Use it"; "Website: nothing found" without the button when there is none |
| Own rating better than the website's | the red or amber sign of the website stays, and under it stands "Better than the website says. Alerts still use BBB." |
| Own rating although no website knows one | the own rating with the line "No website confirms this rating." |
| The bond already ended | the red box Maturity Date; at the top, under the state, the line of the risk signs with "Already ended" and directly under it "This bond already ended on 14 Mar 2024. You cannot buy it any more." (board FE-D-20, `watchlist_ended_bond.html`) |
| Security | in place of the tick "Secured bond": the box "Security" with "Secured" or "Unsecured", the remark and "More" (board FE-D-26, `watchlist_security_box.html`; every case in the rows of XC-15). The box also holds the cover tag, and a cover below 75 percent the risk sign "Low asset cover" (board FE-D-27, `watchlist_asset_cover.html`) |

- "Website: …" under Rating and Rating Agency names the rating the boxes would show without the own one: the weakest, with equal grades the newest. The line with the ratings of all agencies stays below and names only what the websites say.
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
- "Better than the website says" compares with the weakest rating of the websites, and Alerts go on for every agency.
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
- "Government" typed as Issuer Type does not remove a risk sign: whether a bond counts as a government bond for the signs follows the website and the ISIN.
- **The boards show only a part.** The list in `watchlist_edit_icon.html` is an example with 15 grades: `BB-`, `B+`, `B-` and the signs and grades from `CCC+` to `C-` are missing there. The list of this table counts; the board is not edited.
- **`watchlist_final_add_form.html` has no box for it, and `watchlist_edit_icon.html` calls it "Secured bond".** It wins over the older boards for the lines under Rating only (its entry in `STITCH_LOCK_REGISTRY.json`). For this box `watchlist_security_box.html` wins over every older board: label "Security", the words "Secured" and "Unsecured", the remark and "More".
- An own company name never switches off the company rule (DBC-03): the rule uses the issuer code and the website's name, and the own name only when no website gave one.

### Screen reader, touch and large letters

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
| A. One JSON column `own_values` on `bond_instrument`, beside `field_sources` | the website's columns stay as they are, so the merge has 1 column to leave alone; one row is read; a bond has one truth for all its entries; no new table | the bond row is never deleted, so Remove needs an extra step; the Move locks an entry but not this row: after a sale the owner could not change the values of the newly watched bond without changing the finished one |
| B. A table with one row for each own value | the database can check field name, time and link | a new table, a join in every reader, and values of different types in one text column, so they are not checked either |
| **C. One JSON column `own_values` on `bond_position`** (the entry at one broker) | the merge never writes that table; Remove deletes the values by itself; the Move locks them with the trigger that locks the other entered values; a bond watched again after a sale starts fresh; adding an empty column needs no rebuild | two entries of one bond at two brokers could show two coupons; so the engine always writes all watched entries of the bond together. The database checks only that it is a JSON object |
| D. The own value replaces the fact | no new column | the website's value is lost: rules 2 and 3 cannot be kept |

**Recommendation: C, changed from A in version 0.2.0.** The answer that own values can change until the Move decides it: lock and Remove work on the entry, and the bond row is shared and permanent. Stored as text in the units of the columns, for example `{"coupon_percent": 83400, "maturity_on": "noEndDate", "rating": {"grade": "AA", "agency": "icra"}}`. No key means no own value, and an empty column means none at all.

- **The keys of `own_values`** are the names of the columns, 10 for the 11 boxes: `company_name`, `rating` (an object with `grade` and `agency`; for Unrated `{"grade": "unrated", "agency": null}`), `coupon_percent`, `face_value_minor`, `payout_cycle`, `issuer_type`, `listing_status`, `maturity_on`, `credit_day`, `is_secured` (0 or 1).
- **Stored without escapes:** the longest set of all 11 facts, with a company name of 120 emoji written as `\u…`, takes 1,737 characters and breaks the limit of 1,000. As plain letters the longest set takes 537 at most (measured), so the engine writes plain letters (`ensure_ascii=False`).
- **One place to read:** a view `v_bond_fact` in the same version gives, for each Bond Position, the value that counts for each fact and says whether it is the owner's (columns below). The shown rating is worked out by one function of the engine beside it, because the two-year limit depends on today. Every page and calculation reads these two, the risk signs with both values; the rating Alerts and the merge read the tables. So no reader can forget the own value.
- **The lock:** the trigger B7 of `bond_position` is replaced. Target amount, planned quantity, broker, expected yield, note and own values can change while the entry has no Holding. With a Holding a filled value never changes, and own values not at all.
- **"No end date"** needs a place too: an empty `maturity_on` means "not known". Version 3 adds `has_no_end_date` to `bond_instrument` and `source_snapshot`. The first website in the fixed order that names a date or says "no end date" wins.
- **Database version 3 together with FEAT-237:** `is_unrated`, `has_no_end_date`, `bond_position.own_values`, the table `instrument_rating`, an empty `last_fetched_at`, and the view. One change request. Existing rows get no own values and keep every value.
- **Two edits in one millisecond:** `uq_change_log_1` allows one row for each entry, action, field and time. The engine writes `logged_at` = the later of now and 1 ms after the newest row of the same entry, action and field, the rule of FEAT-237 for two runs. So the order also stays right when the clock goes back.
- **History: not in `instrument_change`.** That table is the history of what the websites said; each row needs a website, a row is never deleted, and DBC-29 reads "Rating lowered" from it. A typed "AAA" would count there as an upgrade and end a real Danger. Instead the engine writes one row of `change_log` for each own value that is stored, changed or removed: action `fieldFilled`, the fact, the value that counted before, the new one, actor `user`. The table allows this today; the word list says from now on "filled or changed". Remove deletes the rows with the entry.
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

### The cover facts

Only India Bond Info sends them, in the answer `instruments` that the engine reads today. `securedDetails` and `assetCover` stand beside `secured`.

| Fact | From | Rule | Else |
|---|---|---|---|
| percentage | `assetCover.assetCvrPercent` | a number from 10 to 1,000; at most 4 decimals are kept, the rest is cut off | the asset cover is not known |
| what it covers | `assetCover.assetCvge` | "Principal" → `principal`; "Principal + Interest" → `principalAndInterest`; capitals and spaces do not count | the asset cover is not known, also with a percentage |
| text | `securedDetails`; when that is empty the first filled `assetCover.assetList[].securityDetails` | see below | no text |

- **The text** is data, never code: marks such as `<b>` are removed, `&amp;` becomes "&", control characters and signs that could not be read become a space, and spaces in a row become one. The words that mean "nothing" for the engine today ("N.A.", "-", "Not Applicable" …) count as no text. More than 1,000 characters are cut after the last whole word that leaves room for " …".
- **One set:** percentage, what it covers and text come from one website and replace the stored set together, so a new percentage never stands beside an old text. A website that sends none of them changes nothing.
- **Only when Secured:** when the result of the merge is Unsecured or not known, the three columns are empty. The database refuses anything else.
- **What the app shows:** the percentage with at most 2 decimals, rounded down, without zeros at the end. Tag and remark show the same number. The step follows the stored number with its 4 decimals. Cutting and rounding only go down, and 75 and 100 are whole numbers, so number and colour always agree.
- **History:** a changed percentage and a changed `cover_kind` write a row in `instrument_change`, like every fact. The text writes none: a value there has at most 200 characters.
- **Old data:** the name `secured` in `olderFacts` also stands for the cover facts, and its word in the line is "Security".
- **Checked for 9 saved answers of a bond:** 4 Secured, each with a percentage (100, 100, 100, 110) and a text of 104 to 404 characters; 5 Unsecured, each with null. Whether more bonds send the text without a percentage is not known; row 4 of XC-15 is ready for it.

**Database version 4**, tried in memory on version 3 of FEAT-237 with a secured, an unsecured and an unknown bond: rows kept, 14 allowed and forbidden values answered as planned.

```sql
-- the same three for source_snapshot, with its name in the constraints
ALTER TABLE bond_instrument ADD COLUMN cover_percent INTEGER
  CONSTRAINT ck_bond_instrument_cover_percent CHECK (cover_percent IS NULL
    OR (cover_percent BETWEEN 100000 AND 10000000 AND is_secured IS 1));
ALTER TABLE bond_instrument ADD COLUMN cover_kind TEXT
  CONSTRAINT ck_bond_instrument_cover_kind CHECK ((cover_kind IS NULL) = (cover_percent IS NULL)
    AND (cover_kind IS NULL OR cover_kind IN ('principal', 'principalAndInterest')));
ALTER TABLE bond_instrument ADD COLUMN cover_text TEXT
  CONSTRAINT ck_bond_instrument_cover_text CHECK (cover_text IS NULL
    OR (length(trim(cover_text)) > 0 AND length(cover_text) <= 1000 AND is_secured IS 1));
```

- `cover_percent IS NULL OR` is needed: without it every unsecured bond breaks the change.
- The merge writes `is_secured` and the three columns in one statement, because the checks look at the whole row.
- The view `v_bond_fact` is made again with `cover_percent`, `cover_kind` and `cover_text`, empty while an own value of Security stands, and the same three with `website_` in front, unchanged.

### Changes of the contract

One change set, together with the ones of FEAT-237 and issue 525 (date of each rating, sign that the agencies differ):
1. `createBond` gets the optional object `ownValues` with the 11 facts, no other key allowed; rating and agency come together or not at all. An official fact beside it is still a 400, so a caller cannot pass an own value off as the website's.
2. `lookupIsin` and `applyLookup` answer with `ownValues` (empty when the bond has none) and `noEndDate`. The facts in the answer stay those of the websites.
3. `Bond`, `BondMaster` and the bond detail give the value that counts, `noEndDate`, and for each own value the website's value. `fieldSources` has the word `user` already.
4. `createBond` and `updateBond` have a field `company` today. With `ownValues.company` there are two ways to say the same, so `company` leaves both requests. No version of the app sends it yet.
5. `updateBond` gets `ownValues` too: a key that is sent changes, `null` removes the own value, a key that is not sent stays. For a bought bond the answer is 409. The other fields lose the words "fill-once" for a watched bond, and `null` empties them.
6. **A word list for the grades** (26, in the order of the engine) stands once in `contracts/shared-conventions.json`. The engine's table and the app's list are compared with it by a test (XC-13).
7. **`assetCover`** in the answers of `lookupIsin`, `getBondDetail` and `getBondFacts` (`lookup.json`, `bond.json`, `bond-master.json`), required, an object or null:

| Field | Type | Meaning |
|---|---|---|
| `percent` | number from 10 to 1000, or null | the asset cover |
| `covers` | `principal`, `principalAndInterest`, or null | what it refers to; null exactly when `percent` is null |
| `text` | string of 1 to 1000 characters, or null | the text of the website |

   It is null when the bond is not Secured, when nothing is known, and in `Bond` and `BondMaster` while an own value of Security stands. `fieldSources` gets the key `assetCover`. No request takes it: sent to `createBond` or `updateBond` it is a 400, like every official fact.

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
| B7 in `business-rules.csv`, `L4_integrity_rules.md`, `P2_constraints_triggers.md`, `domain-model.md`, and the trigger of `bond_position` | entered values fill-once | "entered values can change while the entry is only watched; fill-once from the Move on" |
| Contract `updateBond` and `createBond`, `catalog.json` line 541 to 543: "fill-once (DBC-24)" on five fields | a filled field cannot be changed (409) | "can be changed while the bond is watched; 409 once it is in the Portfolio" |
| DBC-27 | the payout hint is worked out from official facts | "from the value that counts: the own value, else the website's" |
| `supersedes_items` for AF-14 and ILF-05 | typing official facts is replaced by DBC-28 | add: "partly back since 2026-12-26: own values beside the website's (FEAT-240)" |
| FEAT-009 goal and term "Official bond facts" | the facts cannot be edited; read-only | "… cannot be edited by this feature; FEAT-240 puts an own value beside them" |
| FEAT-009 non-goal 6 | editing the official bond facts — read-only | "Own values for bond facts — FEAT-240 Edit a fetched value." |
| FEAT-009 §4, row DBC-28 | the owner never edits them | "The website's values are written only by the fetch merge; an own value is stored beside them (FEAT-240)." |
| FEAT-009 XC-7, TC-36 and its widget test | the field shows read-only, no keyboard opens | (1) "a tap on the box opens it for an own value and leaves the website's value unchanged"; TC-36 moves to FEAT-240 |
| FEAT-009 XC-7 (2), TC-28 | a save with an official fact is a 400 | stays; add "outside `ownValues`" |
| FEAT-009 XC-26 | after Copy the fact stays read-only | "(2) the fact is unchanged and the box stays closed" |
| FEAT-009 edge cases 11 and 12 | no date shows "—"; must not let the owner edit an official bond fact | 11: "shows "No end date""; 12: "must not change a website's value through an own value" |
| WL-C5 (PRD) | identity fields fill from fetch and are read-only | "… SHALL auto-fill from fetch; the owner MAY enter an own value; the ISIN SHALL show once, in the ISIN field, without a pencil." |
| WL-C6 (PRD) | fetched facts stand read-only under "Fetched facts" | "Fetched facts SHALL stand under the title "Fetched facts", each with a pencil; an own value SHALL look different and SHALL name the website's value." |
| WL-C7 | issuer type, listing status and maturity date auto-fill | add: "and MAY get an own value; a bond without an end date SHALL read "No end date"." |
| WL-C8 | credit day read-only AUTO, never user-entered | "… SHALL show Interest Credit Day from fetch; the owner MAY enter an own value; the Move credit day stays a Move-form field." |
| WL-C9 | Default History is disabled, COMING SOON | no change: it is no fetched fact |
| WL-C10 | the secured flag with help text | "The form SHALL show the box "Security" with "Secured" or "Unsecured": for a secured bond the asset cover in one line and "More" with the text of the website, or "Asset details not known."; a tag in the box SHALL name the asset cover, green from 100%, orange from 75% to below 100% or when it is not known, red below 75%; for an unsecured bond "No assets protect your money." in red. It MAY get an own value, which never removes the sign "Unsecured"." |
| WL-C24 | the signs without the asset cover | "The form SHALL mark Already ended, Unrated, a rating of BB+ or lower, Unsecured, Low asset cover (below 75%) and interest only at maturity with colour, sign and words, …"; the rest stays |
| WL-C5 to WL-C10 in `watchlist_psrs_20261126.json` | older words of the same rules | the same new words |
| B10 in `business-rules.csv`, `domain-model.md`, `L4_integrity_rules.md`, `P2_constraints_triggers.md` | official facts written only by the fetch merge | "the website's facts are written only by the fetch merge; own values stand in `bond_position` and never change a fact; ISIN and issuer link never change". The database triggers of B10 stay |
| `design/db/conventions.md`, the JSON use rule and rule S8 | the one JSON column is `field_sources` | "`field_sources`, `bond_position.own_values` (keys differ from entry to entry; the engine checks them) and `source_snapshot.all_ratings` (a raw copy of one day)" |
| `quality-rules.md`, `history-and-audit.md` | official facts only from fetch; kept as fetched | add: "own values are kept apart, in `bond_position.own_values`" |
| Contract `createBond`, also its 400 text | facts come only from the sync and are read-only; sending one is a 400 | "The website's facts come only from the sync. The owner's own values go in `ownValues`; a fact outside it is a 400." |
| Contract `updateBond` | official bond facts are read-only and not in this body | "The website's facts are not in this body; own values go in `ownValues` while the bond is watched; for a bought bond a change is a 409." |
| Contract `setListingStatus` | listing status is an official read-only fact | "an own listing status goes in `ownValues`"; it stays deprecated |
| Contract `BondMaster`, `Bond.listingStatus`, `ratingAudit.bondRating` | never user-edited; read-only | "the value that counts; `fieldSources` says whose it is"; `ratingAudit` stays the website's |
| `security-requirements.md`, `security-design.json` (SEC-16, mass assignment) | official facts cannot be written by any caller | "the website's facts cannot be written by any caller; own values are accepted only in `ownValues`, checked field by field" |
| `glossary.csv`: Bond Instrument, BondMaster | fetched, never typed by the user | "The merged facts of one bond from the websites, and beside them the owner's own values"; new terms "Own value" and "Website's value" |
| Inventory FEAT-012 | company, rating and agency are filled and read-only | "… are filled; each can get an own value; the ISIN cannot" |
| Inventory FEAT-014 | issuer type, listing status and maturity date are filled and read-only | "… are filled; each can get an own value; without an end date it reads "No end date"" |
| Inventory FEAT-015, and its widget test TC-1 | credit day is filled and read-only, with help text | "… is filled, with its help text, and can get an own value" |
| Inventory FEAT-017, its name and its widget test | Secured NCD + helper: a tick with a help text | "Security box"; the words of WL-C10; the test looks for the box, the remark and "More" |
| `app_en.arb` `factSecured`, `securedHelp` and the notes of `unsecured`; `feat009_risk_test.dart`, `feat017_secured_test.dart`, `feat018_target_fields_test.dart` | "Secured bond", "Backed by assets of the issuer, which are used first to repay these bondholders." | "Security"; the help text goes; the new words of XC-15 and XC-16 come |
| `glossary.csv` | Coupon only | new terms Security, Secured, Unsecured, Asset cover, Low asset cover, Principal, Pledged assets; Risk sign names the new sign |
| `design/db/coverage/definitions.py` and `design/db/conceptual/glossary.json`: `is_secured` | backed by security (secured NCD) | "whether the company pledged assets for the bond" |
| README of the gateway `indiabondinfo`, and its `source.json` | gives: secured | "secured, asset cover, text about the pledged assets"; two new fields |
| `docs/user/how-to/fetch-the-facts-of-one-isin.md` | names only Unsecured | a part "What stands behind the bond" with the tag, the remark and "More", and "Low asset cover" in the table of the signs, when this feature is built |

**New rows for FEAT-240 itself:** feature inventory, feature-component map, back-end coverage, CRUD matrix, build order, RTM, and `watchlist_edit_icon.html` with FE-D-17. Until the first three exist, the spec lint reports one error for this file: the code is not in the inventory.

### Risks

1. **Two values, one mistake.** A page that reads the website's column shows another coupon than the form. The view and a test that no page reads the column directly guard against it.
2. **A wrong own value stays for good** and hides a later correction of the website. The line "Website: …" is the only sign of it on the form; each page that shows an own value has to show it too.
3. **Calculated money.** An own coupon, face value or cycle changes the expected payouts. A typing mistake such as 83.4 for 8.34 is inside the limits.
4. **Form files:** #521 and the issues 523 and 525 change the same ones; building starts after they have landed.
5. **One website.** When India Bond Info is down for a new bond, Bond Central still says "Secured", and the remark is "Asset details not known." until the next Fetch.
6. **A high cover can calm too much.** It is what the company promised, not what a sale will bring. The window says "can be sold to pay you back", not "will".

## 12. Impact and launch

### Breaking-change test

| Condition | This feature |
|---|---|
| Removes or renames a field, endpoint or parameter | yes: `company` leaves the requests of `createBond` and `updateBond`; `ownValues` takes its place |
| Adds a required input | no — `ownValues` is optional, and `assetCover` stands only in answers |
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
| Version 4 | adds three empty columns to `bond_instrument` and three to `source_snapshot`, makes the view `v_bond_fact` again; no table is rebuilt. The next Fetch of a bond fills them |
| Existing rows | unchanged; no own values |
| Trigger B7 | target amount, planned quantity, broker, expected yield, note and own values can change while the entry has no Holding; with a Holding a filled one never changes, as today; ISIN link, saved time, goal and limit override stay as they are |
| Reversible, backup, rehearsal, lock time | as FEAT-237 §12 |

### Downstream impact

| Area | Impact | Decision |
|---|---|---|
| Tests to change | FEAT-009 TC-36, FEAT-012, FEAT-014, FEAT-015 and FEAT-017 widget tests that say read-only; the database test of B7 | do — in the feature branch |
| Criteria to rewrite | the list "Every place" in §11 | do — with the change request |
| Stored-data volume | at most 1,000 characters for each entry, and at most 1,000 for each secured bond | accept |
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
| User communication | one release-note line: "Tap the pencil to correct a fetched value. The website's value stays visible. The box Security says what stands behind the bond." |
| Support briefed | the Developer is the only support |
| Localised before launch | English only |
| Sunset plan | not applicable — stays |

## 13. Approval and version history

- **Outline approval:** PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2.
- **Approval of the whole spec:** pending; an audit comes first.
- **Readiness:** not ready — waits for the audit, the change request and FEAT-237.
- **Version history:**
  1. 0.6.1 · 2026-12-26 · AC-7 row c and TC-18 name the line under "Found"; three points about the cover tag are confirmed.
  2. 0.6.0 · 2026-12-26 · the locked cover tag and the risk sign "Low asset cover" (FE-D-27): 20 requirements, 20 cross-cutting criteria, 70 test cases; no point about the look is open any more.
  3. 0.5.1 · 2026-12-26 · the asset cover has the steps full, low and very low; how they look, and whether very low is a risk sign, is open.
  4. 0.5.0 · 2026-12-26 · the limits 75 and 100 percent of the asset cover (FE-D-27): 1 requirement, 1 cross-cutting criterion and 3 test cases more.
  5. 0.4.0 · 2026-12-26 · the box Security (FE-D-26, issue 535): 3 requirements, 4 cross-cutting criteria and 14 test cases more; the cover facts in contract and database version 4; proposals for the points that the board leaves open.
  6. 0.3.1 · 2026-12-26 · audit E37 (AGY): the key `rating` in `fact_sources`. Also: Save refuses a bond whose date that counts has passed (for FEAT-021), and the feature is in the inventory.
  7. 0.3.0 · 2026-12-26 · audit E35: the 26 grades of the engine as one list; the view `v_bond_fact` column by column; the keys of `own_values`; two edits in one millisecond; what the two boards do not show. Also the sign "Already ended" (FE-D-20). 15 requirements, 14 cross-cutting criteria, 48 test cases.
  8. 0.2.0 · 2026-12-26 · pass 2: 12 requirements, 8 criteria, 11 cross-cutting criteria, 27 edge cases, 37 test cases; the four questions answered; own values move from the bond to the entry (way C); new words for DBC-24, DBC-35, WL-F2 and the contract; Face Value with commas while typing.
  9. 0.1.0 · 2026-12-26 · first plan: header, §1 and §11.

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

Issue 525 was decided on 2026-12-26: two boxes with the weakest rating, and one line with the rating of every agency.
