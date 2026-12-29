# Watchlist: Details, Edit target and Remove

| | |
|---|---|
| Features | FEAT-026 [WATCH] rows (Move + Details) · FEAT-034 4-step buried Remove · FEAT-035 Overflow bottom-sheet actions · FEAT-036 Type-ISIN + hold-2s guard · FEAT-037 Guarded note (held never deleted) |
| Spec version | 0.4.1 · 2026-12-28 · Draft, PROVISIONAL (final signature at step 6.2) |
| Order | the Developer, 2026-12-27: "All the design is good . lock And complete the watch list." (FE-D-34). One short spec for each feature group |
| Design | `design/frontend/stitch/confirmed/watchlist/watchlist_final_design_v2.7.html` (FE-D-35) counts first; then `watchlist_page_full.html`, `watchlist_add_form_full.html` |
| Contract | `getWatchDetail`, `updateBond`, `deleteWatchBond` — `contracts/openapi.yaml` |
| Requirements | WL-D5, WL-F1, WL-F2, WL-F3, WL-F4 · DBC-22, DBC-24, DBC-32, DBC-43 |
| Drafted by | AI (Claude, helper Builder 2) |

The owner reads everything about one saved bond, changes it, or removes it on purpose and never by accident.

## Rules

- **The way to Remove:** Details, three dots, "Remove from Watchlist", the whole ISIN and 2 seconds of holding. No card has a Remove.
- **Remove deletes for good:** one entry with its history. With the last entry of a bond its facts, ratings, history and alerts go too (DBC-32). The Portfolio is never touched.
- **Edit target** opens the form with the saved values. It has no wait, and works for a bond that ended meanwhile.
- **The menu** has View history (COMING SOON), Edit target and Remove, and no share. The share sign stands beside the ISIN (FEAT-245, `watchlist-final-page.md`); nothing else of the app is shared or exported.
- **The cards (FE-D-39, FE-D-49):** the groups A, B, C and D of the Add form and Coming soon are the shared card `AppCard`, 24 dp apart. Every box stands where the Add form has it; Details is only for reading. The rating history, "How is it secured?" and the trades stand open under their boxes, without More; the message about Planned Quantity stands under it (FE-D-50). The line "Where the facts come from" stands at the end of C.

## Criteria

| Criterion | What must be true |
|---|---|
| FEAT-026.AC-1 | Given a saved bond, when its details are asked for, then the entry and the stored facts come without a call to a website; a bond nobody fetched has empty facts. |
| FEAT-026.AC-2 | Given a row, when it or "See details" is tapped, then one page shows what a buyer must know, the groups A, B, C and D with every box at the place it has in the Add form, without pencils and with a dash in an empty box, the rating history, how the bond is secured and its trades open on the page without More, where the facts come from and what is COMING SOON, and Move to Portfolio as the very last (COMING SOON); under a fact with an own value that differs stands "You typed this. Website: ..." in orange (FE-D-43); Hide amounts hides the plan's money but not the face value; a failed read offers Try again; Security shows the asset cover as the form does; Back goes to the same place in the ledger. |
| FEAT-026.XC-1 | Given 320 dp and letters at 200 percent, then nothing is cut. |
| FEAT-034.AC-1 | Given the Details, when the three dots are tapped, then Remove stands in the sheet, in red, and nowhere else. |
| FEAT-035.AC-1 | Given the sheet, then it holds the three actions above and no share; the share sign stands beside the ISIN. |
| FEAT-035.AC-2 | Given Edit target, when "Save changes" is tapped, then the new values are stored and the Details show; a bond that ended or is risky can be changed without a wait; a bond changed or removed meanwhile is named. |
| FEAT-035.AC-3 | Given a saved bond, when it is changed, then its version is sent with it, and an emptied field is sent as empty. |
| FEAT-036.AC-1 | Given the last entry of a bond, when it is removed, then nothing of the bond is left, other bonds stay, a second remove answers "not found", and the bond can be saved as new. |
| FEAT-036.AC-2 | Given a bond at two brokers, when one entry is removed, then the facts and alerts stay. |
| FEAT-036.AC-3 | Given a bought bond, when a remove reaches the engine, then it is refused. |
| FEAT-036.AC-4 | Given the window, when the ISIN is wrong, incomplete or pasted, then the button cannot be used; when it is held for less than 2 seconds, or the finger slides off, then nothing is removed; after 2 seconds the entry is gone. A frame that comes late does not count as holding. |
| FEAT-036.AC-5 | Given a remove fails, then the window says so and the bond stays; an entry that was already gone counts as removed. |
| FEAT-036.XC-1 | Given a stop in the middle, then the whole entry is still there. |
| FEAT-036.XC-2 | Given two removes at the same moment, then both end without an error. |
| FEAT-036.XC-3 | Given the app is left during the hold, then nothing is removed. |
| FEAT-036.XC-4 | Given the window Remove, then the contrast is at least 4.5:1. The long press for TalkBack is retired (2026-12-28, the Developer). |
| FEAT-036.XC-5 | Given 320 dp and letters at 200 percent, then nothing is cut. |
| FEAT-037.AC-1 | Given the window, then it says that bonds in the Portfolio are never deleted here. |

