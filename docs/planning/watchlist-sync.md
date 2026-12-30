# Watchlist: Sync, errors and saving once

| | |
|---|---|
| Features | FEAT-042 Error/offline + Retry (save/move/load) · FEAT-047 Manual Sync · FEAT-118 Local-first + no double-post |
| Spec version | 0.4.0 · 2026-12-30 · Draft, PROVISIONAL (final signature at step 6.2) |
| Order | the Developer, 2026-12-27: "All the design is good . lock And complete the watch list." (FE-D-34). One short spec for each feature group. Sync shows what changed: FE-D-51 (the Developer, 2026-12-28) |
| Design | `design/frontend/stitch/confirmed/watchlist/watchlist_final_design_v2.7.html` (FE-D-35) counts first; then `watchlist_page_full.html`, `watchlist_add_form_full.html` |
| Contract | `refreshWatchlist`, `getSyncState`, `getBonds`, `getWatchDetail`, `markChangesSeen`, `createBond`, `updateBond`, `deleteWatchBond` — `contracts/openapi.yaml` |
| Requirements | WL-H2, WL-H7, WL-X2, WL-X5 · DBC-12, DBC-39, DBC-51, DBC-53 |
| Drafted by | AI (Claude, helper Builder 2) |

The owner asks the bond websites for all watched bonds with one tap, always sees the saved bonds, and never loses or doubles an entry when something fails.

## Rules

- **Sync** starts only by a tap. It asks for each watched bond once, also when it is watched at two brokers. The next one can start 60 seconds later. It also starts or goes on with the reading of the trading days (FEAT-248); a failure there never makes Sync red. It never empties a box that was full.
- **Sync shows what changed (FE-D-51).** After a Sync the owner sees which bonds have new details, and in Details the value before and now. Only a website change counts. Sync never writes over a value the owner typed.
- **The saved bonds always show,** also offline and after a failed Sync.
- **One tap, one save:** each tap has its own key. A repeat with the same key gets the same answer and stores nothing twice, for 24 hours and also after a new start of the app. The answer is stored together with the save, or neither is (CR-047).

## Criteria

| Criterion | What must be true |
|---|---|
| FEAT-042.AC-1 | Given a save fails, then a red box says so, every typed value stays, Try again sends the same key, and Dismiss takes the box away. |
| FEAT-042.AC-2 | Given the list cannot be read, then the page says so with Try again. |
| FEAT-042.AC-3 | Given a Sync fails, then the reason is named, no internet or websites down, and the saved bonds stay. |
| FEAT-042.AC-4 | Given no website answers a Fetch, then the Fetch fails, also when the engine still has a list of a website in memory, and nothing of the bond is stored. |
| FEAT-047.AC-1 | Given watched bonds, when Sync is tapped, then the sign turns until it is done, each bond is asked for once, the list and alerts are read again; an empty Watchlist is done at once. Before the first Sync the sign is grey and works all the same. |
| FEAT-047.AC-2 | Given a Sync ended less than 60 seconds ago, when Sync is tapped, then a line counts the seconds and nothing is asked. |
| FEAT-047.AC-3 | Given no internet, then it stops at the first bond; given all websites fail, then that is named; one good bond is enough for success. A list the engine still has in memory is no answer: without internet, or when every asked website fails, it is no success, the last good time stays and nothing of the bond is stored. |
| FEAT-047.AC-4 | Given a new start of the app, then the last result is known; a failure still shows, without a new Sync, until it is dismissed or a Sync is good. |
| FEAT-047.AC-5 | Given Sync failed, when Try again is tapped too early, then the red box and the red sign stay and the button counts the seconds down. |
| FEAT-047.AC-6 | Given a website changed a fact of a watched bond, when the Sync is done, then a blue line above the filters says "1 bond has new details" or "2 bonds have new details", each changed card carries "New", and in Details the value before and the value of now stand in blue under the changed box: "9.00% → 9.10%". No change, no line. |
| FEAT-047.AC-7 | Given a bond with new details, when its Details open, then "New" goes away at every broker of this bond, and the blue line goes with the last one; the value before stays in Details until the next Fetch or Sync of this bond. When the engine did not hear that the Details were opened, the bond stays new. |
| FEAT-047.AC-8 | Only a real change counts: a fact that was empty before, a value that came back, and everything from before the first Save are no change. Several changes the owner has not seen add up: the first value before and the value of now show. A value the owner typed stays, and the orange line tells both: "You typed this. Website: 9.00% → 9.10%". A lowered rating keeps its red alert. |
| FEAT-047.XC-1 | Given a bond is removed while it is asked for, then nothing of it comes back. |
| FEAT-047.XC-2 | Given a fault of the app at one bond, then the others are still asked for. |
| FEAT-047.XC-3 | Given "Details opened" is sent again with the same key, then it is stored once; given the bond is gone, then the answer is 404. |
| FEAT-047.XC-4 | Given a database of an older version, when it is upgraded to version 5, then every row stays; the database refuses a wrong moment. |
| FEAT-047.XC-5 | Given 360 dp and letters at 200 percent, then the blue line, "New" and the values before and now are not cut. |
| FEAT-118.AC-1 | Given a write was answered, when it is sent again with the same key, then the same answer comes and nothing is stored twice; a refusal is not remembered. |
| FEAT-118.AC-2 | Given one key for two different requests, or no valid key, then the write is refused. |
| FEAT-118.AC-3 | Given a save was stored and the engine stopped before its answer, when the same request comes again after the start, then the first answer comes back and the bond stands there once. |
| FEAT-118.XC-1 | Given many writes, then the memory of the answers stays small. |

