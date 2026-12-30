# Watchlist: the ledger, its cards and alerts

| | |
|---|---|
| Features | FEAT-006 Rating Mismatch alert card · FEAT-007 Alert actions (Read / Dismiss) · FEAT-022 Company-first merged card · FEAT-023 4-tier status pill · FEAT-024 Header invested + counts · FEAT-038 First-open defaults (LEDGER, zeros) · FEAT-039 Empty state + Add first bond CTA · FEAT-041 Ledger skeleton loading · FEAT-043 Scroll-to-top (TOP button) · FEAT-044 Load More (>100 rows) · FEAT-045 List ordering (4-tier sort) |
| Spec version | 0.2.3 · 2026-12-29 · Draft, PROVISIONAL (final signature at step 6.2) |
| Order | the Developer, 2026-12-27: "All the design is good . lock And complete the watch list." (FE-D-34). One short spec for each feature group |
| Design | `design/frontend/stitch/confirmed/watchlist/watchlist_final_design_v2.7.html` (FE-D-35, FE-D-38, FE-D-41, FE-D-42) counts first; then `watchlist_page_full.html`, `watchlist_add_form_full.html` |
| Contract | `getBonds`, `setWatchSort`, `getAlerts`, `dismissAlert` — `contracts/openapi.yaml` |
| Requirements | WL-A3, WL-B1, WL-B2, WL-B3, WL-D1, WL-D2, WL-D5, WL-D9, WL-D10, WL-D11, WL-G1, WL-G2, WL-H1, WL-H3, WL-H4, WL-H5 · DBC-29 |
| Linked requirements | FEAT-007: WL-B3 |
| Drafted by | AI (Claude, helper Builder 2) |

The owner sees every watched bond on one page: one card for each company, the dangerous first. The + button (FEAT-008, FEAT-040) keeps its tests in the test files of FEAT-008.

## Rules

- **Four tags:** Danger, Maturing (90 days before the end), Watching, Ended. A company stands by its worst bond.
- **The outline (FE-D-38):** a line of 2 dp round every company card, `AppColor.cardLine`; in Danger red on all four sides, with the thick red edge on the left. 24 dp between two company cards. The line takes its width from the inner space, so the card keeps its size. It is the shared card `AppCard` (FE-D-39), also for the numbers, the alert and the red problem boxes; ALERTS is red without the thick edge.
- **Order (FE-D-42):** always Danger, Maturing, Watching, Ended. Inside a group the owner chooses: Months left (standard), Expected Yield or Company name. The engine sorts and filters; the app does not.
  - Months left: fewest first; the same number as shown: the higher yield first, then the name. In the last month the days count. No end date and an unknown date stand last; ended bonds stand by yield, then name.
  - Expected Yield: highest first, then fewer months, then the name; no yield is the lowest. Company name: A to Z.
  - A company counts with its best row; its rows stand by the higher yield.
- **Filter (FE-D-42):** the chips All, Danger, Maturing, Watching and Ended with their number of bonds, counted as WATCHING counts them. The choice is not kept: the app opens with All. The order is kept (`app_settings.watchlist_sort`).
- **The card has no buttons (FE-D-41):** a tap on a row opens Details of that broker, a tap elsewhere the first row. Copy, share, Fill in and See details keep their own taps.
- **The alert card** shows a rating that was lowered. Dismiss takes the card away, not the danger of the bond. For 5 seconds a line offers Undo; only then is the engine told.
- **Later, with the Portfolio page:** rows of bought bonds (FEAT-025) and the invested amount in the card, the compare card (FEAT-027, 028). "Move to Portfolio" at the end of Details and "Browse NSDL Depository List" read COMING SOON and open nothing.

## Criteria

