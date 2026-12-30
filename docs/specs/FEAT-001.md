# FEAT-001 Top app bar

| | |
|---|---|
| Feature | FEAT-001 Top app bar |
| Spec version | 0.7.1 |
| Status | In review |
| Template | 1.0.0 |
| User story | As the owner, I want one bar on every page that shows the name of the app, search, sync, hidden amounts and alerts, so that I reach them from anywhere and see at once when my data is old or something is wrong. |
| Page and design | App shell (all pages) · `design/frontend/stitch/confirmed/app_frame/` · E1 Top App Bar, E15 IconButton, E20 Badge, E21 Tooltip |
| Contract | `getDashboard` GET / — `contracts/openapi.yaml` |
| Tables | `app_settings` R, `alert` R, `fetch_run` R — `design/db/schema.sql` |
| Glossary terms | Glass name, Danger name, Sync sign, Final layout, Sync |
| NFR | NFR-OBS-003, NFR-PERF-002, NFR-UX-001, NFR-UX-002, NFR-UX-003 |
| Security | SEC-01, SEC-09, SEC-15 |
| Interface | IR-001, IR-002 |
| Constraints | DC-001, DC-011, DC-014, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Low · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude); the look and the movement were chosen by the Developer step by step |
| Outline approval | the Developer, 2026-12-25 (final design 6 locked; specification asked for the same day) |
| Reviewer | pending |
| Content hash | 48582d743fd248a49cf33f1dac231a94b838dca61bf484ecef57905dd5ac84df |

## 1. Goal and non-goals

- **Problem:** the old bar showed sync words that took much room, an avatar that did nothing, and no search; the owner could not see at a glance how old the data is.
- **Goal:** on every page the owner sees the same bar: the moving name of the app, search, sync with its sign, the eye and the bell.
- **Non-goals:**
  1. The sync itself (getting new facts) — FEAT-219 Sync age as a sign on the icon and FEAT-220 Sync failure red state connect the signs; until then the button says "Sync, coming soon".
  2. Creating alerts and the danger state — FEAT-232 Alert rules.
  3. What the Search page finds — the Search features.
  4. A switch for the movement in Settings — decided against by the Developer (2026-12-25).
  5. The bottom menu and the round plus button — AF-A6 and AF-A7.

## 2. Acceptance criteria

### Terms used in the criteria

- **Round:** the letters close and open once: 40 steps of 70 milliseconds, 2.8 seconds.
- **Bar:** the row of 56 dp at the top of every page; its look is the locked board `design/frontend/stitch/confirmed/app_frame/top_bar.html`.
- **Danger alert:** an alert of the danger kind that the owner has not read.

### Functional requirements

| ID | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-001.FR-001 | The app shall show the same bar on every page: name, Search, Sync, eye, bell. | Must | AF-A2 | no | one place for the same thing | Implemented | test | AC-1 |
| FEAT-001.FR-002 | The bar shall hold no avatar, page title, text field, tab row or drawer. | Must | AF-A10 | no | DK shows once; page names live in the page | Implemented | test | AC-1 |
| FEAT-001.FR-003 | When the app is opened or unlocked, the app shall play one round of the letters, and then one round every 30 seconds. | Should | AF-A1 | no | the brand moves without using the battery | Implemented | test | AC-2 |
| FEAT-001.FR-004 | While the phone removes animations, or the app is locked or not visible, the app shall not move the letters. | Must | AF-A1 | no | people who are disturbed by movement; battery | Implemented | test | AC-3 |
| FEAT-001.FR-005 | While a danger alert is not read, the app shall change the colour of the name between green and red, one round each. | Should | AF-A1 | no | a danger is seen on every page | Partial | test | AC-4 |
| FEAT-001.FR-006 | The app shall show the age of the last successful sync as a sign on the sync icon. | Must | AF-A3 | no | old data is seen at a glance | Partial | test | AC-5 |
| FEAT-001.FR-007 | If the last sync failed, then the app shall show the sync icon in red with a cross until the next successful sync. | Must | AF-A5 | no | a failure is never silent | Partial | test | AC-6 |
| FEAT-001.FR-008 | While a sync runs, the app shall turn the icon; while no sync is built, the button shall say so and do nothing. | Must | AF-A4 | no | no button that pretends to work | Partial | test | AC-6 |
| FEAT-001.FR-009 | When the owner taps search or the bell, the app shall open its page. | Must | AF-A8, AF-A2 | no | reachable from everywhere | Implemented | test | AC-7 |
| FEAT-001.FR-010 | When the owner taps the eye, the app shall show or hide all amounts on every page. | Must | AF-A2 | no | privacy near other people | Implemented | test | AC-7 |

