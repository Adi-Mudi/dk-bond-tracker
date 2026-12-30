# Watchlist: ISIN, share, needed boxes, months left, liquidity and sources

| | |
|---|---|
| Features | FEAT-244 ISIN tag and Copy · FEAT-245 Share a watched bond · FEAT-246 Needed boxes before Save · FEAT-247 Months left and payouts · FEAT-248 Liquidity · FEAT-249 Two risk signs: Can end early, Paid last · FEAT-250 Where the facts come from |
| Spec version | 0.4.0 · 2026-12-30 · Draft, PROVISIONAL (final signature at step 6.2) |
| Order | the Developer, 2026-12-27: "lock  the design, start the building, then proceed the sequence." (FE-D-35), and the download of the trading days (FE-D-36) |
| Design | `design/frontend/stitch/confirmed/watchlist/watchlist_final_design_v2.7.html` |
| Contract | `getWatchMonths`, `getLiquidity`, `lookupIsin`, `getBonds`, `getWatchDetail`, `createBond`, `updateBond` — `contracts/openapi.yaml` |
| Requirements | WL-C24, WL-C39, WL-C40, WL-C41, WL-C42, WL-C43, WL-C46, WL-F5, WL-F6 · DBC-39, DBC-51, DBC-52, DBC-55 · DS-04, DS-05, DS-06 · ILF-10, LIQ-01 to LIQ-04 |
| Linked requirements | FEAT-244: WL-C39 · FEAT-245: WL-F5 · FEAT-246: WL-C40, DBC-39, DBC-51 · FEAT-247: WL-C41 · FEAT-248: WL-C42, DS-04, DS-05, DBC-52, DBC-55 · FEAT-249: WL-C43 · FEAT-250: WL-F6 |
| Drafted by | AI (Claude, helpers Builder 2 and Builder 4) |

The owner sees on one page what a bond is, how long it binds the money, how easily it can be sold and what can go wrong, and can tell a friend about it without telling the own money. Undo after Dismiss stands in `watchlist-ledger.md`.

## Rules

- **Order at Save:** a wrong field, then the refusals (ended, watched, bought), then the empty boxes, then the wait of 15 or 30 seconds, then saved. "Save changes" checks the empty boxes and the company of a changed name (FEAT-011 AC-9), and has no wait; an ended bond can still be changed, as the contract says.
- **What counts as full:** Unrated, with None as its agency; "No end date"; the credit day of a bond that pays at maturity; a coupon of 0. A rating that no website tells, or that all withdrew, counts as "Not known" when a website knows the bond; the wait of 30 seconds stands before its Save. The asset cover may stay not known. Liquidity is never needed.
- **No guess of the credit day:** Interest Credit Day is the owner's value or the one of a website (DBC-34). Without one it is a missing fact like every other: empty in the form, a dash in Details, left out in Share. Only the next interest date may be worked out, and it says "(estimated)". DBC-28, as changed on 2026-12-26, replaces the part of FE-S-33 that showed the day of that date.
- **What is shared:** the facts, the risk signs, and every broker with its yield, the best first. Never Target Invested, Planned Quantity, Source Note, liquidity or volume, and no website is named as the source of a fact (FE-D-37). A rating agency stands with its rating, and a broker stands because the owner typed it. Liquidity and volume differ from chapter 7 of the board, by order of the Developer (FE-D-36).
- **The trading days of NSE:** 30 files for the first time, later one for each new day. One file at a time, 10 seconds between two files, 60 seconds after every 10. The time of the last file is kept when the app is closed: the first file after a new start waits until 60 seconds after it, and the box says that NSE is read. The numbers stand in `source.json` of the NSE engine. When NSE refuses, the reading stops and tries no way around it.
- **Nothing automatic:** only a tap on Fetch or Sync starts or goes on with a reading, and it ends when the app is closed. Auto-fetch in Settings stays COMING SOON.
- **No end date (FE-D-44)** is a high risk sign, red, the first after Rating lowered; the own value counts too. It does not make the bond Danger in the ledger.
- **No coupon and deep discount (FE-D-44):** a coupon of 0 is stored as 0 and reads "No coupon". "Deep discount" needs the words of a website (NSDL, Bond Central, India Bond Info) and a coupon above 0; it is never worked out from the number.
- **One rule for every bond,** government and private alike.
- **COMING SOON:** Interest you will get, Compare brokers, Coupon can change.
- **Not built:** a sign for money that comes back in parts (the Developer took it out).