| Criterion | What must be true |
|---|---|
| FEAT-006.AC-1 | Given a watched bond, when a website tells a new lowering, then one alert is raised for each agency, not for each website or broker. A lowering before the save alerts at the save. |
| FEAT-006.AC-2 | Given an alert, when the rating rises again, then it ends; a second lowering raises a new one. |
| FEAT-006.AC-3 | Given many alerts, when the feed is read, then it comes in pages and can be filtered. |
| FEAT-006.AC-4 | Given an open alert, when the Watchlist opens, then a red card names company, agency, both ratings and the month, with "See details" and "Dismiss"; an alert without a rating is not shown here. |
| FEAT-007.AC-1 | Given the card, when Dismiss is tapped and 5 seconds are over, then it is gone for good, also after a new start, and the bond stays in Danger; "See details" opens the bond. |
| FEAT-007.AC-2 | Given a dismissed alert, when Undo is tapped within 5 seconds, then the card is back and the engine was told nothing; when the rating is lowered again later, then a new card comes. |
| FEAT-007.XC-1 | Given a second alert is dismissed within the 5 seconds, then each keeps its own full 5 seconds; the one line shows the newest, Undo brings that one back, and then the line is for the older one until its time is over. A refused Dismiss brings back only its own alert. |
| FEAT-007.XC-2 | Given the page or the app is left within the 5 seconds, then the time ends and every dismissed alert is told to the engine. |
| FEAT-007.XC-3 | Given the line shows, then it covers neither the round button nor the menu. |
| FEAT-007.XC-4 | Given 320 dp and letters at 200 percent, then nothing is cut. |
| FEAT-022.AC-1 | Given nothing is watched, then there is no row and every count is 0. |
| FEAT-022.AC-2 | Given 1, 100 and 101 bonds, when the list is read, then it comes in pages of 100, no page cuts a company, and a mark of another list is refused. |
| FEAT-022.AC-3 | Given bonds in every state, then their order and tags follow the rules above. |
| FEAT-022.AC-4 | Given a search or a status, then only fitting rows come, and the counts still count all. |
| FEAT-022.AC-5 | Given a bond was bought, then it leaves the Watchlist. |
| FEAT-022.AC-6 | Given watched bonds, then each company has one card with name, tag and number of brokers; the ISIN stands once under the name with its copy and share signs; each row has broker, months left, yield, payout, end date, security and liquidity, and the sign ›; no button stands on it. The card is not higher than before (FEAT-244.XC-2). |
| FEAT-022.AC-7 | Given company cards in every state, also without a company name, then each has the outline of the rules, a card in Danger keeps its thick left edge, 24 dp lie between two of them, and the line has a contrast of at least 3:1 to the page and to the card. |
| FEAT-022.AC-8 | Given a card, when a row or the space beside the rows is tapped, then Details of that broker, or of the first row, open; copy, share and Fill in do only their own work. Move to Portfolio stands only at the very end of Details. On a row Unsecured, No trades and No end date are red, Thin is orange, Liquid and Active are green, the rest is grey. |
| FEAT-022.AC-9 | Given watched bonds, then All and a chip for each group that has a bond show their numbers, and one tap shows only that group; when its last bond goes away, All is chosen again; without a bond there is neither chip nor sort. |
| FEAT-022.XC-1 | Given the list, then every target is at least 48 dp, and the contrast is at least 4.5:1. The words for TalkBack are retired (2026-12-28, the Developer). |
| FEAT-022.XC-2 | Given 320 dp and letters at 200 percent, then nothing is cut. |
| FEAT-023.AC-1 | Given a card, then its tag has the word and the colour of its state. |
| FEAT-024.AC-1 | Given watched bonds and open alerts, then WATCHING and ALERTS count them. |
| FEAT-038.AC-1 | Given nothing was ever saved, when the Watchlist opens, then the ledger shows with "nothing yet" and "all clear". |
| FEAT-039.AC-1 | Given an empty list, when "+ Add first bond" is tapped, then the form opens. |
| FEAT-041.AC-1 | Given the first read runs, then grey cards stand where the bonds will be, with the same line and space as the company cards, and no turning wheel. |
| FEAT-043.AC-1 | Given more than one screen of cards, when the owner taps TOP at the end, then the first card shows; a short list has no TOP. |
| FEAT-044.AC-1 | Given 101 bonds, when Load More is tapped, then the last one is added and the button is gone; with 0, 1 or 100 there is none. |
| FEAT-045.AC-1 | Given the answer of the engine, then the cards stand in its order. |
| FEAT-045.AC-2 | Given bonds in every group, when one of the three orders is chosen from the list under the button, then they stand as the rules above say, also with 101 bonds and with a filter; no page cuts a company, and the mark of another order or filter is refused. |
| FEAT-045.AC-3 | Given an order was chosen, when the app starts again, then it is still chosen; a phone with an older database keeps every bond and begins with Months left; an unknown word is refused. |

