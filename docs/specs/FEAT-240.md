# FEAT-240 Rating messages and Security box

| | |
|---|---|
| Feature | FEAT-240 Rating messages and Security box |
| Spec version | 0.15.2 |
| Status | In review |
| Template | 1.0.0 |
| User story | As the owner, I want to see at a glance what the agencies did with the rating and what stands behind the bond, so that I notice a danger before I buy. |
| Page and design | Watchlist · `design/frontend/stitch/confirmed/watchlist/` · E8 Buttons, W16 Security Window, W17 Rating Messages, W18 Rating History Window |
| Contract | `lookupIsin` GET /watch/lookup — `contracts/openapi.yaml` |
| Tables | `bond_instrument` R — `design/db/schema.sql` |
| Glossary terms | Fetch, ISIN, Data Source, Bond Instrument, Bond website, Mismatch |
| NFR | NFR-OBS-003, NFR-PERF-002, NFR-UX-001, NFR-UX-002, NFR-UX-003 |
| Security | SEC-01, SEC-03, SEC-09, SEC-12, SEC-15, SEC-18 |
| Interface | IR-001, IR-002 |
| Constraints | DC-001, DC-011, DC-014, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude, helper Builder 2); the PM checks every section before review |
| Outline approval | PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2 |
| Reviewer | pending |
| Content hash | 458361a042d9069633f662adebb9121ea2e3c61a753067ab5b582b0a613e0f5f |

## 1. Goal and non-goals

- **Problem:** The Add Bond form shows one rating and the word "Secured". It does not say that an agency lowered its rating, that agencies disagree, how much of the money the pledged assets cover, or that the bond has already ended. So the owner can buy a bond without seeing the danger.
- **Goal:** Under Rating the form names every valid rating, warns when an agency lowered one, warns early when an agency watches one, and opens the whole past in the window Rating history. The box Security says how much of the money the pledged assets cover. A bond that already ended is named at the top, and one without an end date reads "No end date".
- **Non-goals:**
  1. An own value beside a fetched fact, with its pencil — FEAT-242 Edit a fetched value. It was a part of this spec until version 0.11.0.
  2. Storing what the websites say about ratings, the watch included, and choosing the shown rating — FEAT-237 Fetch merge.
  3. Saving the bond, and refusing one that already ended — FEAT-021 Source Note + Save + chips.
  4. The Danger of a bond that the owner holds (DBC-29) — it comes with the first page of the Portfolio that shows it. Its rule stands in §11 "How the two questions are answered"; its cases are named under the test cases of §8.
  5. The asset cover from another website than India Bond Info — GoldenPi names one too ("1.1x Security Cover"), but it is a seller; no field of Bond Central holds one.
  6. Sending or sharing anything (DC-011).

## 2. Acceptance criteria

### Terms used in the criteria

- **Risk sign:** the signs of FEAT-009 XC-31: Unrated, BB+ or lower, Unsecured (high) and At maturity, rating not known (amber); and the new signs Already ended (high) and Low asset cover (high): a known asset cover below 75 percent.
- **Ended:** the maturity date is before today. **Today** is the date in India (UTC+5:30) by the clock of the phone, as for the next interest date.
- **Bought:** the bond has a Holding.
- **Bond A, the example:** ISIN INE000X01234, synthetic: Example Finance Limited, CARE AA-, coupon 9.50 percent, face value 1,00,000 rupees, monthly, secured, 19 Jan 2032.
- **Security:** the box that says whether the bond is secured: "Secured" or "Unsecured". Until now it was the tick "Secured bond".
- **Pledged assets:** things of value that the company set aside for the bond. If the company cannot pay, they can be sold to pay the owner back.
- **Asset cover:** how much the pledged assets are worth, as a percentage of the principal, or of principal and interest. **Principal:** the money the owner lends, without interest. **Steps of the asset cover:** green from 100 percent, orange from 75 to below 100 percent, red below 75 percent, and orange when it is not known.
- **Cover tag:** the small tag in the box Security with the step of the asset cover, for example "110% covered".
- **Cover facts:** the asset cover (percentage and what it covers) and the text of the website about the pledged assets. They come from one website together.
- **Remark:** the one line under the box Security.
- **Valid rating:** the present rating of an agency that no website calls withdrawn, suspended or discontinued (WL-C29). The newest day counts for each agency; on one day the lowest grade.
- **Shown rating:** the rating of the websites that stands in the boxes Rating and Rating Agency. It is the lowest valid rating of the last two years, with equal grades the newest, whichever website answered. A rating without a day counts as one of the last two years. Only when every valid rating is older, the lowest of those shows. FEAT-237 builds this rule; this feature takes it over.
- **Lowered:** an agency gave a lower grade than its own earlier one, by any step, or a website names the word "Downgrade", and no later higher rating of the same agency ended it. **Raised:** the same upwards. An agency is compared only with itself.
- **Rating watch:** an agency looks at its rating again and says in which direction it can go. Only the negative direction counts here.
- **Danger of a rating:** for a bond that is not bought the app asks two questions for each agency, against itself: (1) is its rating of today lower than its first one, (2) did its last change go down? One yes is enough.
- **First rating:** the oldest known rating of an agency, when its day is at most 90 days after the start date of the bond; a day before the start counts too. In every other case, also without a day or without a start date, it is the **First known** rating.
- **Month and year:** three letters and four digits, "Oct 2026", in every language setting of the phone; September is "Sep".
- **Extra support (CE):** the ending (CE) of a grade, credit enhancement: a guarantee or similar support of somebody else makes the rating higher than the one of the company alone.

### Functional requirements

Each requirement is one behaviour, numbered inside this spec.

| FR | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-240.FR-011 | Where a website says that a bond has no end date, the app shall show "No end date". | Must | issue 523, FE-D-18 | no | "—" would mean not known | Draft | test | XC-10 and AC-1 |
| FEAT-240.FR-015 | When the maturity date is before today, the app shall show the risk sign "Already ended" and directly under it a message with that date. | Must | FE-D-20; the Developer, 2026-12-26 | no | nobody can buy a bond that has ended | Draft | test | XC-14 and AC-1 |
| FEAT-240.FR-016 | When a Fetch has ended with "Found", the app shall show the box Security with "Secured" or "Unsecured" and one remark under it. | Must | FE-D-26; the Developer, 2026-12-26 (issue 535) | no | the owner sees at a glance what stands behind the bond | Draft | test | XC-15 and AC-2 |
| FEAT-240.FR-017 | When the owner taps More under the box Security, the app shall open a window that explains the pledged assets and shows the text of the website. | Must | FE-D-26; the Developer, 2026-12-26 (issue 535) | no | the form stays short and the detail is one tap away | Draft | test | XC-16 and AC-2 |
| FEAT-240.FR-018 | When India Bond Info answers, the engine shall read, check, store and send the cover facts of the bond. | Must | issue 535 | no | the remark shows only what a website said | Draft | test | XC-17 and AC-2 |
| FEAT-240.FR-019 | When the box Security shows "Secured" from a website, the app shall show the cover tag in it, in the colour of its step. | Must | FE-D-27; the Developer, 2026-12-26 | no | the owner sees at a glance how much of the money is covered | Draft | test | XC-19 and AC-2 |
| FEAT-240.FR-020 | When the asset cover is known and below 75 percent, the app shall show the risk sign "Low asset cover" under "Found". | Must | FE-D-27; the Developer, 2026-12-26 | no | a bond whose assets cover little is a danger before buying | Draft | test | XC-20 and AC-1 |
| FEAT-240.FR-021 | When the rating of an agency today is lower than its first one, or its last change went down, the app shall show it in a red box under Rating, for a bond that is not bought. | Must | FE-D-29, FE-D-28; the Developer, 2026-12-26 (issue 525) | no | the owner sees the past of the bond before buying it | Draft | test | XC-21 and AC-1 and AC-3 |
| FEAT-240.FR-022 | When an agency watches its valid rating with a negative direction, the app shall show an orange early warning. | Must | FE-D-28; the Developer, 2026-12-26 | no | the owner knows before the rating is lowered | Draft | test | XC-22 and AC-3 |
| FEAT-240.FR-023 | When two or more agencies have a valid rating, the app shall name the three newest of them with rating, month and year, and the number of the others. | Must | FE-D-30, FE-D-29; WL-C26 | no | the owner sees which rating came first, the form stays short, and the others are one tap away | Draft | test | XC-23 and AC-3 |
| FEAT-240.FR-024 | The app shall show at most one box for each kind of rating message, in the order red, watch, list of the ratings, green. | Must | FE-D-28 | no | the worst stands first, and the form stays short | Draft | test | XC-24 and AC-3 |
| FEAT-240.FR-025 | The engine shall work out lowered and raised for each agency from the stored rating sentences at each read. | Must | DBC-29; the Developer, 2026-12-26 | no | a repaired rule holds for old answers too | Draft | test | XC-25 and AC-3 |
| FEAT-240.FR-026 | When the owner taps More beside "Rating history", the app shall open a window with every known change of each agency, also Withdrawn. | Must | FE-D-29, FE-D-30; the Developer, 2026-12-26 | no | the form stays short and the whole past is one tap away | Draft | test | XC-28 and AC-3 |
| FEAT-240.FR-027 | The app shall call the oldest known rating "First rating" or "First known". | Should | FE-D-29; the Developer, 2026-12-26 | no | the app says "first" only when it is near the start of the bond | Draft | test | XC-27 and AC-3 |
| FEAT-240.FR-028 | When the rating in the Rating box ends with (CE), the app shall show the box "Extra support (CE)" under the other messages about the rating. | Must | FE-D-31; WL-C37 | no | the owner sees that the rating rests on the support of somebody else | Draft | test | XC-29 and AC-3 |

**Product requirements** (PRD and RTM 1.6.0): FR-011 and XC-10 WL-C7 · FR-015 and XC-14 WL-C24 · FR-016 to FR-019 WL-C10 · XC-15 to XC-17 WL-C10 · XC-19 WL-C10 · FR-020 and XC-20 WL-C24 · FR-021 and FR-024 and FR-025 WL-C31 · XC-21 WL-C31 and WL-C24 · XC-24 and XC-25 and XC-27 WL-C31 · FR-027 WL-C31 and WL-C36 · FR-022 and XC-22 WL-C35 · FR-023 and XC-23 WL-C26 · FR-026 and XC-28 WL-C36 and WL-C29 · FR-028 and XC-29 WL-C37 · XC-18 and XC-26 NFR-UX-001 and NFR-UX-003 and NFR-UX-006 · XC-30 SEC-15 · XC-31 SEC-03.

### Acceptance criteria

1. **FEAT-240.AC-1 Warnings** (FR-011, FR-015, FR-020, FR-021) — Given a bond of a row below, when the form shows it after "Found", then (1) the sign of that row shows in red, (2) the line that counts the risk signs counts it once, and (3) a bond without an end date reads "No end date" and gets no sign for it. Data: R E-bond_instrument.is_secured, R E-bond_instrument.maturity_on, R instrument_rating.grade (new); FEAT-009 XC-31.
2. **FEAT-240.AC-2 What stands behind the bond** (FR-016, FR-017, FR-018, FR-019) — Given a secured bond whose assets cover 110 percent of principal, with the text of the website, when the form shows it and the owner taps More and then Close, then (1) the box Security reads "Secured" with the green tag "110% covered", (2) under it stands "Assets cover 110% of principal.", (3) the window shows the text of the website, and (4) the form is unchanged after Close. Data: R E-bond_instrument.is_secured, R bond_instrument.cover_percent (new), R bond_instrument.cover_description (new).
3. **FEAT-240.AC-3 What the agencies did** (FR-021 to FR-028) — Given the bond of XC-24, when the form shows it and the owner taps More beside "Rating history" and then Close, then (1) under Rating stand red, early warning, list of the ratings and green, in this order, (2) the window names every known change of each agency with month and year, and (3) the form is unchanged after Close. Data: R instrument_rating.grade (new), R instrument_rating.rating_agency (new).

The rows of AC-1. The rows a to l, n and p speak of an own value and stand in FEAT-242.

| Row | Website | Shown |
|---|---|---|
| m | Secured, assets cover 60 percent | the red sign "Low asset cover" |
| o | CARE lowered it from AA to AA-; ICRA A+ is the shown rating | the red sign "Rating lowered" and the red box of CARE; the two boxes are not red |

The rows of XC-15. Rows 1, 2, 3, 6, 15 and 16 stand on the two locked boards (FE-D-26, FE-D-27), rows 4, 8 and 17 are rulings of the Developer sent by the main terminal; the others are a proposal (§9). The remark is grey where no colour is named. The rows 10 to 12 speak of an own value and stand in FEAT-242.

| Row | What is known | Box | Tag | Remark | More |
|---|---|---|---|---|---|
| 1 | Secured, 110 percent of principal | Secured | green "110% covered" | "Assets cover 110% of principal." | yes |
| 2 | Secured, 100 percent of principal and interest | Secured | green "100% covered" | "Assets cover 100% of principal and interest." | yes |
| 3 | Secured, no cover fact | Secured | orange "Cover not known" | "Asset details not known." | no |
| 4 | Secured, only the text | Secured | orange "Cover not known" | "Asset cover not known." | yes, with the text |
| 5 | Secured, the asset cover without a text | Secured | as its step | as its asset cover | yes, without the part "Text of the website:" |
| 6 | Unsecured, also with cover facts in the answer | Unsecured, red with the sign | none | "No assets protect your money." in red | no |
| 7 | one website says Secured with cover facts, another one Unsecured | as row 6 | none | as row 6 | no |
| 8 | a government bond that a website calls Unsecured | as row 6 | none | as row 6 | no |
| 9 | nobody knows whether it is secured | "—" | none | none | no |
| 13 | a bond of row 1 that already ended, or that pays no interest or only at maturity | Secured | as row 1 | as row 1; its other signs stay | yes |
| 14 | Secured, 99.999 percent of principal | Secured | orange "99.99% covered" | "Assets cover 99.99% of principal.": rounded down, never up | yes |
| 15 | Secured, 80 percent of principal, or of principal and interest | Secured | orange "80% covered" | "Assets cover 80% of principal." or "Assets cover 80% of principal and interest." | yes |
| 16 | Secured, 60 percent of principal, or of principal and interest | Secured | red "60% covered" | "Assets cover 60% of principal." or "Assets cover 60% of principal and interest." | yes |
| 17 | a government bond that a website calls Secured | Secured | as its cover facts, like every bond | as its cover facts | as its cover facts |