## Criteria

| Criterion | What must be true |
|---|---|
| FEAT-244.AC-1 | Given an ISIN shows in the ledger, in Details, in the menu, in Remove or in the form, then it has the same colour pair everywhere. |
| FEAT-244.AC-2 | Given the copy sign, when it is tapped, then the ISIN is in the clipboard, a tick shows for 3 seconds, and "ISIN copied" is told. |
| FEAT-244.AC-3 | Given the window Remove, then it has no copy sign, and a pasted ISIN is refused. |
| FEAT-244.XC-1 | Retired 2026-12-28 by the Developer: the owner is the only user and does not use it. Before: Given TalkBack, then the sign is a button that names the ISIN, and the tick is read out. |
| FEAT-244.XC-2 | Given a company with one or two brokers, then its card is not higher than the one before: 241 and 402 dp. |
| FEAT-245.AC-1 | Given a watched bond, when it is shared, then the text holds name, ISIN, risk signs, facts, brokers, the day, the advice to check, and the link of the app; no website is named as the source of a fact. A rating that is not known is told as a risk sign, and so is a rating of BB+ or lower of another agency that is worse than the shown one. |
| FEAT-245.AC-2 | Given a bond with amount, quantity, note and liquidity, when it is shared, then none of them is in the text or in the picture; Hide amounts changes nothing. |
| FEAT-245.AC-3 | Given own values, when the bond is shared, then each is marked "typed by the sender"; an own rating that is better than the one of the website is not sent. |
| FEAT-245.AC-4 | Given no broker, one or two, then each stands with its yield, the best first; without a broker the yield stands among the facts. |
| FEAT-245.AC-5 | Given the share sign on the card or in Details, when it is tapped, then the owner first sees what the other person gets; only "Share picture and text" opens the share window of the phone, and Cancel sends nothing. |
| FEAT-245.XC-1 | Given a bond of which little is known, or one that ended, then only what is known is sent, with the line of the ended bond. |
| FEAT-245.XC-2 | Given a double tap, then the bond is shared once. |
| FEAT-245.XC-3 | Given the phone cannot share, then "Sharing did not work. Try again." shows and the window stays open. |
| FEAT-245.XC-4 | Given the bond cannot be read, then nothing can be sent and Try again shows. |
| FEAT-245.XC-5 | Given long names, 320 dp and letters at 200 percent, then nothing is cut and the picture keeps its own size. |
| FEAT-245.XC-6 | Given the preview, then the contrast is at least 4.5:1. The words for TalkBack are retired (2026-12-28, the Developer). |
| FEAT-246.AC-1 | Given a box of A, B or C is empty, when Save is tapped, then nothing is saved, the box turns red with "Needed", and a red box above Save names all of them in the order of the form; when Expected Yield is empty, the page goes to its box, and the box keeps its place. |
| FEAT-246.AC-2 | Given an answer of the list "What counts as full", then its box is full; an agency is needed with every known rating. |
| FEAT-246.AC-3 | Given several reasons, then a refusal comes first, then the empty boxes, then the wait; a filled box leaves the list at once. |
| FEAT-246.AC-4 | Given a saved bond, when "Save changes" is tapped, then the same check runs, without a wait. |
| FEAT-246.AC-5 | Given a bond saved before with empty boxes, then it stays, an orange line names them, and "Fill in" opens its form; another broker of it needs all boxes. |
| FEAT-246.AC-6 | Given a full bond, when a Sync brings less, then no box gets empty. |
| FEAT-246.AC-7 | Given a bond that pays in a cycle and no credit day from a website or the owner, then the form, the card, Details and Share show none, Save asks for it, and a typed day counts even when it equals the day of the estimated next interest; a bond saved before keeps its orange line; "At maturity" is full. |
| FEAT-246.XC-1 | Given no website knows the bond, then all twelve boxes can be typed, and the bond is saved. |
| FEAT-246.XC-2 | Given empty boxes with "Needed", then the contrast is at least 4.5:1. The words for TalkBack are retired (2026-12-28, the Developer). |
| FEAT-246.XC-3 | Given 320 dp and letters at 125 or 200 percent, then nothing is cut. |
| FEAT-247.AC-1 | Given an end date, then the whole months are counted by the day in India, also at the end of a month and on 29 February; under one month the days, on the last day "Ends today"; orange from 90 days; "No end date" in red for a bond without one; no tag when nothing is known. |
| FEAT-247.AC-2 | Given payout cycle, credit day and end date, then the payments left and the next interest date show; a bond that pays only at the end, also one with a coupon of 0, has "No interest until maturity" and "Paid once: 30 Sep 2028" in orange (FE-D-46). |
| FEAT-247.AC-3 | Given the form, when a date, cycle or credit day is typed, then the box follows without a Fetch; a wrong value is refused. |
| FEAT-247.AC-4 | Given one bond, then card, form and Details show the same number. |
| FEAT-247.AC-5 | Given a bond that ended, then its tag is Ended, before Danger. |
| FEAT-247.XC-1 | Given the engine does not answer, then the last number stays or the box is empty, and the form can be used. |
| FEAT-248.AC-1 | Given nothing is stored, when a reading starts, then it asks for 30 trading days, the newest first. |
| FEAT-248.AC-2 | Given a reading, then one file is asked at a time, with the pauses of the rules, also after the app was closed, as a browser would and with nothing of the owner; a stored day is never asked again. |
| FEAT-248.AC-3 | Given all days are stored, then nothing is asked until a new trading day is out. |
| FEAT-248.AC-4 | Given a stop after 12 files, then the next tap goes on with the missing ones; a fault is tried again twice, after 30 and after 60 seconds (each a fifth more or less); a file with a changed layout stores nothing. |
| FEAT-248.AC-5 | Given a holiday or a file that is not out yet, then it is no day without trades; the newest 3 days are asked again at the next tap; a day never asked cuts the row. |
| FEAT-248.AC-6 | Given NSE answers 401, 403 or 429, or a block page, then the reading stops at once and waits as long as NSE says, at most 30 days, else 24 hours. |
| FEAT-248.AC-7 | Given two taps at once, then there is one reading. |
| FEAT-248.AC-8 | Given a file, then only bonds are kept, and two series of one bond count together. |
| FEAT-248.AC-9 | Given the stored days, then they stand apart from the bonds and do not tell what the owner looked up. |
| FEAT-248.AC-10 | Given no tap, then nothing is read; a Fetch answers first and starts or joins the reading, a Sync too, also with three ISINs; without internet the stored days answer; a refusal never makes Sync red; every stored bond has an answer. |
| FEAT-248.AC-11 | Given 15, 14, 5, 4, 1 and 0 days with trades, then the grade is Liquid, Active, Active, Thin, Thin and No trades, each with word and colour; No trades is red in the box, the tag, the note, the window and on the row, is no risk sign and gives no wait. |
| FEAT-248.AC-12 | Given fewer than 30 days, then the box says how many are read and gives no grade: "12 of 30 days read. Tap Fetch or Sync to go on." |
| FEAT-248.AC-13 | Given a reading runs, then the box shows its progress and fills itself; Save does not wait for it. |
| FEAT-248.AC-14 | Given 30 days, when More is tapped in the Add form, then a window shows last trade and price, bonds, value, trades, the average of a day with trades, the last 5 days with trades, and what it means. |
| FEAT-248.AC-15 | Given a planned quantity, then the window says "Small quantity for this bond" in green or, above the average of a day with trades, "Large quantity for this bond" in orange, with the days with trades and the average; an equal one is small. |
| FEAT-248.AC-16 | Given a saved bond, then its card shows the grade and Details the whole box, and a Sync reads both again. |
| FEAT-248.AC-17 | Given a saved bond, when its Details open, then last price, the average of a day with trades, the latest days, what it means and the day of NSE stand under Liquidity without More, and the message of AC-15 stands in group D under Value per unit; it is missing without a planned quantity, without trades and for an ended bond (FE-D-50). |
| FEAT-248.XC-1 | Given the clock of the phone was set back, then no pause gets longer than it was and no day is lost. |
| FEAT-248.XC-2 | Given the phone is full, then only the reading ends. |
| FEAT-248.XC-3 | Given a broken trade, then the database refuses it. |
| FEAT-248.XC-4 | Given a reading runs, when another ISIN is fetched or the bond is saved, then the box answers for the new ISIN and the reading goes on. |
| FEAT-248.XC-5 | Given a bond without any trade, then the window says that the money may be bound until the end. |
| FEAT-248.XC-6 | Given the engine does not answer, then the box says "Not checked yet", and all else works. |
| FEAT-248.XC-7 | Given 320 dp and letters at 200 percent, then nothing is cut. |
| FEAT-248.XC-8 | Given the box Liquidity, then every target is at least 48 dp, and the contrast is at least 4.5:1. The words for TalkBack are retired (2026-12-28, the Developer). |
| FEAT-248.XC-9 | Given a reading was given up, then its day, its tries, a fixed code and the time are kept without an ISIN until the next good reading; given it makes no step for 240 seconds, then it counts as dead and asks for nothing more. |
| FEAT-249.AC-1 | Given a website names a call option, then the orange sign "Can end early" shows with the first day, in form and Details, and is counted; only the words of a website make it. |
| FEAT-249.AC-2 | Given a website calls the bond subordinated or perpetual, then the sign "Paid last" shows and is counted: orange for a subordinated bond, red for a perpetual one. |
| FEAT-249.AC-3 | Given one website warns and another is silent, then the sign stays. |
| FEAT-249.AC-4 | Given a website or the owner says that the bond has no end date, then the red sign "No end date" stands first, or right after Rating lowered, is counted, has its sentence, and the Maturity Date box is red. |
| FEAT-249.AC-5 | Given a coupon of 0, of a website or of the owner, then the orange box reads "No coupon" with the sentence of a zero coupon bond and its date, or "when the bond ends" without a date; the pencil shows 0. |
| FEAT-249.AC-6 | Given a website calls the bond a deep discount bond and its coupon is above 0, then the orange Coupon box says so in form, Details and share, and silence later keeps it; a low coupon alone says nothing; a bond saved before says nothing until the next Fetch or Sync. |
| FEAT-249.AC-7 | Given a secured bond of which no website tells the assets, then "Asset details not known." is orange. |
| FEAT-249.XC-1 | Given no day is named, or the bond is perpetual, then the sentence says so. |
| FEAT-249.XC-2 | Given no website says it, then there is no sign. |
| FEAT-250.AC-1 | Given Details, then a line counts the websites and names the day of the last Fetch; More lists each fact with its website, an own value as "You typed this", and the day of an older fact. |
| FEAT-250.AC-2 | Given Details, then Interest you will get, Compare brokers and Coupon can change stand in one card as COMING SOON. |
| FEAT-250.XC-1 | Given 320 dp and letters at 200 percent, then nothing is cut, and More stands at the right end, also when its text takes two lines. |
| FEAT-250.XC-2 | Given no website is known, then the line is not there. |