## Test cases

Each one runs with every commit. The words are the name of the test. A test with TalkBack in its name still runs; only touch size and contrast in it are required.

| Test case | Criterion | What the test shows | Where |
|---|---|---|---|
| FEAT-006.TC-1 | AC-1 | a lowering found later raises one alert | engine |
| FEAT-006.TC-2 | AC-1 | a lowering found before the save alerts at the save only | engine |
| FEAT-006.TC-3 | AC-2 | a raised rating ends the alert | engine |
| FEAT-006.TC-4 | AC-1 | two agencies give two alerts and two brokers one | engine |
| FEAT-006.TC-5 | AC-1 | two websites with near days mean one lowering | engine |
| FEAT-006.TC-6 | AC-3 | pages and filters of the feed | engine |
| FEAT-006.TC-7 | AC-2 | the same step down a second time is a new lowering | engine |
| FEAT-006.TC-8 | AC-1 | a lowering without a day stays one alert when a day is named | engine |
| FEAT-006.TC-9 | AC-1 | the database refuses a broken rating change | engine |
| FEAT-006.TC-10 | AC-3 | an alert of the old app shows without a rating change | engine |
| FEAT-006.TC-11 | AC-2 | a bought bond alerts and a finished one does not | engine |
| FEAT-006.TC-31 | AC-4 | See details and Dismiss | app |
| FEAT-006.TC-32 | AC-4 | only rating alerts of a bond are shown | app |
| FEAT-007.TC-1 | AC-1 | a dismissed alert stays away but the bond stays dangerous | engine |
| FEAT-007.TC-2 | AC-2 | a new lowering after a dismissed one alerts again | engine |
| FEAT-007.TC-31 | AC-1 | See details and Dismiss | app |
| FEAT-007.TC-32 | AC-2 | Undo at 4.9 seconds brings the alert back | app |
| FEAT-007.TC-33 | AC-2 | after 5 seconds it is gone for good | app |
| FEAT-007.TC-34 | XC-1 | two alerts dismissed quickly | app |
| FEAT-007.TC-35 | XC-2 | the app is closed inside the 5 seconds | app |
| FEAT-007.TC-36 | XC-2 | another page ends the time for Undo | app |
| FEAT-007.TC-37 | XC-3 | the line stands above the round button | app |
| FEAT-007.TC-38 | XC-4 | 320 dp and letters at 200 percent | app |
| FEAT-007.TC-39 | XC-1 | every alert has its own 5 seconds | app |
| FEAT-007.TC-40 | XC-1 | Undo twice brings both back | app |
| FEAT-007.TC-41 | XC-1 | Undo of the second when the first is over | app |
| FEAT-007.TC-42 | XC-1 | three alerts dismissed quickly | app |
| FEAT-007.TC-43 | XC-2 | the page is left with two open | app |
| FEAT-007.TC-44 | XC-1 | a refused Dismiss brings back only its own alert | app |
| FEAT-022.TC-1 | AC-1 | an empty watchlist has no rows and zero counts | engine |
| FEAT-022.TC-2 | AC-2 | one 100 and 101 cards come in whole pages | engine |
| FEAT-022.TC-3 | AC-2 | a page never cuts a company | engine |
| FEAT-022.TC-4 | AC-3 | the dangerous come first then the maturing and equal bonds by name | engine |
| FEAT-022.TC-5 | AC-3 | maturing starts 90 days before | engine |
| FEAT-022.TC-6 | AC-4 | search and status narrow the rows and all counts them | engine |
| FEAT-022.TC-7 | AC-2 | a foreign cursor is refused | engine |
| FEAT-022.TC-8 | AC-5 | a bought bond leaves the watchlist | engine |
| FEAT-022.TC-9 | AC-3 | a company stands by its worst bond and twins count once | engine |
| FEAT-022.TC-10 | AC-4 | an unknown sort and status are refused | engine |
| FEAT-022.TC-11 | AC-9 | one group shows and the numbers of all groups stay | engine |
| FEAT-022.TC-12 | AC-2 | the list asks the database 8 times with 1, 100 and 500 bonds | engine |
| FEAT-022.TC-13 | AC-2 | the whole answer with 100 bonds of every kind stays the same | engine |
| FEAT-022.TC-14 | AC-2 | each bond of the list is the one of its Details | engine |
| FEAT-022.TC-31 | AC-6 | the cards of the board | app |
| FEAT-022.TC-32 | AC-2 | rows, counts and the next page | app |
| FEAT-022.TC-33 | XC-1 | TalkBack words, touch and contrast | app |
| FEAT-022.TC-34 | XC-2 | 320 dp and letters at 200 percent | app |
| FEAT-022.TC-35 | AC-7 | the line of a card in every state | app |
| FEAT-022.TC-36 | AC-7 | a dangerous card keeps its thick left edge | app |
| FEAT-022.TC-37 | AC-7 | the space between two company cards | app |
| FEAT-022.TC-38 | AC-7 | the line can be seen on page and card | app |
| FEAT-022.TC-39 | AC-7, XC-2 | 320 dp and letters at 200 percent | app |
| FEAT-022.TC-40 | AC-8 | a tap on a row or on the card opens Details | app |
| FEAT-022.TC-41 | AC-8 | copy and share do not open Details | app |
| FEAT-022.TC-42 | AC-8 | Move to Portfolio only at the end of Details | app |
| FEAT-022.TC-43 | AC-8 | the colours of the words on a row | app |
| FEAT-022.TC-44 | AC-9 | a chip for each group, one tap filters | app |
| FEAT-022.TC-45 | AC-9 | the last bond of the group goes away | app |
| FEAT-022.TC-46 | AC-9 | without a bond no chip and no sort | app |
| FEAT-022.TC-47 | XC-1 | TalkBack words of chips, sort and row | app |
| FEAT-022.TC-48 | XC-2 | chips, sort and rows at 320 dp and 200 percent | app |
| FEAT-022.TC-49 | AC-2 | only the bonds that are sent are worked out in full | engine |
| FEAT-022.TC-50 | AC-2 | Danger is that of the rating story: more than 20 sentences, withdrawn, two lowerings on one day, the old app | engine |
| FEAT-022.TC-51 | AC-2 | Danger is that of the rating story for 1,500 random bonds | engine |
| FEAT-022.TC-52 | AC-2 | a dismissed alert leaves the bond in Danger in the list | engine |
| FEAT-022.TC-53 | AC-2 | a lowered bond at two brokers is in Danger at both | engine |
| FEAT-023.TC-1 | AC-1 | the cards of the board | app |
| FEAT-024.TC-1 | AC-1 | the cards of the board | app |
| FEAT-038.TC-1 | AC-1 | an empty list | app |
| FEAT-039.TC-1 | AC-1 | an empty list | app |
| FEAT-041.TC-1 | AC-1 | grey cards while it loads | app |
| FEAT-041.TC-2 | AC-1 | the grey cards have the same line and space | app |
| FEAT-043.TC-1 | AC-1 | 0, 1, 100 and 101 cards | app |
| FEAT-044.TC-1 | AC-1 | 0, 1, 100 and 101 cards | app |
| FEAT-045.TC-1 | AC-1 | the order of the engine stays | app |
| FEAT-045.TC-2 | AC-2 | each order inside a group | engine |
| FEAT-045.TC-3 | AC-2 | equal yields stand by fewer months | engine |
| FEAT-045.TC-4 | AC-2 | in the last month the days count | engine |
| FEAT-045.TC-5 | AC-2 | 101 bonds in every sort and filter | engine |
| FEAT-045.TC-6 | AC-2 | a cursor of another sort or filter is refused | engine |
| FEAT-045.TC-7 | AC-3 | the chosen order stays after a restart | engine |
| FEAT-045.TC-8 | AC-3 | an unknown order is not kept | engine |
| FEAT-045.TC-9 | AC-3 | an upgrade keeps every row and begins with months left | engine |
| FEAT-045.TC-10 | AC-3 | the database refuses another word | engine |
| FEAT-045.TC-31 | AC-2 | the list opens under the button and sorts | app |
| FEAT-045.TC-32 | AC-3 | a new start shows the order of the engine | app |
| FEAT-045.TC-33 | AC-3 | the chosen order is told to the engine | app |
| FEAT-045.TC-34 | AC-2 | order and group together | app |
| FEAT-045.TC-35 | AC-2 | Back closes the open list and stays on the Watchlist | app |