The rows of XC-21. Today is 26 Dec 2026, the bond started on 1 Oct 2019 when the row names no other day. Rows 1 to 6 are the locked board, row 11 has its words from the order of FE-D-29; the words of rows 8 to 10 and 12 are a proposal (§9). "/" starts a new row of the box.

| Row | What the agencies did | Box |
|---|---|---|
| 1 | CARE AA+ Oct 2019, AA Oct 2020, AA- Mar 2022, AA Jan 2026 | red: "Danger: CARE below first rating" / "AA- to AA in Jan 2026" / "First rating: AA+ in Oct 2019" |
| 2 | CARE AA+ Oct 2019, AA Oct 2020, AA- Oct 2026 | red: "Danger: CARE lowered it" / "AA to AA- in Oct 2026" / "First rating: AA+ in Oct 2019" |
| 3 | CARE AA Oct 2019, AA+ Oct 2020, AA Oct 2026 | red: "Danger: CARE lowered it" / "AA+ to AA in Oct 2026" / "First rating: AA in Oct 2019" |
| 4 | CARE AA Oct 2019, AA- Oct 2020, AA Jan 2026 | green: "CARE raised it" / "AA- to AA in Jan 2026" / "First rating: AA in Oct 2019" |
| 5 | CARE AA Oct 2019, AA- Oct 2020, AA Mar 2023, AA+ Jan 2026 | green: "CARE raised it" / "AA to AA+ in Jan 2026" / "First rating: AA in Oct 2019" |
| 6 | CARE AA Oct 2019, AA- Oct 2020, AA Feb 2023, AA- Oct 2026 | red: "Danger: CARE lowered it" / "AA to AA- in Oct 2026" / "First rating: AA in Oct 2019" |
| 7 | row 2, the bond started on 1 Jan 2019, or its start date is not known | as row 2, with "First known: AA+ in Oct 2019" |
| 8 | row 1, the bond started on 1 Jan 2019 | "Danger: CARE below first known rating" / "AA- to AA in Jan 2026" / "First known: AA+ in Oct 2019" |
| 9 | CARE AA, then AA-, no website names a day | "Danger: CARE lowered it" / "AA to AA-, date not known" / "First known: AA, date not known" |
| 10 | only the word "Downgrade" is known, CARE A, Oct 2018 | "Danger: CARE lowered it to A" / "In Oct 2018"; no row of the first rating, because nothing older is known |
| 11 | row 2, and ICRA AA+ Oct 2019, AA- Mar 2022, AA Jan 2026 | "Danger: 2 agencies lowered it" / "CARE: AA to AA- in Oct 2026" / "ICRA: below AA+ of Oct 2019" |
| 12 | row 1, and ICRA as in row 11 | "Danger: 2 agencies below first rating" / "CARE: below AA+ of Oct 2019" / "ICRA: below AA+ of Oct 2019" |
| 13 | an agency without a name in the list of the contract | its name as the website wrote it, for example "Infomerics"; without any name "Another agency" |
| 14 | CARE AA Oct 2019, AA Oct 2022, AA Oct 2025 | no red and no green box: it never changed |
| 15 | row 2, then CARE withdraws its rating | as row 2; the rating leaves the Rating boxes and the list of the agencies; the window has the row Withdrawn |

### Cross-cutting criteria (security, accessibility, privacy, audit, performance)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-240.XC-10 | no end date (issue 523) | Given a website says that the bond has no end date, when the form shows the bond, then (1) Maturity Date reads "No end date", (2) "—" stands only when nobody knows a date, and (3) no next interest date is worked out from a year such as 2099 of a perpetual bond. |
| FEAT-240.XC-14 | a bond that already ended (FE-D-20) — the TalkBack part of (3) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given bond A with the maturity date 14 Mar 2024, when the form shows it after "Found", then (1) the line under "Found" reads "1 risk sign: Already ended" in red, with other signs it names "Already ended" first, (2) directly under that line, above "A. IDENTITY", stands "This bond already ended on 14 Mar 2024. You cannot buy it any more.", (3) neither of them can be closed, and TalkBack reads them once after "Found", (4) the Maturity Date box is red, (5) a bond that ends today, or has no end date, or whose date nobody knows shows none of it, (6) today changes at 00:00 in India, whatever time zone the phone has, also while the form is open, and (7) it is the same for every bond, whoever issues it. |
| FEAT-240.XC-15 | the box Security (FE-D-26) | Given a bond of a row of the table "The rows of XC-15", when the form shows it, then (1) the box has the label "Security" and the value of the row, (2) in it stands the tag of the row and under it exactly the remark of the row, (3) "More" stands beside the remark only where the row says so, and (4) neither a tick nor the old text "Backed by assets of the issuer, which are used first to repay these bondholders." is left. |
| FEAT-240.XC-16 | the window "How is it secured?" (FE-D-26) | Given a bond with "More", when the owner taps it, then (1) the window has the title "How is it secured?" and the text "The company pledged assets for this bond. If it cannot pay, these assets can be sold to pay you back.", (2) below it stands "Text of the website:" with the stored text, word for word, and neither of the two when no text is known, (3) a long text scrolls inside the window while title and Close stay in view, (4) Close, Android Back and a tap beside the window close it and change nothing, (5) it opens within 100 ms without a call to the engine or a website, and (6) a web address in the text is plain text and opens nothing. |
| FEAT-240.XC-17 | SEC-09, SEC-18: reading and keeping the cover facts | Given an answer of India Bond Info, when the engine reads it, then (1) the percentage, what it covers and the text go through the rules of "The cover facts" in §11, (2) a cover fact outside its rule counts as not sent, one log line names the field and the rule but not the value, and every other fact of the answer stays, (3) the bond has no cover facts when the result is Unsecured or not known, also when a website sent them, (4) a Fetch without cover facts keeps the stored ones, and the line for old data then names "Security", and (5) the three operations of §11 send them in `assetCover`, or null when nothing is known. |
| FEAT-240.XC-18 | accessibility of Security and its window — (1) to (4) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given TalkBack is on, or letters at 200 percent and a width of 320 dp, when the owner uses the box and the window, then (1) the box reads "Security, Secured, 110% covered", with the words of its tag, and the remark is read after it, (2) the button reads "More. How is it secured?", (3) an open window reads its title first and keeps the focus inside, (4) after closing the focus is on "More", (5) the tag goes under the word "Secured", never over it, and "More" goes under the remark when they do not fit in one line, and nothing is cut, (6) "More" and Close are at least 48 dp high and wide, and (7) Unsecured differs by its sign and words, not by red alone. |
| FEAT-240.XC-19 | the cover tag (FE-D-27) | Given a bond that a website calls Secured, whoever issues it, when the form shows it, then (1) from 100 percent the tag is green, (2) from 75 to below 100 percent it is orange, 75 itself included, (3) below 75 percent it is red, (4) without a known percentage it is orange and reads "Cover not known", (5) with a percentage it reads that number and "covered", the same for principal and for principal and interest, and the remark stays grey, (6) the stored percentage is compared, before it is rounded for the screen, (7) the shown number never contradicts the colour and is the same in tag and remark: 99.6 is orange and reads 99.6%, 74.9 is red and reads 74.9%, and (8) the words of the tag have a contrast of at least 4.5:1. |
| FEAT-240.XC-20 | the risk sign "Low asset cover" (FE-D-27, WL-C24) — (5) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given a Fetch ended with "Found", when the form shows a bond with a known asset cover below 75 percent, then (1) the line under "Found" reads "1 risk sign: Low asset cover" in red, (2) with other signs it is counted once and stands where "Unsecured" would stand, (3) an orange tag, "Cover not known" included, gives no sign, (4) it is the same for every bond, whoever issues it, and (5) TalkBack reads it with the other signs. |
| FEAT-240.XC-21 | the red box of a rating (FE-D-29, FE-D-28) | Given the state reads "Found" and the bond is of a row of "The rows of XC-21", when the form shows it, then (1) under Rating stands exactly the box of the row, a red one with the warning sign, (2) with two or more agencies each has one row, the newest change first, on one day the lowest rating first, (3) the boxes Rating and Rating Agency are red when the agency of the shown rating is in the red box, (4) when only another agency is in it, the red box shows and the two boxes stay as they are, (5) no limit of age is used, (6) the line of the risk signs under "Found" counts it once, in red, as "Rating lowered", directly after "Already ended", also when the rating is only below the first one and when two agencies are in the box; beside a rating of BB+ or lower both signs count (FE-D-32), and (7) the box is never shortened, also with 12 agencies. |
| FEAT-240.XC-22 | the early warning (FE-D-28) | Given the state reads "Found", when an agency watches its valid rating with a negative direction, then (1) one orange box reads `CARE watches this rating, it may be lowered`, with the i sign, (2) the boxes Rating and Rating Agency do not turn red by it and the word Danger does not stand in it, (3) a positive or developing watch, "Under Watch" without a direction, "No Watch" and an answer without a word about it show nothing, (4) only the watch beside the valid grade of that agency counts, the newest day first and on one day the negative one, (5) with two or more agencies the one orange box has a row with these words for each, in the order of the list of the ratings, and (6) it is no risk sign. |
| FEAT-240.XC-23 | the list of all ratings (FE-D-30, FE-D-29, WL-C26) | Given two or more agencies have a valid rating, when the form shows the bond, then (1) one box has a row for each of the three agencies that stand first, with its name, its latest rating, the month and year of it and the word "Latest" (FE-D-47), (2) the order is: the newest day first, on one day the lowest rating, then the name, (3) a rating without a day reads "Date not known" and stands last, (4) the box is orange with the i sign and "Agencies differ" when two ratings differ, else grey with "All ratings", (5) AA and AA(CE) are equal, (6) a rating older than two years does not make the box orange, (7) with four or more a last row reads "and 1 more agency" or "and 2 more agencies", and all of them are in the window of XC-28, (8) when the lowest valid rating of all is lower than the shown rating and not in the three rows, it gets a fourth row, the newest one when two are equal, and the last row counts the rest or is missing when nobody is left, (9) a withdrawn rating is not named, (10) with one agency there is no such box, and (11) the Rating box still shows the shown rating, wherever it stands in the list. |
| FEAT-240.XC-24 | order and number of the boxes (FE-D-28, FE-D-29) | Given a bond with CARE and ICRA of row 11 of XC-21, which CARE watches with a negative direction, and CRISIL AA Oct 2019, AA+ Jun 2025, when the form shows it, then (1) there are exactly four boxes under Rating: red, orange watch, orange list of the ratings, green, and under them the row "Rating history", (2) the green one reads "CRISIL raised it" / "AA to AA+ in Jun 2025" / "First rating: AA in Oct 2019", with the tick, (3) a kind without content leaves no gap, (4) an agency in the red box is never in the green one, and (5) two raises stand as "2 agencies raised it" with a row for each, "CRISIL: AA to AA+ in Jun 2025", without a limit of age. |
| FEAT-240.XC-25 | working out the answer to the two questions (FE-D-29, DBC-29) | Given the stored rating sentences of a bond, when the engine answers, then (1) each case of "How the two questions are answered" in §11 gives the result written there, (2) the same sentences in another order give the same result, (3) nothing of the result is stored, (4) a second Fetch with the same answers changes nothing in it, (5) without any sentence the answer is empty and no error, and (6) one lookup of a bond with 200 sentences takes at most 20 ms more than without this work on the emulator. |
| FEAT-240.XC-26 | accessibility of the rating messages — the spoken words in (1), (6) and (7) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given TalkBack is on, or letters at 200 percent and a width of 320 dp, when the form shows the four boxes of XC-24, the list with 6 agencies ("and 3 more agencies") or the window of XC-28, then (1) the boxes are read in their order after Rating Agency, each as one text, "AA-" as "AA minus", "AA+" as "AA plus" and "Oct 2026" as "October 2026", (2) the red one starts "Danger", (3) every row wraps, nothing is cut and nothing lies over another box, (4) an agency, its rating and its date stay together: when they do not fit side by side, the date goes under them, (5) red, orange, grey and green, and Lowered, Raised and Withdrawn, also differ by sign or word, (6) "–" at Withdrawn is read as "no rating", and text has a contrast of at least 4.5:1, and (7) More and Close have a touch target of at least 48 dp; More is read as "More about the rating history". |
| FEAT-240.XC-27 | First rating or First known (FE-D-29) | Given the oldest known rating of an agency, when the form or the window names it, then (1) it is "First rating" when its day is at most 90 days after the start date of the bond, or before it, (2) it is "First known" when the day is later, when it has no day, or when the start date is not known, (3) form and window use the same word for the same rating, (4) question (1) uses it in both cases, and (5) the word "New" and the field creditRatingDate of a website prove nothing. |
| FEAT-240.XC-28 | the window Rating history (FE-D-29, FE-D-30) | Given at least one rating with a day or without one is known, when the owner taps More beside "Rating history", then (1) a window with the title "Rating history" opens, with the agencies in the order of the list of the ratings, and those without a valid rating after them, by their newest day, a thin line between two agencies, (2) each has a row for every known change with the name of the agency, rating, month and year, the same columns as the list (FE-D-47), and "Lowered" with ▼ in red, "Raised" with ▲ in green, "Withdrawn" with ✕ in the orange #8C5409 and "–" in place of the rating, or "First rating" or "First known" in grey, (3) the newest stands first and a change without a day last, as "Date not known", (4) the latest day of a valid rating stands first as "Latest" in grey, but only once: a day that is also Lowered, Raised or Rated again keeps that word, and a single day reads only "Latest"; a rating that was only said again between them gets no row; the same rating after a withdrawal gets one, "Rated again" in grey, and a lower or higher one reads Lowered or Raised, (5) a long history scrolls while title and Close stay, (6) Close and Back lead to the form, which is unchanged, (7) no website is asked, (8) nothing in it can be changed, copied or shared, and (9) without any known rating the row "Rating history" does not show. |
| FEAT-240.XC-29 | extra support, a rating with (CE) (FE-D-31, WL-C37) — the spoken words in (8) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given the Rating box shows a grade, when the form shows the bond, then (1) with the ending (CE) a box in the app colour, #28595B on #E1EFEF, reads "+ Extra support (CE)" / "A guarantee or similar support makes this rating higher.", (2) without it, with (SO), and at D(CE), where the bond did not pay, there is no such box (FE-D-32), (3) it stands after red, watch, list of the ratings and green, and before the row "Rating history", (4) it is no risk sign, has no word Danger, and the red box stays as it is, (5) the grade in the box decides; a (CE) of another agency in the list opens no box, (6) every grade in the boxes, the list and the window shows with its ending, (7) the ending does not count when two grades are compared, so AA and then AA(CE) is no change, and (8) TalkBack reads the box as one text after the green one, "(CE)" as "C E", and at 200 percent letters on 320 dp nothing is cut. |
| FEAT-240.XC-30 | SEC-01, SEC-15 | Given a request for the facts of a bond without the nonce of this start, when it reaches the engine, then (1) the answer is 401, and (2) it holds neither an asset cover nor a rating, and no website is asked. |
| FEAT-240.XC-31 | SEC-03, SEC-12 | Given Hide amounts is on or off, when the form shows the bond, then (1) asset cover, ratings and the date of the end stay readable, because they are public facts of the bond and no money of the owner, and (2) the preview in the recent-apps view stays hidden on Android 13 and newer (FEAT-009 XC-2). |