## Test cases

Each one runs with every commit. The words are the name of the test. A test with TalkBack in its name still runs; only touch size and contrast in it are required. No test calls NSE or a website: they read saved answers, and the pauses are proven with a false clock.

| Test case | Criterion | What the test shows | Where |
|---|---|---|---|
| FEAT-244.TC-1 | AC-1, AC-2 | a tap copies the ISIN, the tick stays 3 seconds | app |
| FEAT-244.TC-2 | AC-1 | one look in the ledger, Details, menu and Remove | app |
| FEAT-244.TC-3 | AC-1 | the ISIN in the form has the look too | app |
| FEAT-244.TC-4 | AC-3 | a pasted ISIN does not remove | app |
| FEAT-244.TC-5 | XC-1 | Copy with TalkBack | app |
| FEAT-244.TC-6 | XC-2 | a card is not higher than before | app |
| FEAT-245.TC-1 | AC-1 | the full text | app |
| FEAT-245.TC-2 | AC-2 | never the amounts, the quantity, the note or the liquidity | app |
| FEAT-245.TC-3 | AC-3 | own values are marked, a better rating stays here | app |
| FEAT-245.TC-4 | AC-4 | no broker, one and two | app |
| FEAT-245.TC-5 | XC-1 | a bond of which little is known, and an ended one | app |
| FEAT-245.TC-6 | AC-5 | seen first, then the picture and the text | app |
| FEAT-245.TC-7 | AC-5 | Cancel sends nothing, also from Details | app |
| FEAT-245.TC-8 | XC-2 | a double tap shares once | app |
| FEAT-245.TC-9 | XC-3 | the phone cannot share | app |
| FEAT-245.TC-10 | AC-2 | Hide amounts changes nothing | app |
| FEAT-245.TC-11 | XC-4 | the bond could not be read | app |
| FEAT-245.TC-12 | XC-5 | long names, 320 dp, letters at 200 percent | app |
| FEAT-245.TC-13 | XC-6 | TalkBack, touch and contrast | app |
| FEAT-245.TC-14 | XC-3 | a phone without the call | app |
| FEAT-245.TC-15 | AC-1 | no website is named, in the text and in the picture | app |
| FEAT-245.TC-16 | AC-1 | a rating that is not known is told, in the text and in the picture | app |
| FEAT-245.TC-17 | AC-3 | a typed company name is marked | app |
| FEAT-245.TC-18 | AC-1 | every risk sign stands in the share | app |
| FEAT-245.TC-19 | AC-3 | every own value is marked | app |
| FEAT-245.TC-20 | AC-1 | the rating that counts, and a worse one of another agency | app |
| FEAT-245.TC-21 | AC-1 | a high-risk rating of another agency, when the shown rating is not known or typed as Unrated | app |
| FEAT-245.TC-22 | AC-1 | a coupon of 0 or a very low one is explained | app |
| FEAT-246.TC-1 | AC-1 | without a website every box is missing and nothing is stored | engine |
| FEAT-246.TC-2 | AC-1 | twelve typed boxes save a bond that no website knows | engine |
| FEAT-246.TC-3 | AC-1 | each box that the websites leave empty is named | engine |
| FEAT-246.TC-4 | AC-1 | an unknown listing is an empty box | engine |
| FEAT-246.TC-5 | AC-2 | unrated no end date at maturity and a coupon of 0 are full | engine |
| FEAT-246.TC-6 | AC-3 | the order of the refusals | engine |
| FEAT-246.TC-7 | AC-4 | save changes uses the same check without a wait | engine |
| FEAT-246.TC-8 | AC-5 | a bond saved before stays and says what is missing | engine |
| FEAT-246.TC-9 | AC-5 | a second broker of an incomplete bond needs all boxes | engine |
| FEAT-246.TC-10 | AC-6 | a sync never empties a box | engine |
| FEAT-246.TC-11 | AC-2 | a rating not known is full and waits 30 seconds | engine |
| FEAT-246.TC-12 | AC-2 | the rating of another agency counts when one withdrew | engine |
| FEAT-246.TC-13 | AC-2 | an own rating counts when the websites withdrew theirs | engine |
| FEAT-246.TC-14 | AC-2 | a sync that withdraws the rating leaves nothing missing | engine |
| FEAT-246.TC-15 | AC-2 | a second broker of a typed bond still needs a rating | engine |
| FEAT-246.TC-31 | AC-1 | the twelve boxes | app |
| FEAT-246.TC-32 | AC-2 | answers that count as full | app |
| FEAT-246.TC-33 | AC-1, AC-3 | the empty boxes turn red and are named | app |
| FEAT-246.TC-34 | XC-1 | no website knows the bond: twelve boxes | app |
| FEAT-246.TC-35 | AC-2 | Unrated fills Rating and Agency | app |
| FEAT-246.TC-36 | AC-5 | an older bond stays, Fill in opens its form | app |
| FEAT-246.TC-37 | XC-2 | TalkBack, touch and contrast | app |
| FEAT-246.TC-38 | AC-1 | red border on the empty box | app |
| FEAT-246.TC-39 | XC-3 | 320 dp and letters at 200 percent | app |
| FEAT-246.TC-40 | XC-3 | 320 dp and letters at 125 percent | app |
| FEAT-246.TC-41 | AC-1 | Coupon keeps its height beside Needed | app |
| FEAT-246.TC-41 | AC-1 | a value the app does not know is an empty box | app |
| FEAT-246.TC-42 | AC-7 | the day of the end date is no credit day on card and Details | engine |
| FEAT-246.TC-43 | AC-7 | Save asks for the day that no website names | engine |
| FEAT-246.TC-44 | AC-7 | a bond that pays at maturity needs no day | engine |
| FEAT-246.TC-45 | AC-7 | an empty box beside an estimated date; the same day typed counts | app |
| FEAT-246.TC-46 | AC-7 | Details shows a dash | app |
| FEAT-246.TC-47 | AC-7 | Share leaves it out; a typed day is marked | app |
| FEAT-246.TC-48 | AC-1 | Save goes to the empty Expected Yield | app |
| FEAT-246.TC-49 | AC-1 | another empty box does not move the page | app |
| FEAT-246.TC-50 | AC-1 | an unknown listing is a box to fill | app |
| FEAT-247.TC-1 | AC-1 | whole months also at the end of a month | engine |
| FEAT-247.TC-2 | AC-1 | every day of four years counts down by at most one | engine |
| FEAT-247.TC-3 | AC-1 | orange from 90 days | engine |
| FEAT-247.TC-4 | AC-1 | today is the last day and yesterday has ended | engine |
| FEAT-247.TC-5 | AC-1 | no end date and no date at all | engine |
| FEAT-247.TC-6 | AC-2 | the payments that are left | engine |
| FEAT-247.TC-7 | AC-2 | a coupon of 0 pays no interest | engine |
| FEAT-247.TC-8 | AC-3 | the open form counts the typed values on the stored facts | engine |
| FEAT-247.TC-9 | AC-3 | a wrong typed value is 400 | engine |
| FEAT-247.TC-10 | AC-4 | card details and form show one number | engine |
| FEAT-247.TC-11 | AC-5 | an ended bond is matured before it is in danger | engine |
| FEAT-247.TC-31 | AC-1 | the tag: months, days, today, no end | app |
| FEAT-247.TC-32 | AC-2 | the payout box in every state | app |
| FEAT-247.TC-33 | AC-3 | the form follows live | app |
| FEAT-247.TC-34 | XC-1 | the engine does not answer | app |
| FEAT-247.TC-35 | AC-4 | on the card and in Details | app |
| FEAT-247.TC-36 | AC-2 | zero coupon: the same two orange lines | app |
| FEAT-248.TC-1 | AC-1 | a first reading takes 30 days the newest first | engine |
| FEAT-248.TC-2 | AC-2 | the pauses between the files | engine |
| FEAT-248.TC-3 | AC-2 | the headers of a browser and nothing of the owner | engine |
| FEAT-248.TC-4 | AC-2 | stored days are never asked again | engine |
| FEAT-248.TC-5 | AC-3 | a new trading day is asked when it is out | engine |
| FEAT-248.TC-6 | AC-4 | after 12 files the next start goes on | engine |
| FEAT-248.TC-7 | AC-4 | a fault is tried again twice and leaves the rest | engine |
| FEAT-248.TC-8 | AC-4 | one fault and then a good file goes on | engine |
| FEAT-248.TC-9 | AC-4 | a changed file stores nothing and is not tried again | engine |
| FEAT-248.TC-10 | AC-5 | a holiday is no day without trades | engine |
| FEAT-248.TC-11 | AC-5 | a missing new file is asked again and an old one not | engine |
| FEAT-248.TC-12 | AC-5 | without any file it stops after five | engine |
| FEAT-248.TC-13 | AC-6 | when nse refuses nothing is asked until the pause is over | engine |
| FEAT-248.TC-14 | XC-1 | a clock set back makes no endless pause | engine |
| FEAT-248.TC-15 | XC-1 | a clock set back keeps the days | engine |
| FEAT-248.TC-16 | AC-7 | two taps at once make one reading | engine |
| FEAT-248.TC-17 | XC-2 | a full phone ends only the reading | engine |
| FEAT-248.TC-18 | AC-8 | shares and funds are not kept and two series are one bond | engine |
| FEAT-248.TC-19 | AC-9 | the days are apart from the bonds of the owner | engine |
| FEAT-248.TC-20 | AC-2 | the numbers and the address stand in the source file | engine |
| FEAT-248.TC-21 | XC-3 | the database refuses a broken trade | engine |
| FEAT-248.TC-30 | AC-11 | the borders of the grades | engine |
| FEAT-248.TC-31 | AC-5 | a day that was never asked cuts the row | engine |
| FEAT-248.TC-32 | AC-14 | the average of a day with trades | engine |
| FEAT-248.TC-33 | AC-10 | nothing is read before a tap | engine |
| FEAT-248.TC-34 | AC-10 | a fetch answers first and starts the reading | engine |
| FEAT-248.TC-35 | AC-10 | three isins one after the other share one reading | engine |
| FEAT-248.TC-36 | AC-10 | a fetch and a sync share one reading | engine |
| FEAT-248.TC-37 | AC-10 | a sync starts the reading and a refusal never makes it red | engine |
| FEAT-248.TC-38 | AC-10 | without internet the stored days still answer | engine |
| FEAT-248.TC-39 | AC-10 | a bought bond and an unknown one have an answer | engine |
| FEAT-248.TC-51 | AC-11 | the box of each grade | app |
| FEAT-248.TC-52 | AC-12 | not checked, and a reading that stopped | app |
| FEAT-248.TC-53 | AC-13 | the box fills itself while NSE is read | app |
| FEAT-248.TC-54 | XC-4 | another ISIN, and Save in the middle | app |
| FEAT-248.TC-55 | AC-14 | the window with all numbers | app |
| FEAT-248.TC-56 | AC-15 | Your plan: under, equal and over the day | app |
| FEAT-248.TC-64 | AC-17 | Details shows the trades without More | app |
| FEAT-248.TC-57 | XC-5 | no trades: until the end of the bond | app |
| FEAT-248.TC-58 | AC-16 | the card and Details, Sync reads again | app |
| FEAT-248.TC-59 | XC-6 | the engine does not answer | app |
| FEAT-248.TC-60 | XC-7 | 320 and 412 dp, letters at 100 and 200 percent | app |
| FEAT-248.TC-61 | XC-8 | TalkBack, touch and contrast | app |
| FEAT-248.TC-62 | AC-13 | Details while NSE is read | app |
| FEAT-248.TC-63 | AC-2 | a restart keeps the rest: the time of an ask stands in the database before the file is asked | engine |
| FEAT-248.TC-64 | XC-1 | a changed clock never makes the rest longer | engine |
| FEAT-248.TC-65 | AC-6 | the full time of NSE counts, as seconds and as a date, up to 30 days | engine |
| FEAT-248.TC-66 | XC-1 | a clock set back keeps the length of the pause | engine |
| FEAT-248.TC-67 | XC-9 | a reading that is given up is kept with its day and its tries | engine |
| FEAT-248.TC-68 | XC-9 | a refusal and a changed file are kept too | engine |
| FEAT-248.TC-69 | XC-9 | a reading that was given up asks for nothing more | engine |
| FEAT-249.TC-1 | AC-2 | who is paid last by the words of a website | engine |
| FEAT-249.TC-2 | AC-1 | whether a website names a call option | engine |
| FEAT-249.TC-3 | AC-1 | the days in a text | engine |
| FEAT-249.TC-4 | AC-1 | the signs reach the form and the details | engine |
| FEAT-249.TC-5 | AC-1 | only what a website says makes a sign | engine |
| FEAT-249.TC-6 | AC-3 | one website that warns is enough and silence keeps the sign | engine |
| FEAT-249.TC-7 | AC-2 | bondcentral says who is paid last | engine |
| FEAT-249.TC-8 | AC-1 | bondcentral names a call day | engine |
| FEAT-249.TC-9 | AC-1 | india bond info marks the call in its schedule | engine |
| FEAT-249.TC-10 | AC-1 | cdsl names a call and its first day | engine |
| FEAT-249.TC-11 | AC-6 | which words name a deep discount bond | engine |
| FEAT-249.TC-12 | AC-6 | three websites call a bond so and a low coupon does not | engine |
| FEAT-249.TC-13 | AC-6 | the sign reaches form and details and silence keeps it | engine |
| FEAT-249.TC-14 | AC-6 | a bond saved before has no sign until the next fetch | engine |
| FEAT-249.TC-31 | AC-1 | an orange and a red sign, also beside an own value | app |
| FEAT-249.TC-32 | AC-1, AC-2 | counted, and told in two boxes | app |
| FEAT-249.TC-33 | XC-1 | no date, and a perpetual bond | app |
| FEAT-249.TC-34 | XC-2 | no website says it: no sign | app |
| FEAT-249.TC-35 | AC-4 | no end date is a red sign | app |
| FEAT-249.TC-36 | AC-4 | the own No end date is the same red sign | app |
| FEAT-249.TC-37 | AC-4 | the sign stands right after a lowered rating | app |
| FEAT-249.TC-38 | AC-5 | a coupon of 0 is told in orange | app |
| FEAT-249.TC-39 | AC-5 | an own coupon of 0 has the same words | app |
| FEAT-249.TC-40 | AC-6 | a deep discount bond by the words of a website | app |
| FEAT-249.TC-41 | AC-6 | a low coupon alone is no deep discount | app |
| FEAT-249.TC-42 | AC-2 | paid last is red for a perpetual bond, orange for a subordinated one | app |
| FEAT-249.TC-43 | AC-7 | asset details not known is orange | app |
| FEAT-250.TC-1 | AC-1 | each fact tells its website and the day it was said | engine |
| FEAT-250.TC-31 | AC-1 | each fact with its website and day | app |
| FEAT-250.TC-32 | AC-2 | what comes later stands in one card | app |
| FEAT-250.TC-33 | AC-1 | the answer of the engine is understood | app |
| FEAT-250.TC-34 | XC-1 | 320 dp and letters at 200 percent | app |
| FEAT-250.TC-35 | XC-2 | no website is known: no line | app |
| FEAT-250.TC-36 | XC-1 | More stands at the right end | app |
