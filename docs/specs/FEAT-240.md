# FEAT-240 Edit a fetched value

| | |
|---|---|
| Feature | FEAT-240 Edit a fetched value |
| Spec version | 0.1.0 |
| Status | Draft-outline |
| Template | 1.0.0 |
| User story | As the owner, I want to correct or fill in a fetched fact with my own value and still see what the website says, so that my bond is saved with the facts I know to be right. |
| Page and design | Watchlist · `design/frontend/stitch/confirmed/watchlist/` · E9 Text input, E8 Buttons, E15 IconButton |
| Contract | `lookupIsin` GET /watch/lookup, `createBond` POST /bonds — `contracts/openapi.yaml` |
| Tables | `bond_instrument` RU, `change_log` C — `design/db/schema.sql` |
| Glossary terms | Fetch, ISIN, Data Source, Bond Instrument, Bond website, Mismatch |
| NFR | NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003, NFR-UX-006 |
| Security | SEC-01, SEC-03, SEC-09, SEC-12, SEC-15, SEC-16, SEC-18 |
| Interface | IR-001, IR-002, IR-011 |
| Constraints | DC-001, DC-005, DC-011, DC-014, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude, helper Builder 2); the PM checks every section before review |
| Outline approval | pending |
| Reviewer | pending |
| Content hash | fb010a071dbbf70b0515afd1a23d7db59af56c12d40b003b02c374c79dde446f |

## 1. Goal and non-goals

- **Problem:** The owner sees a wrong or missing fact in the Add Bond form and cannot repair it, so a bond is saved with a fact the owner knows to be wrong, or with an empty one.
- **Goal:** Each box with a fetched fact has a pencil. The owner types an own value, sees the value of the website under it, and gets it back with one tap; no Fetch or Sync replaces the own value, and no own value switches off a warning.
- **Non-goals:**
  1. Changing the ISIN with a pencil — a changed ISIN needs a new Fetch.
  2. Changing an own value after Save — question 1 in §13.
  3. Expected Yield, Target amount, quantity, broker and note — they are the owner's own fields (FEAT-013, FEAT-018, FEAT-020, FEAT-021).
  4. The line with the ratings of all agencies and the choice of the shown one — issue 525 (FEAT-009), built by the main terminal; storing them — FEAT-237.
  5. Saving the bond — FEAT-021 Source Note + Save + chips; storing the values of the websites — FEAT-237 Fetch merge.
  6. Sending an own value to a website, or sharing it (DC-011).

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

