# Watchlist: Save a bond from the add form

| | |
|---|---|
| Features | FEAT-011 Duplicate-ISIN error banner · FEAT-021 Source Note + Save + chips · FEAT-243 Wait before Save · FEAT-046 Back/Cancel with entry preservation |
| Spec version | 0.2.2 · 2026-12-29 · Draft, PROVISIONAL (final signature at step 6.2) |
| Order | the Developer, 2026-12-27: "All the design is good . lock And complete the watch list." (FE-D-34). One short spec for each feature group |
| Design | `design/frontend/stitch/confirmed/watchlist/watchlist_final_design_v2.7.html` (FE-D-35, FE-D-43, FE-D-44) counts first, for the company names `company_name_colour_blue.html` (FE-D-52), for the cards `watchlist_form_cards.html` (FE-D-40); then `watchlist_page_full.html`, `watchlist_add_form_full.html` |
| Contract | `createBond`, `updateBond`, `lookupIsin` — `contracts/openapi.yaml` |
| Requirements | WL-C13, WL-C14, WL-C38, WL-H6, WL-X5 · DBC-01, DBC-03, DBC-22, DBC-24, DBC-39, DBC-50, DBC-51 |
| Linked requirements | FEAT-243: WL-C38, DBC-50 |
| Drafted by | AI (Claude, helper Builder 2) |

The owner saves a bond with one tap. The app refuses what the company rule forbids, and makes the owner wait before a risky bond is saved. The own values of the pencils have their own spec, `../FEAT-242.md`.

## Rules

- **One rule for every bond** (the Developer, 2026-12-27): "We will have common rules for everything, government, private." The issuer never changes a sign, a wait or a refusal. That an ISIN starts with IN0 to IN4 and that the issuer type reads "Government" stay facts.
- **Order at Save:** a wrong field first (the uppermost one is brought into view with the cursor in it, also when the cursor was there already), then the refusals (same broker, company watched, company bought, ended), then the empty boxes of the groups A, B and C (FEAT-246, `watchlist-final-page.md`), and the wait last. A refused or incomplete bond never makes the owner wait.
- **The wait:** A- or better none; BBB+, BBB and BBB- 15 seconds, orange; BB+ or lower, Unrated and a rating nobody told 30 seconds, red. The endings (CE) and (SO) do not count. The worse of the website's rating and the own rating decides. The old refusal below BBB- is gone.
- **The engine decides again:** the first try carries no confirmation. The engine answers `riskNotConfirmed` with the group, and saves only with a confirmation of the same or a higher group.
- **COMING SOON:** "I already bought this bond" opens nothing until the Portfolio page is built.
- **Five cards (FE-D-40):** the lookup with what was found and the risks, then A, B, C and D, each in the shared card with the grey title band `CardBand`, 24 dp apart. Save, "I already bought this bond", Cancel and the messages at Save stand below the cards. Edit target looks the same (WL-C44, FEAT-242.XC-18).
- **Open, not built:** two bonds of one company that the owner has both bought already (DBC-01). The Developer decides.

## Criteria