### Criteria that do not apply

- **Copy and localisation:** English only; the exact words stand in the criteria.
- **Defaults:** without a fact the box reads "—" or "Not known".
- **Lists:** the order of the agencies stands in XC-23 and XC-28; no paging.
- **Notifications:** none; Alerts go on with the ratings of each agency.
- **Destructive actions:** none.
- **Event-driven system behaviour:** written in EARS as the requirements above.

## 3. Edge cases

Each scene is testable; its mark is **Blocker**, **Accepted risk** (with its owner) or **Not applicable** (with the reason).

| # | Kind | Scene | Expected | Mark |
|---|---|---|---|---|
| 1 | Empty | No website names a rating, a cover or a date. | "Not known", "—" and "—"; no message under Rating, no row "Rating history" and no tag. | Blocker |
| 2 | Duplicate | Two websites say the same rating of one agency; the same Fetch is made twice. | One row for that agency; no new change in the history. | Blocker |
| 3 | Permission | — | No permission of Android is used. | Not applicable — no permission |
| 4 | Outside-call failure | India Bond Info is down for a bond with a stored cover. | The stored cover stays, and the line for old data names "Security" (XC-17). | Blocker |
| 5 | Concurrency | The window is open while a new answer arrives. | One Fetch runs at a time and starts only on the form, so the window keeps its content. | Not applicable — no Fetch can start behind a window |
| 6 | Boundary values | An asset cover of 74.99, 74.9999, 75, 99.99, 99.9999 and 100 percent. An asset cover of 9.9999, 10, 1,000 and 1,000.0001 percent; a website text of 1,000 and 1,001 characters. | The covers read 74.99% and 74.99% (red), 75%, 99.99% and 99.99% (orange), and 100% (green). 9.9999 and 1,000.0001 count as not known; the longer text is cut as §11 says. | Blocker |
| 7 | Malformed data | A website sends the asset cover "abc", -5, 0, 1.1, or "Interest" as what it covers. | Each of the five counts as not known; the text and the other facts stay. | Blocker |
| 8 | Timing and interruption | Android ends the app while a window is open. | The form starts empty, as today; nothing half-stored exists. | Blocker |
| 9 | Special characters | A website text all in capitals with typing errors, with `<b>` and `&amp;`, a control character and a web address. | It keeps its capitals and errors; marks and control characters are gone, `&amp;` reads "&", the address is plain text. | Blocker |
| 10 | Three kinds of empty | The website sent no cover, an empty one, or the word "N.A.". | All three: not known. | Blocker |
| 11 | Time | A bond that ended yesterday, ends today, or ends tomorrow; midnight in India with the form open. | Yesterday gives the sign "Already ended" and its message; today and tomorrow give nothing until 00:00 in India (XC-14). | Blocker |
| 12 | Must-not rules | — | The app must not guess a cover or a rating, must not hide a lowering, must not store lowered, raised or Danger, must not make a call from a window. Each one has a case in §8. | Blocker |
| 13 | Blockers versus accepted risks | A website names a wrong rating or cover. | The form shows it with the name of the agency. | Accepted risk — owner: the Developer; the app never corrects a website, and FEAT-242 lets the owner put an own value beside it |
| 14 | State check | Each of: before a Fetch, "Checking", "Found", "Not Found", "Offline", "No answer", "App error", waiting time. | Messages, tag and "More" show only with the facts of a bond that was found. | Blocker |
| 15 | Network loss mid-action | The line is cut while a window is open. | Nothing changes: the window needs no line. | Blocker |
| 16 | Scale limits | 6 agencies rate the bond; 20 agencies; 100 changes. | Three rows and "and 3 more agencies"; the window scrolls to the last change. | Blocker |
| 17 | Role change mid-session | — | One owner, one role. | Not applicable — one role |
| 18 | Partial success | The text of the cover comes, its percentage is wrong. | "Asset cover not known." with "More" (row 4 of XC-15). | Blocker |
| 19 | Combined conditions | A bond that ended, is Unsecured, Unrated and pays at maturity. | Every sign once in the line, "Already ended" first. | Blocker |
| 20 | Error copy | — | This feature brings no error text; the texts of a failed Fetch are those of FEAT-009. | Not applicable — no error of its own |
| 21 | Offline and sync conflict | The phone is offline and the bond was found before. | "Offline" as FEAT-009 says; nothing is mixed. | Blocker |
| 22 | App lifecycle | The app goes to the background with a window open and comes back. | The window is still open; on a restart by Android the form starts empty. | Blocker |
| 23 | Rate limit reached | The Fetch must wait 30 s. | The shown messages stay; "More" works. | Blocker |
| 24 | Edit conflict | — | Nothing is edited here. | Not applicable — read only |
| 25 | Other user's data | — | One owner on one phone. | Not applicable — one owner |
| 26 | Deep link into the feature | — | No link opens the form. | Not applicable — no deep links |
| 27 | Old app version | An app without this feature opens the database of version 3. | It refuses the newer file, as planned in FEAT-237. | Accepted risk — owner: the Developer; Android installs no older version over a newer one |

### Scenes of the rating messages

| Scene | What happens | Expected | Mark |
|---|---|---|---|
| Six agencies on a small phone | Six agencies with four different ratings, 320 dp, letters at 200 percent. | Three rows and "and 3 more agencies"; nothing is cut. | Blocker |
| Around the 90 days | The bond started on 1 Oct 2019; the oldest rating is of 1 Sep 2019, 30 Dec 2019 (day 90) and 31 Dec 2019 (day 91). | "First rating" twice, then "First known". | Blocker |
| A long history | One agency with 40 changes, five more with 3 each. | The window scrolls; title and Close stay; no change is left out. | Blocker |
| An old lowest rating | CARE A+ of 2023; ICRA, CRISIL, Acuité and Infomerics have AA of this year. | The Rating box shows AA; the list has three newer rows, then CARE A+ in a fourth one, then "and 1 more agency". | Blocker |
| Rated again | CRISIL AA Oct 2019, withdrawn Nov 2025, AA Mar 2026. | On the form CRISIL AA Mar 2026; in the window "Rated again", "Withdrawn", "First rating"; no red and no green box. | Blocker |
| Support is new | CARE AA Oct 2024, AA(CE) Mar 2026. | The box shows AA(CE) and "Extra support (CE)"; no red and no green box; the window has one row, AA Oct 2024. | Blocker |
| Two spellings on one day | NSE says CARE AA, BSE says CARE AA(CE), both of 1 Mar 2026. | AA(CE) and the box of the support: with the same agency, grade and day the spelling with its ending wins. | Blocker |
| The last change has no day | CARE AA Oct 2019, then AA- without a day. | The red box says "AA to AA-, date not known"; in the window this row stands last, under the first rating. | Accepted risk — owner: the Developer; the order was decided with FE-D-29 |
| A late website | A website tells an old lowering only after the agency had raised the rating, or names it with a day after the purchase. | A false red box can show until that website is renewed. | Accepted risk — owner: the Developer; hiding a true lowering is worse |
| The first word without a day | One website names AA with a day; another one names A+ without a day, never seen before. | A red box shows, although both can be right about different days. | Accepted risk — owner: the Developer; same reason |
| A day in the future | A website names a day after today for a rating. | It counts as no day: "Date not known". | Blocker |
| No valid rating is left | The only agency lowered the rating and then withdrew it. | "Not known" in both boxes, not red; the red box stays; the window has the row Withdrawn. | Blocker |

## 4. Business rules and dependencies

### Business rules

The rules live once in `design/db/coverage/business-rules.json` and `docs/planning/db_claude_core_rules_psrs_20261209.json`; the owner of all is the Developer. The new words of DBC-29 and DBC-32 stand there.

| Rule | Statement | Where this feature meets it |
|---|---|---|
| DBC-32, new words | A bond keeps its facts and ratings while it is on the Watchlist or in the Portfolio; one that was only looked up goes after 24 hours. | the first rating and the history can start later after a new Fetch (§11) |
| DBC-29, new words | Danger, reason Rating lowered, follows each agency from the purchase on; for a bond that is not bought the two questions of WL-C31 count. | AC-1 row o, XC-21, XC-25 |
| WL-C26, WL-C31, WL-C35, WL-C36, WL-C37 | The list of the ratings; the two questions and the order of the boxes; the early warning; the window Rating history; extra support (CE). | XC-21 to XC-24, XC-27 to XC-29 |
| DBC-28 (B10): never invents a fact | The remark says only what the website said; nothing is worked out or guessed. | XC-15, XC-17 |

### Dependencies

| Operation | Features that use it |
|---|---|
| `lookupIsin` | FEAT-009, FEAT-010, FEAT-012, FEAT-199, FEAT-240, FEAT-242, FEAT-249 |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `bond_instrument` R | `applyLookup`, `createBond`, `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getPayments`, `getSyncState`, `getWatchDetail`, `getWatchMonths`, `markChangesSeen`, `moveBond`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `setWatchSort`, `triggerSync`, `updateBond` |

| depends on → | FEAT-009 | FEAT-020 | FEAT-021 | FEAT-200 | FEAT-237 | FEAT-240 | FEAT-241 | FEAT-242 | FEAT-243 | FEAT-245 | FEAT-246 | FEAT-247 | FEAT-248 | FEAT-249 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FEAT-009 | — |  |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-020 |  | — |  |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-021 |  |  | — |  |  |  |  |  |  |  |  |  |  |  |
| FEAT-200 | ● |  |  | — |  |  |  |  |  |  |  |  |  |  |
| FEAT-237 |  |  |  |  | — |  |  |  |  |  |  |  |  |  |
| FEAT-240 | ● |  |  |  | ● | — |  |  |  |  |  |  |  |  |
| FEAT-241 | ● |  |  |  |  |  | — |  |  |  |  |  |  |  |
| FEAT-242 | ● | ● |  |  | ● | ● |  | — |  |  |  |  |  |  |
| FEAT-243 |  |  | ● |  |  | ● |  | ● | — |  |  |  |  |  |
| FEAT-245 |  |  |  |  |  |  |  |  |  | — |  | ● |  | ● |
| FEAT-246 |  |  | ● |  |  |  |  | ● |  |  | — |  |  |  |
| FEAT-247 |  |  |  |  |  |  |  | ● |  |  |  | — |  |  |
| FEAT-248 | ● |  |  |  |  |  |  |  |  |  |  |  | — |  |
| FEAT-249 | ● |  |  |  |  | ● |  |  |  |  |  |  |  | — |

What crosses each link, and whether this feature's change crosses it:

- **FEAT-237 Fetch merge:** gives the values of the websites, the check of their limits, the line for old data, the stored rating sentences and database version 3. It is built first. This feature adds the cover facts to its merge and six columns to database version 3, which is not released yet. Crossed.
- **Issue 525:** the messages under Rating are part of this feature since FE-D-28 and FE-D-29. FEAT-009 built the line "Agencies differ" (its XC-41); this feature changes its order, its limit of 6 and the ratings that it leaves out. The choice of the shown rating is built by FEAT-237 (its audit E48); this feature takes it over and tests that the form shows it. Crossed.
- **FEAT-242 Edit a fetched value:** puts the pencil and an own value beside the facts of this feature. It comes after it and with Save (FEAT-021).
- **FEAT-021 Source Note + Save + chips:** refuses a bond that already ended and shows the red message of FR-015.
- **FEAT-034, FEAT-036 Remove:** when it was the last entry of the bond, Remove also deletes the bond with its facts and ratings (DBC-32).

## 5. Paths

### Happy path

The owner looks a bond up and sees what the agencies did and what stands behind it.

- **Starting state:** the form shows the bond of XC-24 after "Found"; its assets cover 110 percent of principal.
- **Steps:**
  1. The owner reads the line of the risk signs and the red box under Rating.
  2. The owner taps More beside "Rating history".
  3. The window shows every known change, the newest first. The owner taps Close.
  4. The owner taps More under the box Security.
  5. The window shows what pledged assets are and the text of the website. The owner taps Close.
- **Finished when:** the form shows again, unchanged, and the owner has seen every rating and the text of the website.

### Alternate routes (still a successful outcome)