## Test cases

Each one runs with every commit. The words are the name of the test.

| Test case | Criterion | What the test shows | Where |
|---|---|---|---|
| FEAT-042.TC-1 | AC-1 | a failed Save loses nothing | app |
| FEAT-042.TC-2 | AC-2 | the list could not be read | app |
| FEAT-042.TC-3 | AC-3 | Sync failed, the bonds stay | app |
| FEAT-042.TC-4 | AC-4 | a fetch with only a kept list is a failed fetch | engine |
| FEAT-047.TC-1 | AC-1 | a sync asks for every watched bond once | engine |
| FEAT-047.TC-2 | AC-2 | a second sync waits 60 seconds | engine |
| FEAT-047.TC-3 | AC-3 | without internet it stops at the first bond | engine |
| FEAT-047.TC-4 | AC-3 | websites that all fail are named and one good bond is enough | engine |
| FEAT-047.TC-5 | AC-1 | a lowered rating found by the sync alerts | engine |
| FEAT-047.TC-6 | XC-1 | a bond removed while it is asked for leaves no trace | engine |
| FEAT-047.TC-7 | AC-1 | an empty watchlist is done at once | engine |
| FEAT-047.TC-8 | AC-4 | after a new start the last result is known | engine |
| FEAT-047.TC-9 | XC-2 | a fault of the app ends one bond only | engine |
| FEAT-047.TC-10 | AC-3 | a kept list is no internet and changes nothing | engine |
| FEAT-047.TC-11 | AC-3 | a kept list is no success when every asked website failed | engine |
| FEAT-047.TC-12 | AC-3 | one website that answers is enough and the kept list counts with it | engine |
| FEAT-047.TC-13 | AC-3 | a kept answer proves no line and a refusal does | engine |
| FEAT-047.TC-14 | AC-6 | a changed fact is new with its old value | engine |
| FEAT-047.TC-15 | AC-6 | every fact of the page has its old value | engine |
| FEAT-047.TC-16 | AC-6 | no end date before | engine |
| FEAT-047.TC-17 | AC-7 | open details take new away at every broker | engine |
| FEAT-047.TC-18 | AC-7 | the next sync takes the old value away | engine |
| FEAT-047.TC-19 | AC-8 | what was not seen stays new and adds up | engine |
| FEAT-047.TC-20 | AC-8 | nothing from before the first save is new | engine |
| FEAT-047.TC-21 | AC-8 | an own value stays and the website change is told | engine |
| FEAT-047.TC-22 | AC-8 | a lowered rating is new and keeps its alert | engine |
| FEAT-047.TC-23 | XC-3 | a repeat is stored once and a bond that is gone is 404 | engine |
| FEAT-047.TC-24 | AC-8 | empty before and back again are no change | engine |
| FEAT-047.TC-25 | AC-6 | the same grade of another agency is no change | engine |
| FEAT-047.TC-26 | XC-4 | an upgrade keeps every row | engine |
| FEAT-047.TC-27 | XC-4 | the database refuses a wrong moment | engine |
| FEAT-047.TC-48 | XC-3 | two changes in one millisecond are both kept | engine |
| FEAT-047.TC-49 | AC-7 | New goes away also after the clock was ahead | engine |
| FEAT-047.TC-51 | AC-7 | a change in the millisecond of the look is new | engine |
| FEAT-047.TC-52 | AC-6 | a clock that goes back hides no change | engine |
| FEAT-047.TC-53 | XC-4 | 500 bonds and 10,000 payments upgrade in time | engine |
| FEAT-047.TC-31 | AC-1 | Sync turns, then reads the list again | app |
| FEAT-047.TC-32 | AC-2 | a second Sync within a minute | app |
| FEAT-047.TC-33 | AC-3 | Sync failed, the bonds stay | app |
| FEAT-047.TC-34 | AC-1 | Sync starts, is asked each second and ends | app |
| FEAT-047.TC-35 | AC-4 | the failure is still told after a new start | app |
| FEAT-047.TC-36 | AC-4 | a good Sync takes it away | app |
| FEAT-047.TC-37 | AC-5 | Try again counts down | app |
| FEAT-047.TC-38 | AC-1 | Sync works before the first Sync | app |
| FEAT-047.TC-39 | AC-6 | the blue line and New on the card | app |
| FEAT-047.TC-40 | AC-7 | New goes away when Details are opened | app |
| FEAT-047.TC-41 | AC-7 | it stays new when the engine did not hear it | app |
| FEAT-047.TC-42 | AC-6 | before and now under each changed box | app |
| FEAT-047.TC-43 | AC-8 | only a changed fact has a line | app |
| FEAT-047.TC-44 | AC-8 | the typed value stays, orange tells both | app |
| FEAT-047.TC-45 | XC-5 | small phone, letters at 200 percent | app |
| FEAT-047.TC-46 | AC-6 | the old values and the open Details | app |
| FEAT-047.TC-47 | AC-6 | each line stands under its own box | app |
| FEAT-047.TC-50 | AC-6 | before and now stand on the light blue | app |
| FEAT-118.TC-1 | AC-1 | a repeat with the same key gets the same answer | engine |
| FEAT-118.TC-2 | AC-2 | one key for two requests is 422 | engine |
| FEAT-118.TC-3 | AC-2 | a write without a right key is 400 | engine |
| FEAT-118.TC-4 | AC-1 | a refusal is not remembered | engine |
| FEAT-118.TC-5 | XC-1 | the memory of the answers stays small | engine |
| FEAT-118.TC-6 | AC-3 | an update from version 5, 4, 3 or 2 keeps every bond and value | engine |
| FEAT-118.TC-7 | AC-3 | the table of the answers refuses a wrong row | engine |
| FEAT-118.TC-8 | AC-3 | after a new start a repeat gets the first answer | engine |
| FEAT-118.TC-9 | AC-3 | an answer without a body is repeated too | engine |
| FEAT-118.TC-10 | AC-3 | a stop before the answer is stored leaves nothing of the save | engine |
| FEAT-118.TC-11 | AC-3 | a refused save keeps no answer | engine |
| FEAT-118.TC-12 | AC-3 | an answer is kept for 24 hours | engine |
| FEAT-118.TC-13 | AC-3 | Remove takes the kept answers of the bond away | engine |
| FEAT-118.TC-14 | AC-3 | a save and its answer are one transaction | engine |
| FEAT-118.TC-15 | AC-3 | other threads do not join the transaction | engine |