Partial means: the look is built and tested; the real state comes with FEAT-219, FEAT-220 and FEAT-232.

### Acceptance criteria

1. **FEAT-001.AC-1** (FR-001, FR-002) — Given any page of the bottom menu is open, when the owner looks at the top of the screen, then (1) the name stands on the left and Search, Sync, the eye and the bell follow in this order, (2) each stands there once, and (3) there is no avatar, page title, text field, tab row or drawer. Data: none — a fixed layout.
2. **FEAT-001.AC-2** (FR-003) — Given the app is unlocked and visible, when the bar appears, then (1) the letters close from the last one until only DK stands in the middle, (2) they open again from the first one within 2.8 seconds, (3) the glass keeps its size, and (4) the next round starts 30 seconds after the last one started. Data: none — the time only, nothing is stored.
3. **FEAT-001.AC-3** (FR-004) — Given "Remove animations" is on in the phone, or the app is locked or not visible, when time passes, then (1) no letter moves and (2) the whole name stands in the bar. Data: none — a setting of the phone, read and never stored.
4. **FEAT-001.AC-4** (FR-005) — Given an alert of the danger kind is not read, when the letters move, then (1) one round is green and the next is red, (2) the colour changes only while DK stands alone in the middle, and (3) TalkBack reads "DK Bond Alert, danger alert" (part (3) is retired 2026-12-28 by the Developer: the owner is the only user and does not use it). Data: R E-alert.severity, R E-alert.is_read; AF-A1.
5. **FEAT-001.AC-5** (FR-006) — Given the time since the last successful sync, when the bar shows, then (1) under 1 hour the sync icon has a green tick, (2) from 1 hour a yellow sign with the hours, (3) from 12 hours a red sign with the hours or days, and (4) no words about sync stand in the bar. Data: R E-fetch_run.finished_at; AF-A3.
6. **FEAT-001.AC-6** (FR-007, FR-008) — Given a sync has ended or runs, when the bar shows, then (1) a failed sync has a red icon with a red cross, (2) a running sync turns and takes no second tap, and (3) while no sync is built the button is grey, does nothing and is named "Sync, coming soon". Data: R E-fetch_run.run_outcome; AF-A4, AF-A5.
7. **FEAT-001.AC-7** (FR-009, FR-010) — Given any page is open, when the owner taps an icon, then (1) search opens the Search page, (2) the bell opens the Alerts page, (3) the eye shows or hides the amounts and keeps this on the next page, and (4) the bell has a number only when an alert is not read. Data: R E-app_settings.is_amounts_hidden, R E-alert.is_read; AF-A2, AF-A8.

### Cross-cutting criteria (security, accessibility, privacy, performance, audit)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-001.XC-1 | SEC-01, IR-001 | Given the source of the bar, when it is searched, then (1) it uses no database, file or network package; the app hands it what it shows. |
| FEAT-001.XC-2 | SEC-09 | Given a sync has failed, when the bar shows it, then (1) the owner gets only the fixed words "Sync failed" with the last time or "try again", with no error code, address or path. |
| FEAT-001.XC-3 | SEC-15, IR-002 | Given the bar has been open for one minute and nobody taps, when its calls are counted, then (1) there are 0 calls for sync, so no engine call can leave without the engine client and its nonce. |
| FEAT-001.XC-4 | accessibility (AF-A9, AF-A12, AF-A13, NFR-UX-001, NFR-UX-002, NFR-UX-003, NFR-UX-006) — the names in (1), and (4), retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given a phone of 320 to 412 dp width and text up to 200 %, when the bar is checked, then (1) every icon has a name and a touch area of at least 48 dp, (2) text has a contrast of at least 4.5 to 1, (3) nothing is cut off, and (4) the name is read once as "DK Bond Alert". |
| FEAT-001.XC-5 | performance (AF-A1) | Given the app is open and nobody touches it, when one minute has passed, then (1) one round has drawn at most 42 pictures and (2) the app has used at most 3 % of one processor core. |
| FEAT-001.XC-6 | privacy (NFR-OBS-003) | none — the bar holds no personal data and writes no log line. |
| FEAT-001.XC-7 | audit and analytics | none — the bar changes no stored data; no use data leaves the phone. |