| Route | What decides it | Steps | End state |
|---|---|---|---|
| A1 No danger | no agency lowered its rating | the form shows the list, a green box, or none | the form |
| A2 No known rating | no website names one | no message and no row "Rating history" | the form |
| A3 Unsecured | a website says so | the red remark, without "More" | the form |
| A4 Already ended | the maturity date is before today | the red message at the top | the form |
| A5 Another way to close | Android Back, or a tap beside the window | the window closes | the form, unchanged |

### Error path for every step

| Step | Failure | What decides it | What the owner sees | What the owner can do |
|---|---|---|---|---|
| 1 | the Fetch did not end with "Found" | the state of the lookup | the state and its text of FEAT-009; no message under Rating | fetch again |
| 2 | no rating is known | the answer | no row "Rating history" | nothing is needed |
| 3 | the history is longer than the screen | the number of changes | the list scrolls; title and Close stay | scroll |
| 4 | no text and no cover are known | the answer | "Asset details not known." without "More" | nothing is needed |
| 5 | the text is longer than the screen | its length | the text scrolls; title and Close stay | scroll |

### Failures the app handles

| Operation | Code | What the app does |
|---|---|---|
| `lookupIsin` | all | as FEAT-009; no message, no tag and no window without facts |

### Screen states

| State | Shown |
|---|---|
| Idle | the form before a Fetch, without messages |
| Loading | "Checking", as FEAT-009 |
| Empty | "—" or "Not known"; no message |
| Error | the texts of FEAT-009 |
| Partial | what is known; "Cover not known", "Date not known" |
| Success | the messages, the tag and the two rows with "More" |
| Conflict | not applicable — read only |
| Offline | the texts of FEAT-009; an open window stays |

### Flow diagram

```mermaid
stateDiagram-v2
    [*] --> Form: Fetch ended with Found
    Form --> History: More beside Rating history
    History --> Form: Close, Back or a tap beside it
    Form --> Security: More under Security
    Security --> Form: Close, Back or a tap beside it
    Form --> Form: same ISIN fetched again
    Form --> [*]: another ISIN, or the cross
```

## 6. Flow edges

| Edge | Answer |
|---|---|
| Abandonment and return | The owner leaves the form: the facts stay as FEAT-009 says. |
| Prerequisites | A Fetch has ended with "Found". |
| Multi-actor steps | none — only the owner. |
| Timing and expiry | "Already ended" comes at 00:00 in India, also while the form is open. |
| Reversal | none — nothing is changed. |
| Cross-device continuation | Not supported: one phone. |
| End states | The form with the messages · the form without them, because nothing is known. |

## 7. Roles and data

### Roles

- **Permission-based view:** one role, the owner.
- **New versus returning owner:** the same; a bond stored before this feature gets its cover with the next Fetch.

### Data collected and where it lives

| Input | Field | Rules | Where it lives |
|---|---|---|---|
| none — the owner enters nothing here | — | — | — |

### Data per criterion

| Criterion | Data (element, action, rule) |
|---|---|
| AC-1 | R E-bond_instrument.is_secured, R E-bond_instrument.maturity_on, R instrument_rating.grade (new); FEAT-009 XC-31. |
| AC-2 | R E-bond_instrument.is_secured, R bond_instrument.cover_percent (new), R bond_instrument.cover_description (new). |
| AC-3 | R instrument_rating.grade (new), R instrument_rating.rating_agency (new). |

### New data elements

| Element | Meaning | Type and limits | Required | Owner and class |
|---|---|---|---|---|
| `bond_instrument.cover_percent`, `source_snapshot.cover_percent` | the asset cover in percent | whole number in ten-thousandths of a percent, 100,000 to 10,000,000 (10 to 1,000 percent); only together with `cover_kind`; empty = not known | no | the Developer; public fact of a website |
| `bond_instrument.cover_kind`, `source_snapshot.cover_kind` | what the asset cover refers to | `principal` or `principalAndInterest` | no | the same |
| `bond_instrument.cover_description`, `source_snapshot.cover_description` | the text of the website about the pledged assets | 1 to 1,000 characters | no | the same |

### History and deletion

A changed percentage and a changed `cover_kind` write a row in `instrument_change`. The cover, the ratings and their history go with the bond (DBC-32). Lowered, raised and Danger are never stored.

### Error paths, their tests and safe answers

Each row of the §5 error table has a case in §8 or in FEAT-009. A log line names the field and the rule, never the value.

## 8. Test cases

Every case verifies one criterion. Common to all unless a row says otherwise: **owner** the Developer; **test data** the synthetic bond A, never a real entry; **setup** the form with a stand-in for the engine, or an empty database of version 3; **after** the folder is deleted. Automated cases live in `apps/frontend/test/features/watchlist/feat240_*_test.dart` and `apps/backend/tests/test_feat240_*.py` and carry their IDs in their names. Each case is written before its code and fails first.

### Test cases