- **Front end:** page Watchlist, locked board `design/frontend/stitch/confirmed/watchlist/`; components E9 Text input, E8 Buttons, E15 IconButton; states — E9: default · focused · filled · invalid · disabled; edge: long text truncates; E8: default · pressed · focused · disabled; edge: long label ellipsis, missing value; E15: default · pressed · focused · disabled; edge: long label ellipsis, missing value.
- **Contract:** `lookupIsin` GET /watch/lookup, request: isin (query, required) → 200, 400, 401, 429, 500, 502; `createBond` POST /bonds, request: Idempotency-Key (header, required); body {isin*, company, name, amount, watchState*, expectedYieldPercent, qty, broker, sourceNote} → 201, 400, 401, 409, 413, 415, 422, 500 (* = required) — linked, never copied: `contracts/openapi.yaml`.
- **Database:** `bond_instrument` RU, `change_log` C; all existing tables of the locked schema (`design/db/schema.sql`); migration: no.
- **Back end:** controller → service `watchlist_service` → repository; each write is one transaction (NFR-CAP-002); authorization: the nonce guard (SEC-15) before routing, then the service rules.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.csv`).
- **Security:** SEC-01, SEC-03, SEC-09, SEC-12, SEC-15, SEC-16, SEC-18.
- **Non-functional:** NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003, NFR-UX-006; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-011, DC-014, DC-023.
- **Domain entities:** Bond Instrument, Change Log.
- **Observability:** `request_summary` per operation; no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.
- **Tables, more exactly:** `bond_instrument` gets one new column in database version 3 (see "How both values are stored"); the line above says "migration: no" because the generator knows only the schema of today.
- **Size:** tier L of `sizeTiers` (`tools/sequence/work-order.json`). The amount of work is that of tier M, but the feature changes a security control, which is a tier L trigger: SEC-16 says today that no caller can write an official bond fact. It also reopens four locks: contract, schema, rule DBC-28 and the board of the form. So this spec gets all 13 sections.
- **Build order:** after FEAT-237 (it stores the values of the websites) and after the last child of #521 (same form files), before FEAT-021 (its Save carries the own values).

### What the owner sees

| State | The box |
|---|---|
| Before a Fetch | as today, without a pencil |
| Fact from a website | grey, with a pencil at the right end |
| No website has the fact | "—" ("Not known" for the rating), with a pencil |
| Pencil or box tapped | the box opens for typing, with the shown value in it and the keyboard that fits; fixed answers open a list, the maturity date opens the calendar with a button "No end date" |
| Own value | white with a green line; under it "Website: 8.34" and the button "Use it"; "Website: nothing found" without the button when there is none |
| Own rating better than the website's | the red or amber sign of the website stays, and under it stands "Better than the website says. Alerts still use BBB." |
| Own rating although no website knows one | the own rating with the line "No website confirms this rating." |

- "Website: …" under Rating and Rating Agency names the rating the boxes would show without the own one: the weakest, with equal grades the newest. The line with the ratings of all agencies stays below and names only what the websites say.
- Enter, a tap outside and a chosen list entry keep the value. Android Back closes the box and keeps the earlier value.
- An emptied box, or the same value as the website's, removes the own value.
- One box is open at a time. A long press on a closed box still offers Copy (FEAT-009 FR-020).
- The line that counts the risk signs under "Found" follows rule 3: it never gets shorter through an own value.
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
- "Better than the website says" compares with the weakest rating of the websites, and Alerts go on for every agency.
- A rating that an agency lowered stays red, with "lowered from AA", also under an own value (FEAT-237, "A lowered rating"). An own rating is never compared as a step up or down.

### Limits of every field

| Field | How it is entered | Allowed | Message for a wrong input |
|---|---|---|---|
| Company Name | text | 1 to 120 characters after outer and double spaces are removed; no line break | "Use at most 120 characters." |
| Rating | list | AAA; AA, A, BBB, BB, B and C each with +, plain and −; D; Unrated. A website's rating outside the list, such as "AA (CE)", stands first | — |
| Rating Agency | list | CRISIL, ICRA, CARE, Acuité, India Ratings, Other; with Rating "Unrated" it reads "None" and is closed | — |
| Coupon (%) | number keyboard with a point | 0 to 100, at most 4 decimals | "Enter a number from 0 to 100, for example 8.34." |
| Face Value (₹) | number keyboard | more than 0, at most ₹1,00,00,00,000, at most 2 decimals; commas and ₹ are removed | "Enter an amount from ₹0.01 to ₹1,00,00,00,000." |
| Payout Cycle | list | Monthly, Quarterly, Half-yearly, Annual, At maturity | — |
| Issuer Type | list | Corporate bond, NCD, SDI, Government, FD, NBFC | — |
| Listing Status | list | Listed, Unlisted | — |
| Maturity Date | calendar, or "No end date" | 1 Jan 1990 to 31 Dec 2199, and not before the start date when a website gave one | the calendar offers only allowed days |
| Interest Credit Day | number keyboard | 1 to 31, whole; 31 means the last day of a month | "Enter a day from 1 to 31." |
| Secured bond | list | Yes, No | — |

- A wrong input stays in the box with its message, a sign and a red line; it is never cut or rounded without a word. It does not become the own value, and Save (FEAT-021) goes to that box first.
- Other digits than 0 to 9, a minus sign and letters cannot be typed in a number box; pasted text is checked by the same rule.
- The engine checks the same limits again, with the function that FEAT-237 builds for the values of the websites. A value outside the limits is a 400 `validationError` that names the field.
- "Government" typed as Issuer Type does not remove a risk sign: whether a bond counts as a government bond for the signs follows the website and the ISIN.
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
| Fetch of a bond that is already saved with own values | the answer of the lookup carries them, and the boxes show them |
| The form is closed and opened again | stay until the app is closed, like the typed ISIN |
| Save (FEAT-021) | sent with the bond and stored in the same transaction: all or nothing |
| Later Sync, or a Fetch of the saved bond | the merge changes only the website's value and its history; the own value stays |
| After Save, on every page | the own value shows. Next payout, expected interest and maturity reminders are worked out with it. For the credit day of a bought bond the value typed in the Move form still comes first (DBC-34) |
| Risk signs, rating Alerts, "Rating lowered" (DBC-29), the rating audit | use the website's value |
| Remove of the last entry of the bond | cleared, because Remove leaves no trace (DBC-22). A task for FEAT-034 |

### How both values are stored

| Way | Good | Weak |
|---|---|---|
| **A. One JSON column `own_values` on `bond_instrument`**, beside `field_sources` | the website's columns stay as they are, so the merge has 1 column to leave alone; one row is read; a bond has one truth for all its entries; no new table | the database checks only that it is a JSON object; the engine has to check each value |
| B. A table with one row for each own value | the database can check field name, time and link | a new table, a join in every reader, and values of different types in one text column, so they are not checked either |
| C. A JSON column on `bond_position` (the entry at one broker) | the merge never writes that table; Remove deletes the values by itself | two entries of the same bond at two brokers can show two coupons in one company card |
| D. The own value replaces the fact | no new column | the website's value is lost: rules 2 and 3 cannot be kept |

**Recommendation: A**, as text in the units of the columns, for example `{"coupon_percent": 83400, "maturity_on": "noEndDate", "rating": {"grade": "AA", "agency": "icra"}}`. No key means no own value, and an empty column means none at all. A coupon belongs to the bond and not to the broker, so A fits better than C.

- **One place to read:** a view `v_bond_fact` in the same version gives the value that counts for each fact and says whether it is the owner's. The shown rating is worked out by one function of the engine beside it, because the two-year limit depends on today. Every page and calculation reads these two; signs, Alerts and the merge read the website's columns. So no reader can forget the own value.
- **"No end date"** needs a place too: an empty `maturity_on` means "not known". Version 3 adds `has_no_end_date` to `bond_instrument` and `source_snapshot`. The first website in the fixed order that names a date or says "no end date" wins.
- **Database version 3 together with FEAT-237:** `is_unrated`, `has_no_end_date`, `own_values`, the table `instrument_rating`, an empty `last_fetched_at`, and the view. One rebuild, one change request. Existing rows get no own values and keep every value.
- **History: not in `instrument_change`.** That table is the history of what the websites said; each row needs a website, a row is never deleted, and DBC-29 reads "Rating lowered" from it. A typed "AAA" would count there as an upgrade and end a real Danger. Instead Save writes one row of `change_log` for each own value: action `fieldFilled`, the fact, the website's value, the own value, actor `user`. The table allows this today, and Remove deletes it with the entry.
- **Privacy:** own values are the owner's entries. They stay on the phone and in the owner's backup, and the log never holds them.

### Changes of the contract

One change set, together with the ones of FEAT-237 and issue 525 (date of each rating, sign that the agencies differ):
1. `createBond` gets the optional object `ownValues` with the 11 facts, no other key allowed; rating and agency come together or not at all. An official fact beside it is still a 400, so a caller cannot pass an own value off as the website's.
2. `lookupIsin` and `applyLookup` answer with `ownValues` (empty when the bond has none) and `noEndDate`. The facts in the answer stay those of the websites.
3. `Bond`, `BondMaster` and the bond detail give the value that counts, `noEndDate`, and for each own value the website's value. `fieldSources` has the word `user` already.
4. `createBond` has a field `company` today. With `ownValues.company` there are two ways to say the same, so `company` leaves the request. No version of the app sends it yet.

### Dates: can a website say when the bank can pay back first?

I looked only at the saved answers in `apps/backend/tests/fixtures/`.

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
| DBC-39 | facts are filled by a later fetch | add: "or by the owner's own values" (question 3) |
| DBC-24 | entered data is never edited | add: "An own value of a fact can be changed until Save" (question 1) |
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
| WL-C10 | the secured flag with help text | add: "and MAY get an own value, which never removes the sign "Unsecured"." |
| WL-C5 to WL-C10 in `watchlist_psrs_20261126.json` | older words of the same rules | the same new words |
| B10 in `business-rules.csv`, `domain-model.md`, `L4_integrity_rules.md`, `P2_constraints_triggers.md` | official facts written only by the fetch merge | "the website's facts are written only by the fetch merge; `own_values` is written only by Save (Remove empties it); ISIN and issuer link never change". The database triggers of B10 stay |
| `quality-rules.md`, `history-and-audit.md` | official facts only from fetch; kept as fetched | add: "own values are kept apart in `own_values`" |
| Contract `createBond`, also its 400 text | facts come only from the sync and are read-only; sending one is a 400 | "The website's facts come only from the sync. The owner's own values go in `ownValues`; a fact outside it is a 400." |
| Contract `updateBond` | official bond facts are read-only and not in this body | "Neither the website's facts nor own values are in this body" (question 1 can change it) |
| Contract `setListingStatus` | listing status is an official read-only fact | "an own listing status goes in `ownValues`"; it stays deprecated |
| Contract `BondMaster`, `Bond.listingStatus`, `ratingAudit.bondRating` | never user-edited; read-only | "the value that counts; `fieldSources` says whose it is"; `ratingAudit` stays the website's |
| `security-requirements.md`, `security-design.json` (SEC-16, mass assignment) | official facts cannot be written by any caller | "the website's facts cannot be written by any caller; own values are accepted only in `ownValues`, checked field by field" |
| `glossary.csv`: Bond Instrument, BondMaster | fetched, never typed by the user | "The merged facts of one bond from the websites, and beside them the owner's own values"; new terms "Own value" and "Website's value" |
| Inventory FEAT-012 | company, rating and agency are filled and read-only | "… are filled; each can get an own value; the ISIN cannot" |
| Inventory FEAT-014 | issuer type, listing status and maturity date are filled and read-only | "… are filled; each can get an own value; without an end date it reads "No end date"" |
| Inventory FEAT-015, and its widget test TC-1 | credit day is filled and read-only, with help text | "… is filled, with its help text, and can get an own value" |
| Inventory FEAT-017 | the secured value shows; an unknown value never shows as secured | add: "an own value never removes the sign "Unsecured"" |

**New rows for FEAT-240 itself:** feature inventory, feature-component map, back-end coverage, CRUD matrix, build order, RTM, and `watchlist_edit_icon.html` with FE-D-17. Until the first three exist, the spec lint reports one error for this file: the code is not in the inventory.

### Risks

1. **Two values, one mistake.** A page that reads the website's column shows another coupon than the form. The view and a test that no page reads the column directly guard against it.
2. **A wrong own value stays for good** and hides a later correction of the website. The line "Website: …" is the only sign of it on the form; each page that shows an own value has to show it too.
3. **Calculated money.** An own coupon, face value or cycle changes the expected payouts. A typing mistake such as 83.4 for 8.34 is inside the limits.
4. **Form files:** #521 and the issues 523 and 525 change the same ones; building starts after they have landed.

## 12. Impact and launch

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 13. Approval and version history

- **Outline approval:** pending. The Developer approved the picture and four rules on 2026-12-26; this outline waits for the review of t2cx and the answers below.
- **Version history:** 0.1.0 · 2026-12-26 · first plan: header, §1 and §11. Pass 2 waits for the outline approval.

### Decided by the Developer, 2026-12-26

1. Every box with a fetched fact gets a pencil, also an empty one. The ISIN gets none.
2. The own value stays when the same ISIN is fetched again; only the line "Website: …" changes. Another ISIN clears the own values. "Use it" brings the value of the website back.
3. A better rating typed by the owner never switches off a warning: alerts and risk signs use the one of the website.
4. A bond without an end date reads "No end date" instead of "—" (issue 523).

### Questions only the Developer can answer

| No. | Question | Recommendation |
|---|---|---|
| 1 | Can an own value be changed after the bond is saved? DBC-24 says that entered data is never changed. | **Yes, but as a later feature** on the page Bond Detail, with its own picture. In this feature the pencil works until Save. Until the later feature is built, a wrong own value of a watched bond is repaired by Remove and adding it again; of a bought bond it cannot be repaired. |
| 2 | Rule 3 covers a better rating. Does the same hold for "Unsecured" and "At maturity", and what happens when the owner types something worse than the website? | **The worse of the two always counts.** "Secured: Yes" typed by the owner does not remove "Unsecured", and a typed "D" shows the red sign although the website says AA. A warning too much costs a second look, a hidden danger costs money. |
| 3 | Do the pencils also show after "Not Found", "Offline" or "No answer", when no fact came? | **Yes.** The bond can be saved then (DBC-39), and the owner can fill in what is known. The line under it reads "Website: nothing found". |
| 4 | Is the first date on which the company can pay back early wanted as a fact of its own? | **Not in this feature.** None of the saved answers holds such a date (§11, "Dates"). It needs one real answer of a bond that has it, fetched on the phone. |

Questions 1 and 2 of FEAT-237 stay open there; nothing here decides them. Issue 525 was decided on 2026-12-26: two boxes with the weakest rating, and one line with the rating of every agency.