## Test cases

Each one runs with every commit. The words are the name of the test. A test with TalkBack in its name still runs; only touch size and contrast in it are required.

| Test case | Criterion | What the test shows | Where |
|---|---|---|---|
| FEAT-026.TC-1 | AC-1 | details show the entry and the facts without a website | engine |
| FEAT-026.TC-2 | AC-1 | a bond nobody fetched shows empty facts | engine |
| FEAT-026.TC-31 | AC-2 | everything about one saved bond | app |
| FEAT-026.TC-32 | AC-2 | Hide amounts in Details | app |
| FEAT-026.TC-33 | AC-2 | See details opens the bond of the alert | app |
| FEAT-026.TC-34 | AC-2 | Details could not be read | app |
| FEAT-026.TC-35 | XC-1 | 320 dp, letters at 200 percent | app |
| FEAT-026.TC-36 | AC-2 | Details shows the asset cover | app |
| FEAT-026.TC-37 | AC-2 | Back keeps the place in the ledger | app |
| FEAT-026.TC-38 | AC-2 | every box stands where the Add form has it | app |
| FEAT-026.TC-39 | AC-2 | what a buyer must know stands above group A | app |
| FEAT-026.TC-40 | AC-2 | history and cover are open, without More | app |
| FEAT-034.TC-1 | AC-1 | the menu, without a share | app |
| FEAT-035.TC-1 | AC-1 | the menu, without a share | app |
| FEAT-035.TC-2 | AC-2 | Edit target changes a saved bond | app |
| FEAT-035.TC-3 | AC-2 | a bond that ended or is risky can be changed | app |
| FEAT-035.TC-4 | AC-3 | Edit target sends the version and empties | app |
| FEAT-036.TC-1 | AC-1 | the last entry takes everything about the bond with it | engine |
| FEAT-036.TC-2 | AC-2 | with another entry left the facts and alerts stay | engine |
| FEAT-036.TC-3 | AC-1 | a second remove is 404 and other bonds stay | engine |
| FEAT-036.TC-4 | AC-3 | a bought bond is not removed | engine |
| FEAT-036.TC-5 | XC-1 | a stop in the middle keeps the whole entry | engine |
| FEAT-036.TC-6 | XC-2 | two removes at once end cleanly | engine |
| FEAT-036.TC-7 | AC-1 | the bond can be saved again as new | engine |
| FEAT-036.TC-8 | AC-1 | a busy file after the remove is no failure | engine |
| FEAT-036.TC-31 | AC-4 | the ISIN and 2 seconds remove | app |
| FEAT-036.TC-32 | XC-3 | the app is left during the hold | app |
| FEAT-036.TC-33 | AC-5 | Remove failed, then Cancel | app |
| FEAT-036.TC-34 | XC-4 | TalkBack, touch and contrast | app |
| FEAT-036.TC-35 | XC-5 | 320 dp, letters at 200 percent | app |
| FEAT-036.TC-36 | AC-5 | Remove: gone already is fine, a fault is not | app |
| FEAT-036.TC-37 | AC-4 | a late frame never removes for a finger that is up | app |
| FEAT-037.TC-1 | AC-1 | the ISIN and 2 seconds remove | app |