| TC | Criterion | Kind | Given | Steps | Then | Level | Tags | Priority |
|---|---|---|---|---|---|---|---|---|
| FEAT-240.TC-35 | XC-10 | positive | a perpetual bond of the saved answers with the year 2099 | 1. Show it. | "No end date"; no next interest date from 2099 | widget | feature, regression · automated | critical |
| FEAT-240.TC-36 | XC-10 | negative | a bond whose end date nobody knows | 1. Show it. | "—" | widget | feature · automated | critical |
| FEAT-240.TC-44 | XC-14 | positive | bond A with 14 Mar 2024; then the same bond that is also Unsecured | 1. Show the form. | "1 risk sign: Already ended", then "2 risk signs: Already ended, Unsecured"; the message directly under the line; the box red; no button to close it | widget | feature, regression · automated | critical |
| FEAT-240.TC-45 | XC-14 | boundary | the maturity dates yesterday, today and tomorrow; the clock at 18:29:59 and 18:30:00 UTC; the phone in the zone of New York | 1. Ask for the sign. 2. Let the clock pass 18:30:00 UTC with the form open. | yes, no, no by the day in India; the sign of a bond that ended today comes at 18:30:00 UTC | unit | feature, regression · automated | critical |
| FEAT-240.TC-46 | XC-14 | negative | "No end date"; no date known; a government bond with 14 Mar 2024 | 1. Show each. | nothing for the first two; sign and message for the third | widget | feature · automated | critical |
| FEAT-240.TC-49 | XC-15 | positive | rows 1, 2, 5, 13 and 14 of XC-15 | 1. Show each bond. | box, tag, remark and "More" of the row, word for word; no tick | widget | feature, regression · automated | critical |
| FEAT-240.TC-50 | XC-15 | negative | rows 3, 6, 7, 8, 9 and 17 of XC-15 | 1. Show each bond. 2. Look for "More". | box, tag and remark of the row; no "More" at rows 3 and 6 to 9; the red sign at rows 6 and 7 only | widget | feature, regression · automated | critical |
| FEAT-240.TC-52 | XC-15 | boundary | row 4 of XC-15; a cover of 110, 99.999 and 133.3333 percent | 1. Show each bond. | "Asset cover not known." with "More"; then 110%, 99.99% and 133.33% | widget | feature, regression · automated | critical |
| FEAT-240.TC-53 | XC-16 | positive | the saved answer with 110 percent of principal and its text | 1. Tap "More". 2. Read the window. 3. Close it with Close, with Android Back and with a tap beside it. | title, sentence and text of the website; the form unchanged each time; 0 calls | widget | feature, regression · automated | critical |
| FEAT-240.TC-54 | XC-16 | boundary | a text of 1,000 characters at 200 percent letters and 320 dp; then a bond without a text | 1. Open the window. 2. Scroll to the end. | title and Close stay in view, the last word can be read; without a text no "Text of the website:" | widget | feature, regression · automated | critical |
| FEAT-240.TC-55 | XC-16 | negative | a text with a web address and `<a href>` | 1. Open the window. 2. Tap the address. | plain text; nothing opens | widget | regression · automated | critical |
| FEAT-240.TC-56 | XC-17 | positive | the 9 saved answers of India Bond Info in `apps/backend/tests/fixtures/indiabondinfo/` that hold a bond | 1. Read, store and send each. | 4 bonds Secured with percentage, what it covers and text, as in the file; 5 bonds Unsecured with null | integration | feature, regression · automated | critical |
| FEAT-240.TC-57 | XC-17 | negative | answers with the wrong covers of edge case 7; Unsecured with cover facts; one website Secured with cover facts, another one Unsecured | 1. Read each. 2. Read the log. | no asset cover, the other facts are there; null for the last two; a log line with field and rule, without the value | unit | feature, regression · automated | critical |
| FEAT-240.TC-58 | XC-17 | boundary | the covers and texts of edge case 6 and the text of edge case 9 | 1. Read each. 2. Write each into the database. | 10 and 1,000 percent are stored; the text of 1,001 characters is cut between two words and ends with "…"; the database refuses what the engine refuses | unit | feature, regression · automated | critical |
| FEAT-240.TC-59 | XC-17 | positive | stored cover facts; then a Fetch where the website is down, one where it sends another cover, one where it says Unsecured | 1. Fetch three times. | first the old facts and "Security" in the line for old data; then the new ones and one history row for each changed value; then none | integration | feature, regression · automated | critical |
| FEAT-240.TC-60 | XC-17 | positive | a database of version 2 with a secured, an unsecured and an unknown bond and two entries | 1. Upgrade it to version 3. 2. Compare every row. | every row and value kept, the 6 new columns empty, the view answers | integration | regression · automated | critical |
| FEAT-240.TC-61 | XC-18 | positive | the semantics of the box, the remark, "More" and the window; 200 percent letters at 320 dp | 1. Read them. 2. Open and close the window. | the words and the focus of XC-18; targets at least 48 dp; nothing cut | widget | feature, regression · automated | critical |
| FEAT-240.TC-62 | XC-18 | positive | Retired 2026-12-28, not run. Before: TalkBack on the Developer's phone, test app | 1. Read the box, open "More" and close it by ear. | each step is spoken; no step needs sight | manual | feature · manual only | scheduled |
| FEAT-240.TC-63 | XC-19 | positive | covers of 110, 80 and 60 percent, each of principal and of principal and interest; rows 3 and 4 of XC-15 | 1. Show each bond. | green, orange and red with the number; twice orange "Cover not known"; the remark grey; the contrast of XC-19 | widget | feature, regression · automated | critical |
| FEAT-240.TC-64 | XC-19 | boundary | covers of 74.9, 74.99, 74.9999, 75, 99.6, 99.99, 99.9999 and 100 percent | 1. Show each bond. | red 74.9%, 74.99%, 74.99%; orange 75%, 99.6%, 99.99%, 99.99%; green 100%; the same number in tag and remark | widget | feature, regression · automated | critical |
| FEAT-240.TC-65 | XC-19 | negative | rows 6 to 9 and 17 of XC-15; in the database an entry with an own word for Security | 1. Show each bond. 2. Read the view for the entry. | no tag; the view gives no cover | widget | feature, regression · automated | critical |
| FEAT-240.TC-66 | XC-20 | positive | a cover of 60 percent; then the same bond that is also Unrated | 1. Show the form. 2. Read the semantics. | "1 risk sign: Low asset cover"; then "2 risk signs" with both names, each once; both are spoken | widget | feature, regression · automated | critical |
| FEAT-240.TC-67 | XC-20 | negative | covers of 80 and 110 percent, "Cover not known"; then a government bond with 60 percent | 1. Show each bond. | no sign "Low asset cover" for the first three; the sign for the last | widget | feature, regression · automated | critical |
| FEAT-240.TC-68 | XC-20 | boundary | covers of 74.99, 74.9999 and 75 percent | 1. Ask for the signs. | yes, yes, no | unit | feature, regression · automated | critical |
| FEAT-240.TC-69 | XC-18 | boundary | the longest tag "Cover not known" and "99.99% covered" at 200 percent letters and 320 dp | 1. Show the box. | the tag stands under the word; nothing is cut | widget | feature, regression · automated | critical |
| FEAT-240.TC-70 | AC-1 | negative | row m of AC-1 | 1. Show the bond. | "1 risk sign: Low asset cover" in red; no "No assets protect your money." | widget | feature, regression · automated | critical |
| FEAT-240.TC-71 | XC-21 | positive | rows 1, 2, 3, 6, 10, 11 and 12 of XC-21 | 1. Show each bond. | the red box of the row, word for word; both boxes red; under "Found" "Rating lowered", counted once | widget | feature, regression · automated | critical |
| FEAT-240.TC-72 | XC-21 | negative | rows 4, 5, 14 and 15 of XC-21; row o of AC-1 | 1. Show each bond. 2. Read the line under "Found". | green at rows 4 and 5, no box at row 14; at row 15 and row o the red box, no red Rating boxes and "Rating lowered" counted once; no such sign at rows 4, 5 and 14 | widget | feature, regression · automated | critical |
| FEAT-240.TC-73 | XC-21 | boundary | row 9; lowered in Sep 2018; a day after today; two agencies with a change on one day | 1. Show each bond. | "date not known", "in Sep 2018", "date not known"; the lowest rating first | widget | feature, regression · automated | critical |
| FEAT-240.TC-74 | XC-22 | positive | a negative watch of one, two and three agencies; the saved answer of India Bond Info "Under rating watch with negative implications" | 1. Ask the engine. 2. Show the form. | one orange box with 1, 2 and 3 rows, each with the words of XC-22; the Rating boxes not red | contract | feature, regression · automated | critical |
| FEAT-240.TC-75 | XC-22 | negative | "Under rating watch with positive implications", "… developing implications", "Under Watch", "No Watch", "Not Applicable", nothing; a negative watch beside an earlier or ended rating | 1. Ask the engine. | no early warning, 8 times | unit | feature, regression · automated | critical |
| FEAT-240.TC-76 | XC-22 | boundary | one agency on one day: negative on one website, "No Watch" on another; then "No Watch" one day later | 1. Ask the engine. | the early warning; then none | unit | feature · automated | critical |
| FEAT-240.TC-77 | XC-23 | positive | the three agencies of the locked board; five agencies of the board of FE-D-30; four and six agencies; two agencies with AA+ | 1. Ask the engine. 2. Show the form. | the rows of the board, CARE Oct 2026, ICRA Mar 2026, CRISIL Jun 2025, in orange; three rows and "and 2 more agencies"; "and 1 more agency"; "and 3 more agencies"; "All ratings" in grey | widget | feature, regression · automated | critical |
| FEAT-240.TC-78 | XC-23 | negative | one agency; AA and AA(CE); a withdrawn rating | 1. Show each bond. | no box; a grey box; the withdrawn one not named | widget | feature, regression · automated | critical |
| FEAT-240.TC-79 | XC-23 | boundary | ratings of exactly two years and of one day more; 12 agencies; two ratings of one day; one without a day; AA of this year beside A+ of 2023; only two ratings of 2023 | 1. Ask the engine. | the older one never makes the box orange; three rows and "and 9 more agencies", and the answer of the engine has all 12; the lowest first; "Date not known" last; the Rating box shows AA, then the lower one of the two of 2023 | unit | feature, regression · automated | critical |
| FEAT-240.TC-80 | XC-24 | positive | the bond of XC-24 | 1. Show the form. | four boxes and the row "Rating history" in the order and with the words of XC-24 | widget | feature, regression · automated | critical |
| FEAT-240.TC-81 | XC-24 | negative | an agency that lowered and earlier raised; each kind alone; no kind | 1. Show each bond. | never green for that agency; one box each; no box and no gap | widget | feature · automated | critical |
| FEAT-240.TC-82 | XC-24 | boundary | a raise of Feb 2021 and one of 2015 as the last change; two raises | 1. Show each bond. | green with "in Feb 2021" and "in … 2015"; "2 agencies raised it" with two rows | widget | feature · automated | scheduled |
| FEAT-240.TC-83 | XC-25 | positive | rows 1 to 6 of XC-21; the 81 cases of the rating evidence, each as not bought | 1. Ask the function for each. 2. Again with the sentences in another order. | the box of each row; the result of the two questions, with the 5 differences of §11 | unit | feature, regression · automated | critical |
| FEAT-240.TC-84 | XC-25 | negative | the same answers fetched twice; a repeat of a lowering without a day by a second website; an upgrade by another agency | 1. Ask the function. 2. Compare the tables before and after. | the same result; no new lowering; the lowering stays; nothing written | integration | feature, regression · automated | critical |
| FEAT-240.TC-85 | XC-25 | boundary | a bond without a sentence; a bond with 200 sentences | 1. Ask the function. 2. Measure the lookup. | empty lists; at most 20 ms more | integration | feature, performance · automated | critical |
| FEAT-240.TC-86 | XC-26 | positive | the four boxes of XC-24, the list with 6 agencies and the window with 40 changes, 200 percent letters at 320 dp, and at 412 dp with normal letters | 1. Read the semantics. 2. Measure the texts and the touch targets. | the words and the order of XC-26; nothing cut, no overlap; More and Close at least 48 dp | widget | feature, regression · automated | critical |
| FEAT-240.TC-87 | XC-26 | positive | Retired 2026-12-28, not run. Before: TalkBack on the Developer's phone, test app | 1. Listen to the messages under Rating. 2. Open the window and listen. | Danger first; ratings and months are understood | manual | feature · manual only | scheduled |
| FEAT-240.TC-88 | AC-1 | negative | row o of AC-1 | 1. Show the bond. | "1 risk sign: Rating lowered" and the red box of CARE; the boxes Rating and Rating Agency are not red | widget | feature, regression · automated | critical |
| FEAT-240.TC-89 | XC-27 | positive | the oldest rating on the start date, and 30 days before it | 1. Show the form. 2. Open the window. | "First rating" in both places, twice | widget | feature, regression · automated | critical |
| FEAT-240.TC-90 | XC-27 | negative | rows 7, 8 and 9 of XC-21; an answer with the word "New" and creditRatingDate, two years after the start | 1. Show the form. 2. Open the window. | "First known" in both places, 4 times; row 8 is still red | widget | feature, regression · automated | critical |
| FEAT-240.TC-91 | XC-27 | boundary | start 1 Oct 2019, oldest rating of 30 Dec 2019 and of 31 Dec 2019; no start date; no day | 1. Ask the engine. | first rating; first known, 3 times | unit | feature, regression · automated | critical |
| FEAT-240.TC-92 | XC-28 | positive | the three agencies of the locked board | 1. Tap More. 2. Tap Close. 3. Tap More, then Back. | the window with the rows of the board and the words of XC-27; the form is unchanged; no call goes out | widget | feature, regression · automated | critical |
| FEAT-240.TC-93 | XC-28 | negative | no known rating; one rating that was said again three times; an agency that withdrew its rating | 1. Show the form. 2. Tap More where it stands. | no row "Rating history"; "Latest" over "First rating"; the agency stands last with the row Withdrawn and its changes | widget | feature, regression · automated | critical |
| FEAT-240.TC-94 | XC-28 | boundary | 40 changes of one agency; 101 changes; 20 agencies; a change without a day | 1. Ask the engine. 2. Open the window and scroll. | all 40; the first and the newest 99; all 20; "Date not known" last; title and Close stay | widget | feature · automated | scheduled |
| FEAT-240.TC-95 | XC-23 | boundary | the scene "An old lowest rating"; the same with exactly four agencies; two old ones with A+; 12 agencies in Danger | 1. Show each bond. | a fourth row and "and 1 more agency"; four rows and no last row; the newer one of the two; 12 rows in the red box | widget | feature, regression · automated | critical |
| FEAT-240.TC-96 | XC-28 | positive | the window of the board of FE-D-30; the words Withdrawn, Suspended and Discontinued of the websites | 1. Tap More. | the rows of the board, word for word, CRISIL last with "Nov 2026 – ✕ Withdrawn"; one word for all three | widget | feature, regression · automated | critical |
| FEAT-240.TC-97 | XC-28 | boundary | the scene "Rated again"; the same with AA- after the end; a withdrawal without a day; TalkBack words | 1. Show the form. 2. Open the window. | "Rated again"; "Lowered" and the red box; "Date not known"; "no rating, withdrawn" | widget | feature, regression · automated | critical |
| FEAT-240.TC-98 | XC-29 | positive | AAA(CE) of CARE; AA(CE) lowered from AAA(CE) | 1. Show each bond. | the box word for word, twice; at the second one the red box first with "AAA(CE) to AA(CE)" and the support last | widget | feature, regression · automated | critical |
| FEAT-240.TC-99 | XC-29 | negative | AAA; AAA(SO); D(CE); AA of CARE in the box beside ICRA AA+(CE) in the list | 1. Show each bond. 2. Read the line under "Found". | no box of the support, 4 times; the list names AA+(CE); no risk sign, except the one of D(CE) | widget | feature, regression · automated | critical |
| FEAT-240.TC-100 | XC-29 | boundary | the scenes "Support is new" and "Two spellings on one day"; BB+(CE); a bond with all five boxes | 1. Ask the engine. 2. Show each bond. | as in the scenes; the red sign of a low rating and the box of the support; red, watch, list, green, support, then "Rating history" | widget | feature, regression · automated | critical |
| FEAT-240.TC-101 | XC-29 | positive | all five boxes, 200 percent letters at 320 dp | 1. Read the semantics. 2. Measure the texts and the contrast. | the box of the support is read last, "C E"; nothing cut; at least 4.5:1 | widget | feature, regression · automated | critical |
| FEAT-240.TC-102 | AC-1 | positive | a bond that ended, is Unsecured and was lowered; then a bond without an end date | 1. Show each bond. | "3 risk signs" with "Already ended" first, each once, in red; then "No end date" and no sign | widget | feature, regression · automated | critical |
| FEAT-240.TC-103 | AC-2 | positive | the bond of AC-2 | 1. Read the box. 2. Tap More. 3. Tap Close. | "Secured", "110% covered" in green and the remark; the text of the website; the same form as before | widget | feature, regression · automated | critical |
| FEAT-240.TC-104 | AC-2 | negative | an Unsecured bond | 1. Read the box. 2. Look for a tag and "More". | "Unsecured" and "No assets protect your money." in red; no tag and no "More" | widget | feature, regression · automated | critical |
| FEAT-240.TC-105 | AC-3 | positive | the bond of XC-24 | 1. Read the boxes. 2. Tap More beside "Rating history". 3. Tap Close. | red, orange, orange, green; the window with the changes of each agency; the same form as before | widget | feature, regression · automated | critical |
| FEAT-240.TC-106 | AC-3 | negative | one agency whose rating never changed | 1. Read the form. 2. Tap More. | no box under Rating and no Danger; the window has "First rating" and no other change | widget | feature, regression · automated | critical |
| FEAT-240.TC-107 | XC-30 | negative | a stored bond with cover and ratings; a request without the nonce | 1. Send it. | 401; neither a cover nor a rating in the answer; no website is asked | integration | regression · automated | critical |
| FEAT-240.TC-109 | XC-28 | positive | one rating said three times; a rating raised on its newest day; a rating with (CE) | 1. Ask the engine. | the newest day with its rating beside the changes | unit | feature, regression · automated | critical |
| FEAT-240.TC-110 | XC-28 | negative | no day; a day after today; a withdrawn rating | 1. Ask the engine. | no latest day | unit | feature, regression · automated | critical |
| FEAT-240.TC-111 | XC-28 | positive | three agencies | 1. Ask the engine. | the latest day of the window is the one of the list | unit | feature, regression · automated | critical |
| FEAT-240.TC-112 | XC-28 | boundary | the same rating again; one day only; Lowered on the latest day; said again after a change; a first day nobody knows | 1. Tap More. | "Latest" first; one row; the day named once; "Latest" over "Lowered"; "Date not known" last | widget | feature, regression · automated | critical |
| FEAT-240.TC-113 | XC-28 | boundary | all twelve months, 320, 360 and 411 dp, letters 100, 115 and 130 % | 1. Read the list. 2. Tap More. | a month and its year stand in one line; no word is broken | widget | feature, regression · automated | critical |
| FEAT-240.TC-108 | XC-31 | negative | the bond of XC-24 with a cover of 110 percent | 1. Turn Hide amounts on and off. | cover and ratings stay readable, both times | widget | regression · automated | scheduled |

The numbers TC-1 to TC-34, TC-37 to TC-43, TC-47, TC-48 and TC-51 stand in FEAT-242 under new numbers and are not used again here. The same holds for FR-001 to FR-010 and FR-012 to FR-014, and for XC-1 to XC-9 and XC-11 to XC-13.

For the first page of the Portfolio that shows Danger (DBC-29), two groups of cases are handed over: the 81 cases of the rating evidence, each with its purchase day; and a bought bond that was lowered on the day before, on the day of and on the day after the purchase (no, yes, yes), or stands below its first rating without a lowering since (no).

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-102 | TC-70, TC-88 | not applicable — the borders stand in XC-14 and XC-20 |
| AC-2 | TC-103 | TC-104 | not applicable — the borders stand in XC-19 |
| AC-3 | TC-105 | TC-106 | not applicable — the borders stand in XC-23 and XC-27 |
| XC-10 | TC-35 | TC-36 | not applicable — the case of the other kind proves the criterion |
| XC-14 | TC-44 | TC-46 | TC-45 |
| XC-15 | TC-49 | TC-50 | TC-52 |
| XC-16 | TC-53 | TC-55 | TC-54 |
| XC-17 | TC-56, TC-59, TC-60 | TC-57 | TC-58 |
| XC-18 | TC-61, TC-62 | not applicable — the case of the other kind proves the criterion | TC-69 |
| XC-19 | TC-63 | TC-65 | TC-64 |
| XC-20 | TC-66 | TC-67 | TC-68 |
| XC-21 | TC-71 | TC-72 | TC-73 |
| XC-22 | TC-74 | TC-75 | TC-76 |
| XC-23 | TC-77 | TC-78 | TC-79, TC-95 |
| XC-24 | TC-80 | TC-81 | TC-82 |
| XC-25 | TC-83 | TC-84 | TC-85 |
| XC-27 | TC-89 | TC-90 | TC-91 |
| XC-28 | TC-92, TC-96, TC-109, TC-111 | TC-93, TC-110 | TC-94, TC-97, TC-112, TC-113 |
| XC-29 | TC-98, TC-101 | TC-99 | TC-100 |
| XC-26 | TC-86, TC-87 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-30 | not applicable — the case of the other kind proves the criterion | TC-107 | not applicable — the case of the other kind proves the criterion |
| XC-31 | not applicable — the case of the other kind proves the criterion | TC-108 | not applicable — the case of the other kind proves the criterion |

Known coverage gaps: none — every criterion has at least one case.

### Results

| TC | Status | Environment | Date | Tester | Defect |
|---|---|---|---|---|---|
| every case but the two below | pass | GitHub, code-checks run 52367645784 on 6899e98d (3,663 engine tests, 894 app tests) | 2026-12-28 | Claude (automated run) | all red cases of run 52365755450 repaired in 6899e98d |
| TC-62, TC-87 | retired, not run | retired by the Developer, 2026-12-28 | — | — | — |

A run updates this table and the traceability matrix in the same change. A changed criterion marks its cases "reassess".

### Exploratory charter

Not required while the risk class is Normal (Test Plan §9.10). The Developer tries the form at Stop 1.

## 9. Open questions, assumptions and decisions

### Open questions

None blocking for this feature. A number that is missing here speaks of an own value and stands in FEAT-242. The board of the box Security leaves these points open; each has a proposal that is built unless the Developer says otherwise. They are shown at Stop 1:

1. **Only the text is known, no percentage** (accepted by the main terminal): the orange tag "Cover not known", the line "Asset cover not known." and "More". Otherwise the text would be lost, and "Asset details not known." would be untrue.
2. **A website says Unsecured and sends cover facts too, or two websites disagree:** Unsecured wins; the cover facts are not stored and not shown. The worse of the two counts, as for every warning.
4. **A long or broken text:** marks, control characters and double spaces are removed; at most 1,000 characters, cut between two words with "…". Capitals and typing errors stay, because it is the text of the website. The longest of the saved answers has 404 characters.
5. **Zero coupon and matured bonds:** nothing special; the box says what the website said, and the signs "At maturity" and "Already ended" stand beside it.
7. **A percentage below 10** counts as not known: a website can mean "1.1 times" with 1.1, and the app never guesses.
8. **A government bond** (closed 2026-12-27): the same tag, remark and signs as every bond.