### Criteria that do not apply

- **Copy and localisation:** all words are in the word list of the app (`apps/frontend/lib/l10n/`), English only in version 1.
- **Defaults:** amounts are hidden, no sync yet, 0 alerts.
- **Lists, notifications, destructive actions:** none — the bar has no list, sends nothing and deletes nothing.

## 3. Edge cases

| # | Kind | Scene and expected result | Mark |
|---|---|---|---|
| 1 | Empty | the first start: grey sync without a sign, bell without a number (AC-6, AC-7) | Blocker |
| 2 | Duplicate | two taps on a running sync: the second does nothing (AC-6) | Blocker |
| 3 | Permission | none — one role, no permission of the phone is used | Not applicable (one role) |
| 4 | Outside-call failure | a failed sync shows the red cross and its last time (AC-6) | Blocker |
| 5 | Concurrency | a round runs while the state changes: the new colour waits until DK stands alone (AC-4) | Blocker |
| 6 | Boundary values | 59 minutes, 1 hour, 11 hours 59 minutes, 12 hours, 24 hours (AC-5) | Blocker |
| 7 | Malformed data | none — the state is typed; no text comes from outside | Not applicable (typed state) |
| 8 | Timing and interruption | the app goes away during a round: it stops, also when a danger alert comes meanwhile, and a new round starts on return; a busy phone that skips steps still ends the round (AC-3, XC-5) | Blocker |
| 9 | Special characters | none — fixed words only | Not applicable (fixed words) |
| 10 | Three kinds of empty | never synced is grey; it is not an error and not old (AC-6) | Blocker |
| 11 | Time | the sign follows the elapsed time, so a time zone does not matter | Not applicable (elapsed time) |
| 12 | Must-not rules | the bar must not show a page title, a text field or an avatar (AC-1) | Blocker |
| 13 | Blockers versus accepted risks | all blockers of this table have a test in §8 | Not applicable (a summary row) |
| 14 | State check | the state of the bar is the same on every page (AC-7) | Blocker |
| 15 | Network loss mid-action | none — the bar makes no call | Not applicable (no call) |
| 16 | Scale limits | 120 alerts: the number shows and nothing is cut off (XC-4) | Blocker |
| 17 | Role change mid-session | none — one role | Not applicable (one role) |
| 18 | Partial success | a sync that is partly successful is decided with FEAT-219 | Accepted risk (owner: the Developer) |
| 19 | Combined conditions | danger and a failed sync together: the name and the icon each show their own state | Blocker |
| 20 | Error copy | the exact words stand in AC-6 and XC-2 | Blocker |
| 21 | Offline and sync conflict | without internet the bar looks the same; only the age grows (AC-5) | Blocker |
| 22 | App lifecycle | opened, locked, hidden, back (AC-2, AC-3) | Blocker |
| 23 | Rate limit reached | none — the bar makes no call | Not applicable (no call) |
| 24 | Edit conflict | none — nothing is edited | Not applicable (no edit) |
| 25 | Other user's data | none — one owner on one phone | Not applicable (one owner) |
| 26 | Deep link into the feature | none — the app has no outside links into a page | Not applicable (no links) |
| 27 | Old app version | the old app had another bar; nothing is carried over | Not applicable (no stored data) |

## 4. Business rules and dependencies

### Business rules

No rule of the core data rules (DBC) is decided in the bar: it only draws. The page rules it obeys are AF-A1 to AF-A5, AF-A8 to AF-A10, AF-A12 (retired 2026-12-28) and AF-A13 of the PRD.