| Criterion | What must be true |
|---|---|
| FEAT-011.AC-1 | Given a bond is watched at a broker, when it is saved at the same broker again, then it is refused with ISIN and broker. "Zerodha", "Kite" and "Zerodha-Kite" are one broker; large and small letters do not count. |
| FEAT-011.AC-2 | Given a bond is watched at one broker, when it is saved at another one or without a broker, then it is saved as a second entry. |
| FEAT-011.AC-3 | Given a bond of a company is watched, when another ISIN of that company is saved, then it is refused, by the code in the ISIN or by the name, for every issuer. |
| FEAT-011.AC-4 | Given a bond of the company is bought and not finished, when any bond of it is saved, then it is refused. |
| FEAT-011.AC-5 | Given the maturity date that counts is before today in India, when Save is tapped, then the bond is refused with that day; on the last day it is saved. |
| FEAT-011.AC-6 | Given several reasons hold, when Save is tapped, then one is named, in the order of the rules above. |
| FEAT-011.AC-7 | Given the engine refused, when the form shows it, then a red box above Save names the reason and what to do, it stays when only the cursor moves, and it goes when a value of it changes. The company name in it has its own look (FE-D-52, FEAT-242.XC-24). |
| FEAT-011.AC-8 | Given a website gave a company the name of another watched company, so that it was left out, when Save comes after the raw answers of that day are deleted, then the refusal is the same as on the day of the Fetch. The left-out name stands in the change history of the bond, never as the name of the company, and goes with the bond. |
| FEAT-011.AC-9 | Given a saved bond whose company name no website gave, when "Save changes" gives it an own name of a company with another active bond, then it is refused like at Save (watched or bought) and nothing is written. A name that a website gave decides alone; the same bond at another broker is no clash; a pair that was there before the change never blocks it. A name that was left out (AC-8) counts beside the typed one, here and at Save: it never opens the name of a third company. |
| FEAT-011.AC-10 | Given an active bond whose company name was typed and that no website named, when a Sync or a Fetch brings the same name for a bond of another company, then that name is left out as in AC-8: both bonds stay as they are, nothing else of the answer is lost and the run does not fail. "Ltd", "Limited", "Private" and capitals do not count, the issuer never changes the rule, the same bond at two brokers gets its name, and the order of two Syncs changes nothing. |
| FEAT-021.AC-1 | Given a fetched bond and typed values, when Save is tapped, then the entry stands in the ledger with yield, amount, quantity, broker, note and own values, "Saved to Watchlist" shows, and the form is empty. |
| FEAT-021.AC-2 | Given a value outside its limits, when a save reaches the engine, then it is refused with the name of the field and nothing is stored. |
| FEAT-021.AC-3 | Given a saved bond, when "Save changes" is tapped, then only what was sent changes, an emptied field is emptied, a version that is no longer the newest changes nothing, and a bought bond cannot be changed. |
| FEAT-021.AC-4 | Given no Fetch yet, or a wrong field, when Save is tapped, then nothing is sent, the reason shows, and the cursor stands in the first wrong field. The note has at most 200 characters. |
| FEAT-021.AC-5 | Given the form shows a bond that ended, when the owner looks at Save, then it cannot be tapped. |
| FEAT-021.AC-6 | Given the form, when "I already bought this bond" is tapped, then nothing happens; it reads COMING SOON. |
| FEAT-021.XC-1 | Given a double tap on Save, or two calls with one key, then the bond is saved once. |
| FEAT-021.XC-2 | Given the bond was cleaned up between Fetch and Save, when Save is tapped, then it is found by its ISIN inside the same write and saved. The form asks for a new Fetch when its Fetch is older than 23 hours. |
| FEAT-021.XC-3 | Given a Fetch and a Save at the same moment, then neither loses a value. |
| FEAT-021.XC-4 | Given a write fails, then nothing of it is left, and the same key can try again. |
| FEAT-021.XC-5 | Given an ISIN with a wrong check digit, then it can be saved and removed. |
| FEAT-021.XC-6 | Given no website answers, when the owner typed all needed boxes, then the bond can still be saved; with an empty box it is refused and the box is named (FE-D-35). |
| FEAT-021.XC-7 | Given a refusal, then the log names no ISIN, company or value. |
| FEAT-243.AC-1 | Given a rating, when the group is asked for, then it follows the table of the rules, for every issuer. |
| FEAT-243.AC-2 | Given a rating of a website and an own one, then the worse one decides, and an unknown rating of the website is not healed by an own one. |
| FEAT-243.AC-3 | Given a save without a confirmation, or with one of a lower group, when it reaches the engine, then it is refused with group, seconds and rating, whatever way the input came. |
| FEAT-243.AC-4 | Given a saved risky bond, when it is changed, then there is no wait. |
| FEAT-243.AC-5 | Given a risky bond, when Save is tapped, then a window names the rating and what it means, a ring and a grey button count the seconds, and at 0 the button reads "I understand, save anyway". Nothing is saved by itself. |
| FEAT-243.AC-6 | Given the window, when Go back is tapped, then the form can be used, the countdown goes on inside the Save button, and at 0 a tap on Save asks for the confirmation without a second wait. "I already bought this bond" stays in its place all the time. |
| FEAT-243.AC-7 | Given a wait runs, when another ISIN is fetched, then it ends; a worse group starts a new full wait; a better own rating changes nothing. |
| FEAT-243.AC-8 | Given a wait runs, when the app or the form is left, then it ends and the next Save starts the full time; turning the phone keeps it; Android Back is Go back. |
| FEAT-243.AC-9 | Given the wait is over and the save fails, when Try again is tapped, then there is no second wait; a rating that fell meanwhile asks again with its own wait. |
| FEAT-243.AC-10 | Given a bond without an end date, by a website or by the owner, when it is saved for the first time, then it waits 30 seconds with every rating, and the red window is named "High risk bond: No end date"; an own date does not take the wait of the website's "No end date" away; Save changes has no wait. |
| FEAT-243.XC-1 | Given the window, then its texts have a contrast of at least 4.5:1. The words for TalkBack are retired (2026-12-28, the Developer). |
| FEAT-243.XC-2 | Given 320 dp and letters at 200 percent, then nothing is cut and Go back can be reached. |
| FEAT-046.AC-1 | Given typed values, when Cancel or another tab is tapped, then all of them are there when the form opens again. Only a save, or the cross for the facts, empties them. |
| FEAT-046.AC-2 | Given Edit target is open, when Android Back or Cancel is tapped, then the Details show; when the tab LEDGER is tapped, then the ledger shows. Nothing is saved, the values of the add form are untouched, and the changed values are there when Edit target of this bond opens again, until they are saved or the bond is removed. |