9. **For FEAT-021, answered on 2026-12-26:** Save refuses a bond whose maturity date that counts is before today. The rule is in the decision log below.

The points 10 to 21 were written for FE-D-28. FE-D-29 replaces the order in 10, the year in 12 and 16, and the 12 months in 17; the points 22 to 30 say how. FE-D-30 closes 17, 23 and 28 and changes 12 for the list of the agencies; the points 31 to 36 say how. The boards of the rating messages (FE-D-28) and the older documents disagree in these places. Each has a proposal that is built unless the main terminal or the Developer says otherwise:

10. **Which rating comes first.** The contract says "the one shown in rating first", the board says the lowest first. Decided: the box shows the lowest valid rating of the last two years, so the shown one is also the first in the line. On 2026-12-26 the Developer was told "the boxes will always show the weakest rating, or the newest one if they are equal" and then locked `final-add-form.html`; that is later than "the choice does not change" of FEAT-009 XC-41. A rating older than two years stands after the others with its year, even when it is lower, so that this always holds (proposal).
11. **Which boxes turn red** when another agency than the shown one lowered it: only the red box shows; the Rating boxes turn red only when the agency of the shown rating lowered it (decided by the main terminal).
12. **"No rating is hidden" against the two-year limit** of FEAT-009 XC-41 (4), which leaves out old ratings and those that a seller names without a day. Decided by the main terminal: all are named. An old one stands with its year and does not make the line orange, as the board `watchlist_final_add_form` says; one without a day counts like a new one.
13. **At most 6 agencies** in the contract: the list of the contract has five names and "Other", and "Other" can stand for more than one agency. Decided by the main terminal: at most 20, and the name of the agency as a field of its own.
14. **The name of an agency:** the board writes "Acuite" and "Infomerics". Decided by the main terminal: "Acuité" as everywhere in the app, and the name as the website wrote it for all outside the list.
15. **A withdrawn rating** shows nowhere (WL-C29), but its lowering stays in the red box. Decided by the main terminal: it stays; the owner wants to see the past.
16. **A lowering without a day** has no year, because the app knows only when it saw it. A website names its day, or the line stays without one.
17. **Closed by FE-D-30: how long does the green box stay?** Without a limit. No board says it. The proposal was 12 months; after that a raise says little, and without a year it would look new.
18. **More than one agency watches:** no board shows it. The main terminal decided: one orange box with one row for each agency.
19. **Danger and the early warning are no risk signs** under "Found", because the red box stands directly under Rating and the glossary keeps the two words apart. **Changed by FE-D-32 for Danger:** the line counts the red box once, as "Rating lowered". The early warning stays without a sign.
20. **"Rating Watch" as a name** was replaced by "Rating Mismatch" (AL-X2). That is the name of an alert. The early warning says "watches", and no label reads "Rating Watch".
21. **The rating day of GoldenPi** is stored, but not used until it is compared with another website: it counts as no day.
22. **The board of FE-D-29 against itself:** the rating of CARE of Oct 2019 is "First rating" on the form and "First known" in the window. Proposal: the rule of the 90 days decides, and both places use the same word (XC-27).
23. **The green box without a limit of age:** the board says "Two times No: green" and names no limit; point 17 had 12 months, because an old raise looked new without a date. Now the date stands in the box. Closed by FE-D-30: no limit.
24. **"Danger: CARE below first rating" when only a First known is there:** "first rating" says more than the app knows. Proposal: "Danger: CARE below first known rating".
25. **Two agencies, one of them only below its first rating:** the heading "2 agencies lowered it" was decided. When both are only below it, nothing was lowered lately. Proposal: "Danger: 2 agencies below first rating".
26. **The red Rating boxes** for an agency that is only below its first rating: the board draws them for a lowering only. Proposal: red too, because the box says Danger.
27. **A change without a day that is the newest one** stands last in the window, as decided, although the red box calls it the last change. Proposal: keep it so; no website gives a better place.
28. **A withdrawn rating in the window:** the board of FE-D-29 has no word for it. Closed by FE-D-30: a row of its own, "✕ Withdrawn" in orange.
29. **Question (1) for a bond that the owner holds:** not decided. It is on the list of the Developer for the Portfolio features (FE-S-40), with the proposal to compare with the rating on the day of the purchase. This feature does not ask it there.
30. **"No later raise ends it" against FE-D-28:** a bond that was raised once after two lowerings was calm in between; now it stays red while it is below its first rating. This is wished: `you should compare with the last also`.
31. **"The agency is not on the form" against point 15:** a withdrawn rating leaves the form, but its lowering stays in the red box. Proposal: the red box stays, because it is never shortened; the agency leaves the Rating boxes, the list and the green box.
32. **An old lowest rating** can be missing in the Rating box, which looks at two years, and in the three rows. **Closed by FE-D-32:** it gets a fourth row, without new words.
33. **The same rating after a withdrawal** has no word on the board, and without a row Withdrawn would look like the last word. **Closed by FE-D-32:** "Rated again" in grey.
34. **Suspended and discontinued:** the websites use three words. Proposal: one word, "Withdrawn".
35. **"Agencies differ" above three equal ratings:** the one that differs can be behind More. Proposal: keep it; a lower one is always seen, and a better one is no danger.
36. **The month of a rating that was only said again** stands on the form for the three newest agencies; the window has changes only, so for the others it is not shown. Proposal: keep it as on the board.
37. **(SO), structured obligation:** SEBI keeps it since June 2019 for bonds that stand apart from the company, as in a securitisation. In the saved answers India Bond Info names it for old ratings of 2011 to 2019, and CARE for a securitisation of December 2026 that is no bond of the app. The sentence of the board is not true for it. Proposal: the grade shows with (SO), and no box.
38. **A low rating with (CE):** "BB+(CE)" shows the red sign and the calm box together. Built as decided. **Closed by FE-D-32:** D(CE), where the bond did not pay although it has support, has no box.
39. **AA, then AA(CE)** is no change, so the window has no row that says when the support came. Proposal: keep it; the form shows the latest grade with its ending.
40. **Two websites, one day, AA and AA(CE)** of one agency: the engine took the plain one. Decided by the main terminal: with the same agency, grade and day the one with (CE) or (SO) wins, because a website is more likely to leave an ending out than to invent one. FEAT-237 builds it.

### Decision log

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-12-26 | the Developer | A bond without an end date reads "No end date". | FE-D-18, issue 523 |
| 2026-12-26 | the Developer | A bond that already ended shows the sign "Already ended" and a message at the top, always; a bond that ends today shows nothing. | FE-D-20 |
| 2026-12-26 | the PM (Claude, main terminal); the Developer knows it | "Save to Watchlist" refuses a bond that already ended and shows the red message of FR-015. FEAT-021 builds and tests the refusal, in the form and in the engine; this feature builds only the sign and the message. How an own date counts stands in FEAT-242. | nobody saves a bond that cannot be bought any more |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | "Already ended" stands first in the line of the signs. | the message belongs directly under it |
| 2026-12-26 | the Developer | The box Security with one remark, "More" and the window "How is it secured?" with Close: "security-final.html - Design, locked and update all the documents, including glossary." | FE-D-26, issue 535; board `watchlist_security_box.html` |
| 2026-12-26 | the Developer | The cover tag in the box Security, green from 100 percent, orange from 75 to below 100 and when the cover is not known, red below 75 with the risk sign "Low asset cover": "design locked asset-cover-final.html". Earlier pictures with coloured lines and strips are dropped. | FE-D-27; board `watchlist_asset_cover.html` |
| 2026-12-26 | the main terminal | Confirmed as a technical point: a government bond has neither the tag nor the sign "Low asset cover". | the State stands behind it |
| 2026-12-26 | the Developer | The messages under Rating: a lowering of any age is red, an older one with its year; an orange early warning for a negative watch; every rating in one line, the lowest first; one box for each kind. "Yeah, this one is good." and "Lock the design. All good." | FE-D-28; boards `watchlist_rating_warnings.html` and `watchlist_rating_many_agencies.html`; "we need to understand about the past performance" |
| 2026-12-26 | the main terminal | In the red box of two or more agencies the newest lowering stands first; one orange row for each agency that watches; "Danger: CARE lowered it to A in 2018" when the old grade is not known; the answer gives one step for each agency. | the boards show one case only |
| 2026-12-26 | the Developer | The boxes always show the weakest rating, with equal ones the newest. | locked with `final-add-form.html`; the choice changes with this feature |
| 2026-12-26 | the main terminal | The watch is stored by FEAT-237 in database version 3; this feature only reads it. | one place writes the sentences of the websites |
| 2026-12-26 | the Developer | Two questions for each agency, against itself: lower than its first rating, last change down; one yes is red, two times no is green. Month and year at every rating, the newest first. The window "Rating history" behind More. "rating-two-checks.html lock the design" | FE-D-29; board `watchlist_rating_two_checks.html`; `It should compare with the first when it was launched the bond. And also you should compare with the last also.` |
| 2026-12-26 | the Developer | The green line has no limit of age; three agencies on the form and the others behind More; the red box is never shortened; Withdrawn has a row of its own in its own colour. "rating-lines-final.html lock the design" | FE-D-30; board `watchlist_rating_lines_final.html` |
| 2026-12-26 | the Developer | A rating with (CE) has a box in the app colour, "Extra support (CE)". "lock this 'App colour (my recommendation)'" | FE-D-31; board `watchlist_rating_ce.html`; not green, because green means raised |
| 2026-12-26 | the main terminal | FEAT-237 builds the choice of the shown rating; this feature takes it over. | its audit E48 |
| 2026-12-26 | the main terminal | With the same agency, grade and day the spelling with (CE) or (SO) wins over the plain one; (SO) gets no box. | a website is more likely to leave an ending out than to invent one |
| 2026-12-26 | the main terminal | "First rating" up to 90 days after the start of the bond, else "First known". | of 16 pairs of bond and agency in 8 saved bonds, the oldest known rating is on or before the start in 9, up to 2 months later in 2, years later in 5 |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | The proposals 19 to 28 and 31 to 40 above that nobody has decided yet, and the words of the rows 8, 9, 10 and 12 of XC-21. | the boards leave them open or an older document says something else |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | The proposals 1, 2, 4, 5, 7 and 8 above, and the rows 5, 7, 9, 13 and 14 of XC-15. | the boards show six states; the rest follows its words and the rules of the risk signs |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | The cover facts get columns of their own in a new database version 4, not in version 3. | version 3 belongs to FEAT-237, which is built and audited without them |
| 2026-12-27 | the main terminal | The six cover columns go into database version 3, in place of a version 4. | version 3 is not released yet; one upgrade is less for the phone |
| 2026-12-27 | the Developer | The full add form in one picture: "Lock this design and move to our folder as per the folder structure first." With it: a fourth row for an old lowest rating, no support box at D(CE), "Rated again" after a withdrawal, and "Rating lowered" counted once under "Found". | FE-D-32; board `watchlist_add_form_full.html`; the older boards stay the source of their parts |
| 2026-12-27 | the Developer | FEAT-240 is built before the test: first what the websites say (step 1), then the edit icon and own values (step 2). `You should complete everything fully, then we need to go for testing.` | one test with every locked design; the second step is FEAT-242 since the next row |
| 2026-12-27 | the main terminal | The second step, the edit icon and own values, gets its own feature number: FEAT-242 Edit a fetched value. This feature is called "Rating messages and Security box". | a feature is complete when its own cases have tests; both steps in one number would leave 43 cases without one |
| 2026-12-26 | the Developer | Only bonds on the Watchlist or in the Portfolio keep their facts and ratings (DBC-32). | §11 follows |
| 2026-12-27 | the Developer | One rule for every bond, no exception for government bonds. | `We will have common rules for everything, government, private. We don't want to give partiality. Everything treated as the same, the same rule, same logic.` |

### Assumptions

1. We assume that `assetCvrPercent` of India Bond Info is a percentage and not a factor. If that is not true, the limit of 10 percent and XC-17 must be revisited.

### Unknowns

None that changes the design.

### Boundaries for the builder

1. Do not write a value of a website from the form.
2. Do not add a pencil or an own value here (FEAT-242).
3. Do not change the older locked boards.
4. Do not work out or guess an asset cover, and do not correct the text of a website.
5. Do not leave the texts "Secured bond" and "Backed by assets of the issuer …" in the app, its text file or a test.
6. Do not store lowered, raised or Danger, and do not read them from `instrument_change`.
7. Do not write or change a rating sentence; FEAT-237 is the only writer.

## 10. Review record

### Review record

| Field | Value |
|---|---|
| Spec version reviewed | none in full; 0.15.1 not audited |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0 |
| Reviewers by role | Kimi — developer and tester; AGY — security reviewer and tester; the Developer — product owner; the Developer — designer at Stop 1 |
| Where | the audit before the build and the pull request into `feat` |
| In review → verdict | in review since 2026-12-29, PROVISIONAL; no verdict yet: the audit of the final commit is open |
| Outcome | pending |
| Rationale | pending |
| Open risks | see §11 "Risks" |
| Conditions and deadlines | the change requests CR-042 and CR-API-25 are signed at step 6.2 |
| Follow-ups | the size |

### Review items

The author's own check; the reviewers decide.

| Item | Status | Note |
|---|---|---|
| Clarity | pass | terms and the example bond stand at the top of §2 |
| Completeness | pass | every step has its error path; 27 edge kinds and 12 scenes of the rating messages |
| Consistency | pass | the places of §11 are changed with the code |
| Correctness | pass | limits from `design/db/schema.sql` and the locked boards |
| Testability | pass | 64 cases, each for one criterion |
| Scope | pass | 6 named non-goals; own values left with FEAT-242 |
| Contracts and data | accepted risk | the contract (CR-API-25) waits for the signature; the six columns in database version 3 have the yes of the main terminal, 2026-12-27; owner: the Developer |
| Release safety | pass | empty columns only; forward only; the six columns tried in memory on the versions 1 to 3 |
| Dependencies | pass | after FEAT-237; before FEAT-242 and FEAT-021 |