### Dependencies

| Operation | Features that use it |
|---|---|
| `getDashboard` | FEAT-001, FEAT-002, FEAT-003, FEAT-123, FEAT-124, FEAT-125, FEAT-126, FEAT-127, FEAT-128, FEAT-129, FEAT-132, FEAT-133, FEAT-134, FEAT-135, FEAT-136, FEAT-137, FEAT-138, FEAT-139, FEAT-140, FEAT-141, FEAT-143, FEAT-144, FEAT-145, FEAT-218 |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `app_settings` R | `autoFetchConsent`, `autoFetchSync`, `checkExtraLock`, `createBackup`, `disconnectDrive`, `disconnectGmail`, `dismissAlert`, `getAbout`, `getAlerts`, `getBond`, `getBonds`, `getGoals`, `getPrefs`, `listBackups`, `oauthCallback`, `removeExtraLock`, `restoreBackup`, `setExtraLock`, `setWatchSort`, `startDriveConnect`, `startGmailConnect`, `testEmailAlert`, `triggerSync`, `updatePrefs` |
| `alert` R | `clearAlerts`, `dismissAlert`, `getAbout`, `getAlert`, `getAlerts`, `getBond`, `getBonds`, `getGoals`, `getPrefs`, `markAllAlertsRead`, `triggerSync`, `updatePrefs` |
| `fetch_run` R | `createBond`, `getAbout`, `getAlerts`, `getBond`, `getBondDetail`, `getBondFacts`, `getGoals`, `getSyncState`, `lookupIsin`, `markChangesSeen`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync` |

| depends on → | FEAT-001 |
|---|---|
| FEAT-001 | — |

## 5. Paths

### Happy path

The owner opens the app and reaches search from any page.

- **Starting state:** the app is installed, unlocked and has no danger alert.
- **Steps:**
  1. The owner opens the app; the bar appears and the letters play one round.
  2. The owner looks at the sync icon and sees how old the data is.
  3. The owner taps the search icon.
  4. The Search page opens under the same bar.
- **Finished when:** the Search page is open and the bar has not changed.

### Alternate routes

| Route | What decides it | Steps | End state |
|---|---|---|---|
| A1 Alerts | a tap on the bell | 1, bell | the Alerts page is open |
| A2 Amounts | a tap on the eye | 1, eye | the amounts show or hide on every page |
| A3 No movement | "Remove animations" is on | 1 without the round | the whole name stands still |

### Error path for every step

| Step | Failure | What decides it | What the owner sees | What the owner can do |
|---|---|---|---|---|
| 1 | the engine does not start | the health check | the fault screen of the app, not the bar | tap "Try again" |
| 2 | the last sync failed | the outcome of the last sync | a red sync icon with a cross | tap it to sync again (with FEAT-219) |
| 2 | sync is not built yet | no action is connected | a grey icon named "Sync, coming soon" | wait for the feature |
| 3, 4 | none — a page of the app itself | — | — | — |

### Failures the app handles

A failed sync only; the bar itself makes no call that can fail.

### Screen states

Default, danger, no movement; sync: never, running, fresh, old, very old, failed, coming soon; bell with and without a number. All are drawn on the locked board.

### Flow diagram

```mermaid
flowchart LR
  open[App opened or unlocked] --> round[One round, 2.8 s] --> rest[Rest until 30 s] --> round
  rest --> away[Locked, hidden or animations off] --> still[Name stands still]
  still --> round