## Test cases

Each one runs with every commit. The words are the name of the test. A test with TalkBack in its name still runs; only touch size and contrast in it are required.

| Test case | Criterion | What the test shows | Where |
|---|---|---|---|
| FEAT-011.TC-1 | AC-1 | the same bond at the same broker is refused | engine |
| FEAT-011.TC-2 | AC-1 | the names of one broker count as one | engine |
| FEAT-011.TC-3 | AC-2 | the same bond at a second broker and without one is allowed | engine |
| FEAT-011.TC-37 | AC-2 | the last own value taken away is told | app |
| FEAT-011.TC-38 | AC-2 | a second broker without own values takes them away | engine |
| FEAT-011.TC-4 | AC-3 | another bond of the company is refused for every issuer | engine |
| FEAT-011.TC-5 | AC-3 | one company with two codes is found by its name | engine |
| FEAT-011.TC-6 | AC-3 | an own company name counts only when no website gave one | engine |
| FEAT-011.TC-7 | AC-4 | a bought bond of the company is refused and a finished one is not | engine |
| FEAT-011.TC-8 | AC-5 | an ended bond is refused the last day is not | engine |
| FEAT-011.TC-9 | AC-5 | the maturity date that counts decides | engine |
| FEAT-011.TC-10 | AC-6 | the refusals come in one order and the risk is last | engine |
| FEAT-011.TC-11 | AC-8 | the left out name counts after the raw answers are gone | engine |
| FEAT-011.TC-12 | AC-8 | the code of the ISIN counts after the raw answers are gone | engine |
| FEAT-011.TC-13 | AC-8 | a name that a Sync left out counts for the next bond | engine |
| FEAT-011.TC-14 | AC-8 | a left out name is kept once and goes when it is free | engine |
| FEAT-011.TC-15 | AC-8 | two websites with names of two watched companies | engine |
| FEAT-011.TC-16 | AC-9 | the name of a watched company is refused | engine |
| FEAT-011.TC-17 | AC-9 | the name of a bought company is refused until it is finished | engine |
| FEAT-011.TC-18 | AC-9 | a free name and back to the old one | engine |
| FEAT-011.TC-19 | AC-9 | the name of a website decides alone | engine |
| FEAT-011.TC-20 | AC-9 | a pair from before never blocks a change | engine |
| FEAT-011.TC-21 | AC-9 | the same bond at two brokers is no clash | engine |
| FEAT-011.TC-22 | AC-9 | a name that is taken away is a missing box | engine |
| FEAT-011.TC-23 | AC-9 | a name left out never opens the name of another company | engine |
| FEAT-011.TC-24 | AC-9 | with a name left out a free name and the own company stay open | engine |
| FEAT-011.TC-25 | AC-9 | at Save a typed name counts beside the one left out | engine |
| FEAT-011.TC-26 | AC-10 | a Sync never gives the typed name of another bond | engine |
| FEAT-011.TC-27 | AC-10 | two government bonds follow the same rule | engine |
| FEAT-011.TC-28 | AC-10 | the order of the two Syncs changes nothing | engine |
| FEAT-011.TC-29 | AC-10 | the same bond at two brokers gets its name | engine |
| FEAT-011.TC-30 | AC-10 | a typed name counts for a bought bond until it is finished | engine |
| FEAT-011.TC-31 | AC-7 | the refusals stand above Save | app |
| FEAT-011.TC-32 | AC-7 | every refusal of the engine | app |
| FEAT-011.TC-33 | AC-5 | the date that counts switches Save off or on, the red sign stays by the website | app |
| FEAT-011.TC-34 | AC-9 | Save changes shows the refusals of the company | app |
| FEAT-011.TC-35 | AC-10 | beside a website name the typed one does not count | engine |
| FEAT-011.TC-36 | AC-10 | a Fetch in the add form leaves the typed name out too | engine |
| FEAT-021.TC-1 | AC-1 | save stores the entry with all fields of the owner | engine |
| FEAT-021.TC-2 | AC-1 | save works after a fetch that found nothing and without a fetch | engine |
| FEAT-021.TC-3 | AC-1 | empty texts and control signs never reach the database | engine |
| FEAT-021.TC-4 | AC-2 | a value outside the limits stores nothing | engine |
| FEAT-021.TC-5 | AC-2 | a body that is no object is refused | engine |
| FEAT-021.TC-6 | AC-2 | another kind of body is 415 and no nonce is 401 | engine |
| FEAT-021.TC-7 | XC-1 | a double tap saves once | engine |
| FEAT-021.TC-8 | XC-1 | two taps with two keys save once too | engine |
| FEAT-021.TC-9 | XC-2 | a bond cleaned up between fetch and save is saved by its isin | engine |
| FEAT-021.TC-10 | XC-3 | fetch and save at the same moment lose nothing | engine |
| FEAT-021.TC-11 | XC-4 | a failed write leaves nothing and the same key tries again | engine |
| FEAT-021.TC-12 | XC-5 | a wrong check digit can be saved and removed | engine |
| FEAT-021.TC-13 | XC-6 | no website answers and the bond can still be saved | engine |
| FEAT-021.TC-14 | AC-3 | save changes changes only what was sent | engine |
| FEAT-021.TC-15 | AC-3 | the same values again write nothing | engine |
| FEAT-021.TC-16 | AC-3 | a stale version and an unknown entry change nothing | engine |
| FEAT-021.TC-17 | AC-3 | a broker that is taken is refused and an ended bond can be edited | engine |
| FEAT-021.TC-18 | AC-3 | a bought bond can no longer be edited | engine |
| FEAT-021.TC-19 | XC-7 | a refusal names no bond in the log | engine |
| FEAT-021.TC-20 | AC-3 | an old second bond of the company does not block a change | engine |
| FEAT-021.TC-31 | AC-1 | everything typed is saved, the form empties | app |
| FEAT-021.TC-32 | AC-4 | Save before a Fetch says what to do | app |
| FEAT-021.TC-33 | AC-4 | a wrong field is shown first | app |
| FEAT-021.TC-34 | XC-1 | a double tap saves once | app |
| FEAT-021.TC-35 | AC-5 | an ended bond cannot be saved | app |
| FEAT-021.TC-36 | AC-6 | later parts are switched off | app |
| FEAT-021.TC-37 | AC-1 | Save sends only what the owner gave | app |
| FEAT-021.TC-38 | XC-2 | a Fetch of yesterday is asked again and the typed values stay | app |
| FEAT-243.TC-1 | AC-1 | the rating decides the wait for every bond | engine |
| FEAT-243.TC-2 | AC-1 | no rating is high for every bond | engine |
| FEAT-243.TC-3 | AC-2 | the worse of website and own rating counts | engine |
| FEAT-243.TC-4 | AC-3 | a lower confirmation does not open a higher risk | engine |
| FEAT-243.TC-5 | AC-4 | a change of a saved bond needs no wait | engine |
| FEAT-243.TC-6 | AC-10 | a bond without an end date is high with every rating | engine |
| FEAT-243.TC-7 | AC-10 | the own no end date counts and a date does not | engine |
| FEAT-243.TC-8 | AC-10 | a low rating alone names no end date | engine |
| FEAT-243.TC-11 | AC-1 | which rating asks for which wait | app |
| FEAT-243.TC-12 | AC-2 | the worse of the website and the owner counts | app |
| FEAT-243.TC-13 | AC-1 | one rule for a government bond | app |
| FEAT-243.TC-14 | AC-5 | the orange window counts 15 seconds | app |
| FEAT-243.TC-15 | AC-5 | the red windows count 30 seconds | app |
| FEAT-243.TC-16 | AC-6 | Go back: the button counts on, no second wait | app |
| FEAT-243.TC-17 | AC-7 | another ISIN ends the wait | app |
| FEAT-243.TC-18 | AC-7 | a worse own rating waits anew, a better one not | app |
| FEAT-243.TC-19 | AC-8 | leaving the app or the form ends the wait | app |
| FEAT-243.TC-20 | AC-8 | turning the phone and Back | app |
| FEAT-243.TC-21 | AC-9 | Try again after the wait has no wait | app |
| FEAT-243.TC-22 | AC-9 | a rating that fell meanwhile asks again | app |
| FEAT-243.TC-23 | XC-1 | TalkBack words of the window | app |
| FEAT-243.TC-24 | XC-2 | 320 dp and letters at 200 percent | app |
| FEAT-243.TC-25 | AC-3 | the engine asks for the confirmation | app |
| FEAT-243.TC-26 | AC-6 | the box under Save stays during the wait | app |
| FEAT-243.TC-27 | AC-10 | a bond without an end date waits 30 seconds | app |
| FEAT-243.TC-28 | AC-10 | the window of a bond without an end date | app |
| FEAT-046.TC-1 | AC-1 | Cancel and a tab keep what was typed | app |
| FEAT-046.TC-2 | AC-2 | Back leaves Edit target, the add form stays | app |
| FEAT-046.TC-3 | AC-2 | Edit target has the tabs and keeps its values | app |