## 11. Four-layer outline

- **Front end:** page Watchlist, locked board `design/frontend/stitch/confirmed/watchlist/`; components E8 Buttons, W16 Security Window, W17 Rating Messages, W18 Rating History Window; states — E8: default · pressed · focused · disabled; edge: long label ellipsis, missing value; W16: open with the text of the website · open without it; edge: long text scrolls while title and Close stay, 200 percent letters; W17: red (lowered, or below the first rating) · orange (early warning) · orange or grey (three agencies with month and year, "and 2 more agencies") · green (raised) · app colour (extra support, CE) · row Rating history with More · none; edge: 12 agencies, date not known, 200 percent letters at 320 dp; W18: one agency · many agencies · withdrawn · rated again; edge: a long history scrolls while title and Close stay, date not known, 200 percent letters.
- **Contract:** `lookupIsin` GET /watch/lookup, request: isin (query, required) → 200, 400, 401, 429, 500, 502 (* = required) — linked, never copied: `contracts/openapi.yaml`.
- **Database:** `bond_instrument` R; all existing tables of the locked schema (`design/db/schema.sql`); migration: yes, §12.
- **Back end:** controller → service `watchlist_service` → repository; reads only; authorization: the nonce guard (SEC-15) before routing, then the service rules.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.json`).
- **Security:** SEC-01, SEC-03, SEC-09, SEC-12, SEC-15.
- **Non-functional:** NFR-OBS-003, NFR-PERF-002, NFR-UX-001, NFR-UX-002, NFR-UX-003; no stricter per-feature target.
- **Constraints:** DC-001, DC-011, DC-014, DC-023.
- **Domain entities:** Bond Instrument.
- **Observability:** `request_summary` per operation; no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.
- **Tables, more exactly:** `bond_instrument` and `source_snapshot` get three new columns each in database version 3 (see "The cover facts"). The merge of FEAT-237 writes them at a Fetch, so the operation of this feature on `bond_instrument` stays R. The ratings are read from `instrument_rating`.
- **Size:** the amount of work is that of tier M; the changes of the contract and of the schema give it all 13 sections.
- **Build order:** after FEAT-237 (it stores the values of the websites), before FEAT-242, whose pencil of Rating stands above the messages.
- **What this feature builds:** the box Security with its window, and the cover facts from the website to the form; the messages under Rating, the function that answers the two questions, and the window Rating history; "No end date", "Already ended", and the name of an agency in place of "Other".
- **Contract and database:** only `lookupIsin` changes. `getBondFacts` and `getBondDetail` get the same fields when they are built. The six cover columns stand in version 3.

### What the owner sees

| State | The box |
|---|---|
| Before a Fetch, while "Checking", after "App error" | as today |
| Fact from a website | grey |
| No website has the fact | "—" ("Not known" for the rating) |
| The bond already ended | the red box Maturity Date; at the top, under the state, the line of the risk signs with "Already ended" and directly under it "This bond already ended on 14 Mar 2024. You cannot buy it any more." (board FE-D-20, `watchlist_ended_bond.html`) |
| Security | in place of the tick "Secured bond": the box "Security" with "Secured" or "Unsecured", the remark and "More" (board FE-D-26, `watchlist_security_box.html`; every case in the rows of XC-15). The box also holds the cover tag, and a cover below 75 percent the risk sign "Low asset cover" (board FE-D-27, `watchlist_asset_cover.html`) |
| Messages under Rating | at most five boxes: red "Danger: …", orange early warning, the list of the ratings (orange or grey), green, extra support in the app colour, each with a heading and rows (boards `watchlist_rating_two_checks.html` `watchlist_rating_lines_final.html` and `watchlist_rating_ce.html`, for the early warning `watchlist_rating_warnings.html`; every case in the rows of XC-21) |
| Rating history | under the boxes: the words at the left, More at the right, 48 dp high; the window has the look of "How is it secured?" with title, rows and Close (board `watchlist_rating_two_checks.html`) |

- The boxes Rating and Rating Agency show the lowest valid rating of the last two years, with equal grades the newest. The list with the ratings of all agencies stands below.
- "Already ended" is worked out in the app, from the date and the day in India. No field of the contract is needed. The engine already gives no next interest date for such a bond.
- A long press on a closed box still offers Copy (FEAT-009 FR-020).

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

**In database version 3**, after the tables of FEAT-237, tried in memory with a secured, an unsecured and an unknown bond: rows kept, 18 allowed and forbidden values answered as planned.

```sql
-- the same three for source_snapshot, with its name in the constraints
ALTER TABLE bond_instrument ADD COLUMN cover_percent INTEGER
  CONSTRAINT ck_bond_instrument_cover_percent CHECK (cover_percent IS NULL
    OR (cover_percent BETWEEN 100000 AND 10000000 AND is_secured IS 1));
ALTER TABLE bond_instrument ADD COLUMN cover_kind TEXT
  CONSTRAINT ck_bond_instrument_cover_kind CHECK ((cover_kind IS NULL) = (cover_percent IS NULL)
    AND (cover_kind IS NULL OR cover_kind IN ('principal', 'principalAndInterest')));
ALTER TABLE bond_instrument ADD COLUMN cover_description TEXT
  CONSTRAINT ck_bond_instrument_cover_description CHECK (cover_description IS NULL
    OR (length(trim(cover_description)) > 0 AND length(cover_description) <= 1000 AND is_secured IS 1));