```

## 6. Flow edges

| Edge | Answer |
|---|---|
| Abandonment and return | The movement stops when the app is hidden and starts again on return (AC-3). |
| Prerequisites | The app is unlocked; before that the lock screen shows without a moving name. |
| Multi-actor steps | None — one owner. |
| Timing and expiry | One round each 30 seconds; the sync sign changes at 1 hour and at 12 hours. |
| Reversal | The eye is switched back with a second tap. |
| Cross-device continuation | Not supported: the state belongs to one phone. |
| End states | The bar has no end state; it stands as long as the app is open. |

## 7. Roles and data

### Roles

One role, the owner. A new owner sees a grey sync icon and no number at the bell; a returning owner sees the age of the last sync.

### Data collected and where it lives

| Input | Field | Rules | Where it lives |
|---|---|---|---|
| a tap on the eye | amounts hidden | hidden at the start | in the memory of the app; stored with the Settings features |

### Data per criterion

| Criterion | Data (element, action, rule) |
|---|---|
| AC-1 | none — a fixed layout. |
| AC-2 | none — the time only, nothing is stored. |
| AC-3 | none — a setting of the phone, read and never stored. |
| AC-4 | R E-alert.severity, R E-alert.is_read; AF-A1. |
| AC-5 | R E-fetch_run.finished_at; AF-A3. |
| AC-6 | R E-fetch_run.run_outcome; AF-A4, AF-A5. |
| AC-7 | R E-app_settings.is_amounts_hidden, R E-alert.is_read; AF-A2, AF-A8. |

### New data elements

None.

### History and deletion

None — the bar stores nothing.

### Error paths, their tests and safe answers

The failed sync is tested by TC-17, TC-18 and TC-23; the owner sees fixed words only.

## 8. Test cases

### Test cases

Every automated case carries its number in the name of the test. The test data is made up; after each test nothing stays stored. Owner of all cases: Claude.

| ID | Criterion | Kind | Given | Steps | Then | Level | Tags and automation | Priority |
|---|---|---|---|---|---|---|---|---|
| FEAT-001.TC-1 | AC-1 | positive | a phone of 412 dp | 1. Open a page. 2. Read the places from left to right | name, Search, Sync, eye, bell | widget | feature · automated | critical |
| FEAT-001.TC-2 | AC-1 | negative | as TC-1 | 1. Look for a drawer, a text field, a tab row and a page title | none is found | widget | feature · automated | critical |
| FEAT-001.TC-3 | AC-1 | boundary | a phone of 360 dp | 1. Open a page | the name does not touch Search; the bell ends 4 dp before the edge | widget | feature · automated | critical |
| FEAT-001.TC-4 | AC-2 | positive | the app is open | 1. Follow one round | the letters close from the last and open from the first; the glass keeps its size | widget | feature · automated | critical |
| FEAT-001.TC-5 | AC-2 | boundary | a round has ended | 1. Wait 27.199 seconds. 2. Wait 1 millisecond more | nothing moves before 30 seconds; then the next round starts | widget | feature · automated | critical |
| FEAT-001.TC-6 | AC-2 | negative | the app is locked | 1. Wait. 2. Unlock | nothing moves behind the lock; a round starts after each unlock | widget | feature · automated | critical |
| FEAT-001.TC-7 | AC-3 | negative | a round runs | 1. Hide the app. 2. Open it again | it stops and starts again on return | widget | feature · automated | critical |
| FEAT-001.TC-8 | AC-3 | positive | "Remove animations" is on | 1. Wait one round. 2. Switch it on during a round | nothing moves; the whole name stands | widget | feature · automated | critical |
| FEAT-001.TC-9 | AC-4 | positive | a danger alert | 1. Follow two rounds | one is green, one is red; the change happens while closed | widget | feature · automated | critical |
| FEAT-001.TC-10 | AC-4 | negative | no danger alert | 1. Follow 10 seconds | the name stays green | widget | feature · automated | critical |
| FEAT-001.TC-11 | AC-4 | positive | a danger alert, no movement | 1. Read the name with the screen reader | "DK Bond Alert, danger alert"; contrast at least 4.5 to 1 | widget | feature · automated | critical |
| FEAT-001.TC-12 | AC-5 | positive | last sync 0 minutes, 2 hours, 30 days ago | 1. Look at the sign | green tick; yellow or red sign with the time | widget | feature · automated | critical |
| FEAT-001.TC-13 | AC-5 | boundary | 59 minutes, 1 hour, 11 hours 59 minutes, 12 hours, 24 hours | 1. Look at the sign | tick, "1h", "11h" yellow, "12h" red, "1d" red | widget | feature · automated | critical |
| FEAT-001.TC-14 | AC-5 | negative | never synced | 1. Look at the icon and the bar | grey without a sign; no words about sync in the bar | widget | feature · automated | critical |
| FEAT-001.TC-15 | AC-6 | negative | sync is not built | 1. Tap the icon | it does nothing and is named "Sync, coming soon" | widget | feature · automated | critical |
| FEAT-001.TC-16 | AC-6 | negative | a sync runs | 1. Tap the icon | no second sync starts | widget | feature · automated | critical |
| FEAT-001.TC-17 | AC-6 | positive | a failed sync, last success 5 minutes ago | 1. Look at the icon | red with a cross; "Sync failed, last updated 5 min ago" | widget | feature · automated | critical |
| FEAT-001.TC-18 | AC-6 | boundary | a failed sync, never a success | 1. Look at the icon | "Sync failed, try again" | widget | feature · automated | critical |
| FEAT-001.TC-19 | AC-7 | positive | Dashboard is open | 1. Tap search. 2. Go back | the Search page opens; Back returns to Dashboard | widget | feature · automated | critical |
| FEAT-001.TC-20 | AC-7 | positive | amounts are hidden | 1. Tap the eye. 2. Tap the bell | the amounts show; the Alerts page opens and they still show | widget | feature · automated | critical |
| FEAT-001.TC-21 | AC-7 | negative | 0 alerts are not read | 1. Look at the bell | no number; it is named "Alerts" | widget | feature · automated | critical |
| FEAT-001.TC-22 | XC-1 | negative | the source files of the bar | 1. Read their imports | no database, file or network package | static | feature · automated | critical |
| FEAT-001.TC-23 | XC-2 | negative | a failed sync | 1. Read every word and name in the bar | only the fixed words; no code, address or path | widget | feature · automated | critical |
| FEAT-001.TC-24 | XC-3 | negative | the bar with a connected sync | 1. Wait one minute without a tap | 0 calls | widget | feature · automated | critical |
| FEAT-001.TC-25 | XC-4 | positive | every sync state | 1. Check touch areas, names and contrast | 48 dp, a name each, words 4.5 to 1, the sync icon 3 to 1 in every state | widget | feature · automated | critical |
| FEAT-001.TC-26 | XC-4 | boundary | 320 dp, 200 % text, 120 alerts | 1. Open the bar | nothing is cut off | widget | feature · automated | critical |
| FEAT-001.TC-27 | XC-4 | positive | a screen reader | 1. Read the name | read once as "DK Bond Alert" | widget | feature · automated | critical |
| FEAT-001.TC-28 | XC-4 | positive | Retired 2026-12-28, not run. Before: a phone with TalkBack on | 1. Move through the bar from left to right | each icon is read with its name and state | manual | regression · manual only | scheduled |
| FEAT-001.TC-29 | XC-5 | boundary | the app is open | 1. Count the pictures of 30 seconds | at most 42 | widget | feature · automated | critical |
| FEAT-001.TC-30 | XC-5 | boundary | the real app on the phone | 1. Measure the processor for one minute without a touch | at most 3 % of one core | manual | regression · manual only | scheduled |
| FEAT-001.TC-31 | XC-5 | negative | a round runs on a busy phone | 1. Skip steps past the last one | the round ends and the rest starts | widget | feature · automated | critical |

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-1 | TC-2 | TC-3 |
| AC-2 | TC-4 | TC-6 | TC-5 |
| AC-3 | TC-8 | TC-7 | not applicable — covered by the other kinds |
| AC-4 | TC-9, TC-11 | TC-10 | not applicable — covered by the other kinds |
| AC-5 | TC-12 | TC-14 | TC-13 |
| AC-6 | TC-17 | TC-15, TC-16 | TC-18 |
| AC-7 | TC-19, TC-20 | TC-21 | not applicable — covered by the other kinds |
| XC-1 | not applicable — covered by the other kinds | TC-22 | not applicable — covered by the other kinds |
| XC-2 | not applicable — covered by the other kinds | TC-23 | not applicable — covered by the other kinds |
| XC-3 | not applicable — covered by the other kinds | TC-24 | not applicable — covered by the other kinds |
| XC-4 | TC-25, TC-27, TC-28 | not applicable — covered by the other kinds | TC-26 |
| XC-5 | not applicable — covered by the other kinds | TC-31 | TC-29, TC-30 |
| XC-6, XC-7 | none — nothing to test | — | — |

### Results

| Case | Status | Environment | Date | Tester | Defect or note |
|---|---|---|---|---|---|
| TC-1 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-2 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-3 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-4 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-5 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-6 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-7 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-8 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-9 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-10 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-11 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-12 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-13 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-14 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-15 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-16 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-17 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-18 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-19 | passed | `app_router_test.dart` | 2026-12-25 | Claude | — |
| TC-20 | passed | `app_router_test.dart` | 2026-12-25 | Claude | — |
| TC-21 | passed | `feat001_top_bar_rules_test.dart` | 2026-12-25 | Claude | — |
| TC-22 | passed | `feat001_top_bar_rules_test.dart` | 2026-12-25 | Claude | — |
| TC-23 | passed | `feat001_top_bar_rules_test.dart` | 2026-12-25 | Claude | — |
| TC-24 | passed | `feat001_top_bar_rules_test.dart` | 2026-12-25 | Claude | — |
| TC-25 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-26 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-27 | passed | `app_frame_test.dart` | 2026-12-25 | Claude | — |
| TC-28 | retired, not run | phone | 2026-12-28 | — | retired by the Developer, issue #504 |
| TC-29 | passed | `glass_title_test.dart` | 2026-12-25 | Claude | — |
| TC-30 | passed (2.4 %) | the Developer's phone, real app | 2026-12-25 | Claude | — |
| TC-31 | passed | `glass_title_test.dart` | 2026-12-26 | Claude | found by audit E29 |

### Exploratory charter

Not required — risk class Low.

## 9. Open questions, assumptions and decisions

### Open questions

| # | Question | Owner | Resolve by | Status | Blocks |
|---|---|---|---|---|---|
| 1 | Does sync get its own page or start from the icon? | the Developer | before FEAT-219 | deferred | nothing in this spec |

### Decision log

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-12-25 | the Developer | Glass name with moving letters; the glass keeps its size (Move 2) | brand on every page |
| 2026-12-25 | the Developer | Search, Sync, eye, bell; no avatar; no words about sync | room in the bar |
| 2026-12-25 | the Developer | The danger colour changes once per round, never as a quick blink | calm to look at |
| 2026-12-25 | the Developer | One round each 30 seconds, always on, no switch in Settings | an endless movement used 43 % of one core; this uses 2.4 % |

### Assumptions

1. We assume the phone's "Remove animations" switch is the right way to stop the movement, because Android offers it for this. If that is not true, a switch in Settings must be revisited.

### Boundaries for the builder

1. Do not add an endless animation to the bar.
2. Do not call the engine from the bar; the app hands it its state.
3. Do not change the locked boards; a new look is a new board.

## 10. Review record

### Review record

| Field | Value |
|---|---|
| Spec version reviewed | none yet — 0.5.0 is in review |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0; core items (risk class Low) |
| Reviewers by role | the Developer — product owner; AGY and Kimi — with the audit of the next feature |
| Where | the pull request from `contract-upgrade` into `feat` |
| In review → verdict | 2026-12-25 → open |
| Outcome | open |
| Rationale | This spec was written after the code, on the same day: the design was locked by the Developer first, and the missing spec was found by the tracking check. |
| Open risks | none; the walk with TalkBack (TC-28) is retired since 2026-12-28 |
| Conditions and deadlines | the review ends before FEAT-219 is built, because it uses this spec |
| Follow-ups | FEAT-219, FEAT-220 and FEAT-232 connect the real states |

### Review items

| Item | Status | Note |
|---|---|---|
| Clarity | open | waits for the reviewers |
| Completeness | open | waits for the reviewers |
| Testability | open | waits for the reviewers |

## 11. Four-layer outline

- **Front end:** page App shell (all pages), locked board `design/frontend/stitch/confirmed/app_frame/`; components E1 Top App Bar, E15 IconButton, E20 Badge, E21 Tooltip; states — E1: default · loading skeleton · empty · error+retry · permission/disabled; edge: long text, missing data; E15: default · pressed · focused · disabled; edge: long label ellipsis, missing value; E20: default · pressed · focused · disabled; edge: long label ellipsis, missing value; E21: default · pressed · focused · disabled; edge: long label ellipsis, missing value.
- **Contract:** `getDashboard` GET /, request: fy (query); month (query) → 200, 401, 429, 500 (* = required) — linked, never copied: `contracts/openapi.yaml`.
- **Database:** `app_settings` R, `alert` R, `fetch_run` R; all existing tables of the locked schema (`design/db/schema.sql`); migration: no.
- **Back end:** controller → service `dashboard_service` → repository; reads only; authorization: the nonce guard (SEC-15) before routing, then the service rules.
- **Privacy:** `app_settings.email_address` (retention per `design/db/governance/retention-and-erasure.json`).
- **Security:** SEC-01, SEC-09, SEC-15.
- **Non-functional:** NFR-OBS-003, NFR-PERF-002, NFR-UX-001, NFR-UX-002, NFR-UX-003; no stricter per-feature target.
- **Constraints:** DC-001, DC-011, DC-014, DC-023.
- **Domain entities:** App Settings, Alert, Fetch Run.
- **Observability:** `request_summary` per operation; no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.

## 12. Impact and launch

### Breaking-change test

| Condition | This feature |
|---|---|
| Removes or renames a field, endpoint or parameter | no — the contract is not changed |
| Adds a required input | no |
| Tightens validation | no |
| Changes a field's type or meaning | no |
| Alters status codes, error shapes or event behaviour | no |

Result: not breaking.

### Parallel window

Not applicable — no breaking change.

### Data migration

None — no table or column changes.

### Downstream impact

| Area | Impact | Decision |
|---|---|---|
| Tests | the tests of the frame carry the numbers of §8 | accept |
| Other features | FEAT-218, FEAT-219, FEAT-220 and FEAT-232 use this bar | accept |
| Security, privacy, store, cost | none | accept |

Decided by Claude for the Developer, 2026-12-25, PROVISIONAL.

### Additive changes

1. No existing field removed or renamed — yes, confirmed.
2. No existing parameter made required — yes, confirmed.
3. No existing behaviour of the engine altered — yes, confirmed.

### Launch records

- **Analytics events, experiment, flag, stages, kill switch, sunset plan:** not applicable — nothing leaves the phone, and the bar is part of every page.
- **Success measure:** at most 3 % of one core over a minute, measured before each release.
- **Rollback:** the release before this one.
- **User communication:** one line in the release notes.
- **Support, localisation, store:** not applicable — no new words outside the app and no store listing.

## 13. Approval and version history

- **Outline approval:** the Developer, 2026-12-25: "Top bar: final design 6 - locked, all good", and the order to write this specification.
- **Approval of the whole spec:** open (§10).
- **Readiness:** the look is built and tested; the review of this spec is open.
- **Version history:**
  1. 0.1.0 · 2026-12-25 · scaffold from the locked sources.
  2. 0.5.0 · 2026-12-25 · all sections written after the code; 30 test cases with their results; in review.
  3. 0.6.0 · 2026-12-26 · audit E29: the movement ends on a busy phone (TC-31) and stays still while the app is hidden (TC-7); the grey of "never synced" is darker, 3 to 1 or more (TC-25); more proof in TC-12 and TC-18; retired copies left out of §4.
  4. 0.6.1 · 2026-12-28 · the lines of §4 name markChangesSeen (FE-D-51, FEAT-047); no criterion and no test case changes.
  5. 0.7.0 · 2026-12-28 · TalkBack is retired by the Developer (the owner is the only user and does not use it): AC-4 (3), the names in XC-4 and TC-28; touch size, contrast and large letters stay; no number is deleted.
  6. 0.7.1 · 2026-12-30 · Linked requirements named, so the matrix finds their tests; no function changes.

**Linked requirements**: FEAT-001: FEAT-218