```

- `cover_percent IS NULL OR` is needed: without it every unsecured bond breaks the change.
- The merge writes `is_secured` and the three columns in one statement, because the checks look at the whole row.
- The view `v_bond_fact` of version 3 gets the three columns twice: as they count for the entry, and with `website_` in front, unchanged. They differ only with an own value of Security (FEAT-242).

### How the two questions are answered

One function of the engine reads the sentences of one agency from `instrument_rating` (FEAT-237, version 3) and the start date of the bond. It gives the list of the changes, the first rating, and nothing or one signal: `lowered`, `belowFirst` or `raised`. It runs after the Fetch is stored, writes nothing and never asks for today's date. An agency outside the list counts by its name; one without a name counts for each website alone. Source: part B1 of the rating evidence, audited three times, and FE-D-29, which replaces its end of a lowering.

**Finding the steps.** Ends and sentences without one of the 26 grades are left out. The day of a sentence is the day it names; a future day and a day of GoldenPi count as none. Without a day it is the day it was first seen.
- **R1 Common line:** all sentences with a day, of all websites, by day; on one day the lowest grade. The old app stands first.
- **R2 Own line with days:** the same for each website alone.
- **R3 Own line without days:** the valid sentences of one website, answer by answer, compared when at least one of the two has no day. Before a sentence without a day its own earlier entry counts, when it is newer and was seen by then. One answer counts once, with its lowest grade; the order inside one answer has no meaning.
- **R4 First sentence of a website, without a day and without an own earlier entry:** compared with the old app; without one, with the lowest of what the other websites had last said in earlier Fetches: every valid rating of their last answer, else their newest earlier one.
- **R5 Without a day, then with a day:** a website said a grade without a day, after the day of one sentence of the common line and only before the day of the next one. When that next sentence is lower than this grade, and not better than the sentence before it, this grade becomes the "from" of the step into the next sentence. It is never a step of its own.
- **R6 A repeat is no new lowering:** a lowering without a day, to a grade that another website had already brought as a lowering, is left out. It is no repeat when a raise had ended that earlier one before, when the website itself raised in between, or when it uses the word "Downgrade". When the earlier lowering came from more than one website, this website must not be one of them.
- **A lowering** is a step down in any line, or the word "Downgrade". The word counts for the grade of the sentence that carries it; then "from" can be empty.

**The rating of today** is, among the valid ratings in the last answer of each website, the one with the newest day; on one day the lowest. Without a valid one it is the last known. **The first rating** is the known one with the oldest day; on one day the lowest.

**Question (1), below the first:** the rating of today is lower than the first one. AA and AA(CE) are equal.

**Question (2), last change down:** the newest lowering that was found has not been followed by a raise. Of two lowerings on one day the lowest "to" counts, then a known "from", then the website's own line, then the best "from". A raise follows it when one of these holds; in doubt it does not, and the Danger stays:
- **E1:** the common line has a later day with a grade higher than the lowered one.
- **E2:** a later day with any step up of the common line, for a lowering with a day and a known "from", when one website alone said both grades of the raise.
- **E3:** a lowering of an own line with days, when the common line steps up to that grade on that day. Not with the word "Downgrade".
- **E4:** a website that said the lower grade says a grade higher than the lowered one in a later Fetch.
- **E5 Doubt:** E4 does not hold when another website shows a grade lower than the new one: with a day on or after the website's earlier sentence; or without a day, said again after that earlier sentence was last said, or in the same Fetch as the raise.

**The signal.** (2) yes: `lowered`, with that lowering. Only (1) yes: `belowFirst`, with the newest raise, or without a step when none is known. Both no and a raise is the last change: `raised`, but only when it is certain (**G1**): E5 gives no doubt, one website alone said both grades, and no website had that grade or a better one already on the day of "from" or after it, before the raise. Else nothing. Green goes when the agency has no valid rating any more; red stays.

**The history** has the steps of the common line, the steps without a day that R3 to R6 leave, and the first rating. A rating that is only said again is no change. An end that counts (WL-C29) is the step `withdrawn` on its day; the first rating after it is `lowered`, `raised` or, with the same grade, `ratedAgain`. Neither of the two words changes the answers to the two questions.

**After a bond was deleted** (DBC-32) the next Fetch is a first Fetch. The ratings with a day come from the websites again; what only the app had seen is gone. So the oldest known rating can be a later one: it is "First known" or "First rating" by the rule of the 90 days, and never a lowering or a raise by itself.

**A bond that the owner holds** (DBC-29) is asked neither question. There every lowering from the day of the purchase on counts that no raise after it has ended by E1 to E5, as part B of the evidence says.

**How good it is.** A throwaway script (`tmp/run/decision-20/v8.py`) was tried on the board, on the 81 cases and on random histories. The five rows of the board come out as drawn. Of the 81 cases, asked as not bought, 5 differ from the evidence, and all 5 are red by question (1): "TC-56 day of end is no step", "TC-66 raise after the end", "AGY 12 wrong low grade, then confirmed", "AGY 14 old app, dated raise" and "K4.2 up again, but not above the lowering". When every website names a day, 6,760 red boxes in 22,718 histories are right, none is false and none is hidden. When a website names no day with a chance of 40 percent, 936 of 6,561 red boxes are false (14 percent) and 600 of 6,225 stay hidden (10 percent); 297 of 3,235 green ones are wrong (9 percent). The shares are a guess about the websites: read the direction, not the size. Nobody has audited this script.

**No limit of age** is used. Every date is shown with month and year; a day that only the app knows, because it saw the rating then, is shown as "Date not known". For a bought bond (DBC-29, Portfolio) only lowerings from the day of the purchase on count; so after the Move the reason "Rating lowered" can go away. The Add form always asks both questions.

**The watch** is the text of the website, stored by FEAT-237. It stands in `rating_watch` and never in `outlook`: when a website writes it into its field for the outlook ("Rating Watch with Negative Implications"), the reader puts it into `rating_watch` and leaves `outlook` empty. A watch is negative when it holds the word "negative". The saved answers have "Under rating watch with negative implications" (India Bond Info) and "Negative" in the box "Rating Watch" (India Bonds).

### Changes of the contract

One change set, CR-API-25. The numbers 1 to 6 are the changes for own values and stand in FEAT-242; `noEndDate`, a boolean in the answer of `lookupIsin`, came out of number 2.

7. **`assetCover`** in the answer of `lookupIsin` (`lookup.json`), later also of `getBondDetail` and `getBondFacts`; required, an object or null:

| Field | Type | Meaning |
|---|---|---|
| `percent` | number from 10 to 1000, or null | the asset cover |
| `covers` | `principal`, `principalAndInterest`, or null | what it refers to; null exactly when `percent` is null |
| `text` | string of 1 to 1000 characters, or null | the text of the website |

   It is null when the bond is not Secured, when nothing is known. `factSources` gets the key `assetCover`. No request takes it: sent to `createBond` or `updateBond` it is a 400, like every official fact.

8. **The rating messages** in the answer of `lookupIsin` (`lookup.json`), later also of `getBondFacts`:

| Field | Type | Meaning |
|---|---|---|
| `agencyName` | string of 1 to 100 characters, or null | the name of the agency of `rating`, when `agency` is "other" and a website names it |
| `agencyRatings` | list of at most 20 (today 6): `agency`, `agencyName` or null, `rating`, `ratedOn` (a day) or null | the latest valid rating of each agency, the newest day first, without a day last; empty with fewer than two agencies. The engine sends all of them; the app shows three, or four by XC-23 (8). Today it is empty when they agree |
| `agenciesDiffer` | boolean | true: the orange line; false: the grey one |
| `ratingSignals` | list of at most 20, one for each agency with a signal: `agency`, `agencyName` or null, `signal` (`lowered`, `belowFirst` or `raised`), `from` or null, `to` or null, `on` (a day) or null, `first` (the object below) or null | the newest change first. `on` is null when no website named the day. `first` is null when nothing older than the change is known |
| `first` in it | `rating`, `on` or null, `isFirstRating` | true: "First rating"; false: "First known" |
| `ratingHistory` | list of at most 20 agencies: `agency`, `agencyName` or null, `changes`: 1 to 100 of `rating` (null at `withdrawn`), `on` or null, `change` (`lowered`, `raised`, `firstRating`, `firstKnown`, `withdrawn` or `ratedAgain`) | every known change, the newest first, without a day last. With more than 100 the first and the newest 99 are sent, and the engine writes a warning into its log. Empty when no rating is known |
| `negativeWatches` | list of at most 20: `agency`, `agencyName` or null | the agencies of the early warning, in the order of `agencyRatings` |

   All are required in the answer and empty or null when there is nothing. The app builds the sentences and the months; the engine sends no text. The Rating boxes are red when `ratingSignals` holds `lowered` or `belowFirst` with the agency and `agencyName` of the shown rating. `agencyName` is stored in small letters (FEAT-237); the app writes the first letter of each word as a capital: "Infomerics". A list of 20 agencies with 100 changes each has about 150 KB; a real bond has fewer than 20 changes. `DangerReason` in `shared-conventions.json` gets the new words of DBC-29.

### Every place that changes with this feature

Changed together with the code. The places that speak of own values stand in FEAT-242.

| Place | Before, in short | New words |
|---|---|---|
| WL-C10 | the secured flag with help text | "The form SHALL show the box "Security" with "Secured" or "Unsecured": for a secured bond the asset cover in one line and "More" with the text of the website, or "Asset details not known."; a tag in the box SHALL name the asset cover, green from 100%, orange from 75% to below 100% or when it is not known, red below 75%; for an unsecured bond "No assets protect your money." in red. …"; its last sentence about an own value is built with FEAT-242 |
| WL-C24 | the signs without the asset cover | "The form SHALL mark Already ended, Unrated, a rating of BB+ or lower, Unsecured, Low asset cover (below 75%) and interest only at maturity with colour, sign and words, …"; the rest stays |
| WL-C26 | the line of the ratings, without order and colour | the new words of the PRD: the three newest agencies with month and year, the others behind More |
| WL-C29 and FEAT-009 XC-42 | a withdrawn rating "does not show" | "does not show on the form"; the window names the end |
| WL-C31 | raised and lowered ratings, without the first rating and the dates | the new words of the PRD: the two questions |
| WL-C35 | new: the early warning | as in the PRD |
| WL-C36 | new: the window Rating history | as in the PRD |
| WL-C37 | new: extra support (CE) | as in the PRD |
| DBC-29 (3) and its copies in the RTM and `shared-conventions.json` | the newest rating change since the purchase is a downgrade | "… for at least one agency, a downgrade since the purchase (the day of the purchase counts) that no later upgrade by the same agency has ended …", and for a bond that is not bought the two questions of WL-C31 |
| FEAT-009 XC-41 (1), (2) and TC-162, TC-164 | one line "Agencies differ: CRISIL AA, CARE A+"; "the rating in the Rating box is named first and the choice of that rating does not change" | "one box Agencies differ with the three newest agencies, each with rating, month and year, and the number of the others"; "the Rating box shows the lowest valid rating of the last two years, with equal grades the newest" |
| FEAT-009 XC-41 (4) and (6), TC-163 | ratings older than two years and those of a seller without a day do not count; no line when the agencies agree | "every valid rating is on the form or behind More; one older than two years does not make the box amber"; "a grey box "All ratings" when two or more agencies agree, none for one agency" |
| Contract `lookup.json`, `agencyRatings`, and its line in `openapi.yaml` | "The rating of each agency when the agencies differ, the one shown in rating first; empty when they agree or only one is known. Beside the shown rating, a rating older than two years is left out." | "The latest valid rating of each agency with its day, the newest first and those without a day last; empty when only one agency is known." |
| FEAT-009 XC-39 and `rules.newest_rating` | the newest rating of the last two years is shown, an official website first, a low rating before it | built by FEAT-237: the term "Shown rating"; nothing is left for this feature |
| Inventory FEAT-017, its name and its widget test | Secured NCD + helper: a tick with a help text | "Security box"; the words of WL-C10; the test looks for the box, the remark and "More" |
| `app_en.arb` `factSecured`, `securedHelp` and the notes of `unsecured`; `feat009_risk_test.dart`, `feat017_secured_test.dart`, `feat018_target_fields_test.dart` | "Secured bond", "Backed by assets of the issuer, which are used first to repay these bondholders." | "Security"; the help text goes; the new words of XC-15 and XC-16 come |
| `glossary.csv` | Coupon only | new terms Security, Secured, Unsecured, Asset cover, Low asset cover, Principal, Pledged assets, Lowered, Raised, Rating watch, First rating, First known, Rating history, Withdrawn, Credit Enhancement (CE); Risk sign names the new sign; Agencies differ and Rating lowered get new words |
| `design/db/coverage/definitions.py` and `design/db/conceptual/glossary.json`: `is_secured` | backed by security (secured NCD) | "whether the company pledged assets for the bond" |
| README of the gateway `indiabondinfo`, and its `source.json` | gives: secured | "secured, asset cover, text about the pledged assets"; two new fields |
| `docs/user/how-to/fetch-the-facts-of-one-isin.json` | names only Unsecured | a part "What stands behind the bond" with the tag, the remark and "More", and "Low asset cover" in the table of the signs, when this feature is built |

### Risks

1. **One website.** When India Bond Info is down for a new bond, Bond Central still says "Secured", and the remark is "Asset details not known." until the next Fetch.
2. **A high cover can calm too much.** It is what the company promised, not what a sale will bring. The window says "can be sold to pay you back", not "will".
3. **A false red box** (the scenes "A late website" and "The first word without a day" of §3). The owner can leave out a good bond. The box names the agency, so the owner can look it up there.
4. **The shown rating changes** for bonds that the owner already knows, because the lowest one shows; this comes with FEAT-237 already. No alert comes from this: alerts compare each agency with itself.

## 12. Impact and launch

### Breaking-change test

| Condition | This feature |
|---|---|
| Removes or renames a field, endpoint or parameter | no |
| Adds a required input | no — the new fields stand only in the answer |
| Tightens validation | no |
| Changes a field's type or meaning | yes: `agencyRatings` holds every agency with its day, also when they agree |
| Alters status codes, error shapes or event behaviour | no |

Result: a new MINOR version of the contract with a changelog line. Engine and app ship in one APK.

### Parallel window

Not applicable — engine and app ship in one APK.

### Data migration

| Point | Answer |
|---|---|
| What it does | part of version 3 (FEAT-237 §12): three empty columns in `bond_instrument` and three in `source_snapshot`, and six more in the view `v_bond_fact`; no table is rebuilt for them |
| Existing rows | unchanged; the next Fetch of a bond fills its cover |
| Reversible, backup, rehearsal, lock time | as FEAT-237 §12 |

### Downstream impact

| Area | Impact | Decision |
|---|---|---|
| Tests to change | FEAT-009 TC-162 to TC-165, the widget tests of FEAT-014 and FEAT-017 | done — in the feature branch |
| Criteria to rewrite | the list "Every place" in §11 | done |
| Stored-data volume | at most 1,000 characters for each secured bond | accept |
| Security | text of a website on the screen | mitigate — XC-16, XC-17 |
| Privacy | none — public facts only | accept |
| Store and legal | none | accept |
| Cost | 0 money per month | accept |
| Support and docs | the README of `features/watchlist` | do — in the feature branch |
| Old app versions | as FEAT-237 | accept |

Every decision: Claude for the Developer, 2026-12-26, PROVISIONAL.

### Additive changes

1. No existing field removed or renamed — yes, confirmed.
2. No existing parameter made required — yes, confirmed.
3. No existing behaviour altered — no: the line "Agencies differ" became a box, and the tick became the box Security, as the Developer decided.

### Launch records

| Record | This feature |
|---|---|
| Analytics events | none — the app sends no analytics (ADR-OBS-0001) |
| Success metric | the Developer names the danger and the cover of 2 real bonds from the form without help, 2 of 2, at Stop 1 |
| Rollout | no flag; with version 1 |
| Post-launch review date | 7 days after the version 1 release |
| Guardrail metrics | 0 lowerings hidden; 0 values guessed |
| Experiment | not applicable — one user |
| Health signals and alerts | the lines of refused cover facts in the engine log |
| Rollback path | roll forward with a new APK |
| Flag removal date | not applicable — no flag |
| Rollout stages | not applicable — installed by hand from GitHub Releases |
| Kill switch tested | not applicable — no flag |
| Store review lead time | not applicable — no store |
| User communication | one release-note line: "The box Security says what stands behind the bond. Under Rating the app warns when an agency lowered a rating or watches it, and More shows the rating history." |
| Support briefed | the Developer is the only support |
| Localised before launch | English only |
| Sunset plan | not applicable — stays |

## 13. Approval and version history

- **Outline approval:** PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2.
- **Approval of the whole spec:** pending; an audit comes first.
- **Readiness:** built with FEAT-237; the audit and the signatures of CR-042 and CR-API-25 are open.
- **Version history:**
  16. 0.15.1 · 2026-12-29 · status In review and the results of the run on GitHub; no criterion and no test case changes.
  17. 0.15.2 · 2026-12-30 · Linked requirements named, so the matrix finds their tests; no function changes.
  1. 0.13.0 · 2026-12-27 · one rule for every bond: rows 8 and 17, XC-14 (7), XC-19, XC-20 (4) and TC-67 have no exception for government bonds.
  2. 0.12.0 · 2026-12-27 · the second step, the edit icon and own values, left with FEAT-242; new name "Rating messages and Security box". Here stay 15 requirements, 19 cross-cutting criteria and 64 test cases with their numbers. AC-7 became AC-1; AC-2, AC-3, XC-30, XC-31 and TC-102 to TC-108 are new, because AC-1 to AC-6 and AC-8, and the criteria of SEC-01, SEC-03, SEC-12 and SEC-15, spoke of own values.
  3. 0.11.0 · 2026-12-27 · built in two steps, with every requirement, criterion and test case named for its step; the six cover columns in database version 3; the new rule DBC-32; the names of the contract fields as FEAT-237 has them; the decisions of the full add form (FE-D-32); no new requirement.
  4. 0.10.0 · 2026-12-26 · a rating with (CE) (FE-D-31): 1 requirement, 1 cross-cutting criterion, 4 test cases and 2 scenes more; FEAT-237 builds the choice of the shown rating; five points with a proposal.
  5. 0.9.0 · 2026-12-26 · the rating lines final (FE-D-30): three agencies on the form, green without a limit of age, Withdrawn in the window; 3 test cases and 2 scenes more; three points closed, six with a proposal.
  6. 0.8.0 · 2026-12-26 · two questions for each agency, month and year, the window Rating history (FE-D-29): 2 requirements, 2 cross-cutting criteria, 6 test cases and 2 scenes more; 15 test cases with new content; the fields ratingSignals and ratingHistory; 9 points with a proposal.
  7. 0.7.0 · 2026-12-26 · the messages under Rating (FE-D-28, issue 525): 5 requirements, 6 cross-cutting criteria, 6 scenes and 18 test cases more; how lowered is worked out; the contract fields; 12 contradictions with a proposal each.
  8. 0.6.1 · 2026-12-26 · AC-7 row c and TC-18 name the line under "Found"; three points about the cover tag are confirmed.
  9. 0.6.0 · 2026-12-26 · the locked cover tag and the risk sign "Low asset cover" (FE-D-27): 20 requirements, 20 cross-cutting criteria, 70 test cases; no point about the look is open any more.
  10. 0.5.1 · 2026-12-26 · the asset cover has the steps full, low and very low; how they look, and whether very low is a risk sign, is open.
  11. 0.5.0 · 2026-12-26 · the limits 75 and 100 percent of the asset cover (FE-D-27): 1 requirement, 1 cross-cutting criterion and 3 test cases more.
  12. 0.4.0 · 2026-12-26 · the box Security (FE-D-26, issue 535): 3 requirements, 4 cross-cutting criteria and 14 test cases more; the cover facts in contract and database version 4; proposals for the points that the board leaves open.
  13. 0.3.1 · 2026-12-26 · audit E37 (AGY): the key `rating` in `fact_sources`. Also: Save refuses a bond whose date that counts has passed (for FEAT-021), and the feature is in the inventory.
  14. 0.3.0 · 2026-12-26 · audit E35: the 26 grades of the engine as one list; the view `v_bond_fact` column by column; the keys of `own_values`; two edits in one millisecond; what the two boards do not show. Also the sign "Already ended" (FE-D-20). 15 requirements, 14 cross-cutting criteria, 48 test cases.
  15. 0.2.0 · 2026-12-26 · pass 2: 12 requirements, 8 criteria, 11 cross-cutting criteria, 27 edge cases, 37 test cases; the four questions answered; own values move from the bond to the entry (way C); new words for DBC-24, DBC-35, WL-F2 and the contract; Face Value with commas while typing.
  16. 0.1.0 · 2026-12-26 · first plan: header, §1 and §11.
  21. 0.15.0 · 2026-12-28 · TalkBack is retired by the Developer (the owner is the only user and does not use it): the spoken words in XC-14, XC-18, XC-20, XC-26 and XC-29; TC-62 and TC-87; touch size, contrast and large letters stay; no number is deleted.
  20. 0.14.2 · 2026-12-28 · the lines of §4 name markChangesSeen (FE-D-51, FEAT-047); no criterion and no test case changes.
  19. 0.14.1 · 2026-12-28 · TC-113 is new: a month and its year stay in one line; no criterion changes.
  18. 0.14.0 · 2026-12-28 · one form for every list of ratings, with the latest day (FE-D-47): XC-23 (1), XC-28 (1), (2) and (4), TC-93 and TC-106 changed; TC-109 to TC-112 are new.
  17. 0.13.1 · 2026-12-27 · the dependency lines and the table of §4 follow the final Watchlist page (FEAT-244 to FEAT-250 are new); no criterion and no test case changes.

### Decided by the Developer, 2026-12-26

A bond without an end date reads "No end date" instead of "—" (issue 523). The first date on which the company can pay back early is not wanted now (the finding stands in FEAT-242). The questions about own values and their answers stand in FEAT-242.

Issue 525 was decided on 2026-12-26: two boxes with the lowest rating, and one line with the rating of every agency. The messages under it were locked the same day (FE-D-28), and changed the same day by FE-D-29: two questions for each agency, month and year, the window Rating history.

**Linked requirements**: FEAT-240: DS-08, DS-11, FEAT-012, FEAT-014, FEAT-017
