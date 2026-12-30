# FEAT-118 Local-first + no double-post

| | |
|---|---|
| Feature | FEAT-118 Local-first + no double-post |
| Spec version | 0.2.3 |
| Status | In review |
| Template | 1.0.0 |
| User story | As the owner, I want one tap on Save to store my entry once, also when the app or the engine stops in the middle, so that no bond and no payment ever stands there twice. |
| Page and design | Portfolio · `design/frontend/stitch/confirmed/portfolio/` · E11 Banner, F19 Action bar |
| Contract | `applyLookup` POST /watch/lookup/applied, `archiveGoal` POST /goals/{goalId}/archive, `autoFetchConsent` POST /prefs/auto-fetch/consent, `autoFetchSync` POST /prefs/auto-fetch/sync, `checkExtraLock` POST /backups/extra-lock/check, `clearAlerts` POST /alerts/clear, `createBackup` POST /backups, `createBond` POST /bonds, `createGoal` POST /goals, `createPayment` POST /bonds/{bondId}/payments, `disconnectDrive` POST /drive/disconnect, `disconnectGmail` POST /gmail/disconnect, `dismissAlert` POST /alerts/{alertId}, `dismissUpdate` POST /about/update/dismiss, `markAllAlertsRead` POST /alerts/read-all, `markChangesSeen` POST /watch/bonds/{bondId}/seen, `moveBond` POST /bonds/{bondId}/move, `refreshBondFacts` POST /bonds/{bondId}/refresh, `refreshWatchlist` POST /watch/refresh, `removeExtraLock` POST /backups/extra-lock/remove, `removeInvalidBond` POST /bonds/{bondId}/remove-invalid, `restoreBackup` POST /backups/{backupId}/restore, `retryFeedback` POST /feedback/retry, `sendFeedback` POST /feedback, `setExtraLock` POST /backups/extra-lock, `setListingStatus` POST /bonds/{bondId}/listing-status, `setWatchSort` POST /watch/sort, `testEmailAlert` POST /prefs/email/test, `triggerSync` POST /sync, `updateBond` PATCH /bonds/{bondId}, `updateGoal` PATCH /goals/{goalId}, `updatePayment` PATCH /payments/{paymentId}, `updatePrefs` PATCH /prefs — `contracts/openapi.yaml` |
| Tables | `monthly_payment` U, `saved_answer` CDR — `design/db/schema.sql` |
| Glossary terms | Idempotency key, Sync |
| NFR | NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003 |
| Security | SEC-01, SEC-03, SEC-05, SEC-09, SEC-11, SEC-12, SEC-14, SEC-15, SEC-18, SEC-20 |
| Interface | IR-001, IR-002, IR-003, IR-004 |
| Constraints | DC-001, DC-005, DC-008, DC-010, DC-011, DC-013, DC-014, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · High · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude, helper Builder 2); moved from `docs/planning/watchlist-sync.md` 0.4.0 |
| Outline approval | the Developer, 2026-12-30 (line 13 of the audit report of tab 1: "a save is remembered for good"); the page itself PROVISIONAL |
| Reviewer | pending |
| Content hash | 370cee081f6385ad98fd34a0e6c66628480eeda2570b93f07455dc8262127937 |

## 1. Goal and non-goals

- **Problem:** the owner taps Save, the answer does not arrive, and they tap again; before version 6 of the database the engine forgot its answers when it stopped, so a second tap after a new start was a new save.
- **Goal:** one filled form is stored once, whatever stops in between, and a repeat gets the answer of the first tap.
- **Non-goals:**
  1. The pages of the Portfolio that keep their key while the app is closed (DBC-54) — not built, because these pages do not exist yet. Their criteria are added here before Move to Portfolio is built.
  2. The offline view of holdings and of the payment sheet — the same pages, the same moment.
  3. The words on the screen after a failed save — FEAT-042 Error/offline + Retry (save/move/load).

## 2. Acceptance criteria

### Terms used in the criteria

- **Write:** an operation of the contract that needs the header Idempotency-Key.
- **Key:** the value of that header, one UUID version 4 for one filled form.
- **Repeat:** the same method, address, If-Match and body with the same key.
- **Kept answer:** status, body, ETag and Location of the first answer, one row in `saved_answer`.

### Functional requirements

| ID | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-118.FR-001 | When a repeat of an answered write arrives, the engine shall send the kept answer and change nothing. | Must | DBC-53 | no | a second tap is no second bond | Implemented | test | AC-1 |
| FEAT-118.FR-002 | If a write was refused, then the engine shall keep no answer. | Must | DBC-53 | no | the owner can correct the form and try again | Implemented | test | AC-1 |
| FEAT-118.FR-003 | If a key is not a UUID version 4 or was used for another request, then the engine shall refuse the write. | Must | DBC-53 | no | a key stands for one request | Implemented | test | AC-2 |
| FEAT-118.FR-004 | The engine shall store a write and its answer in one transaction. | Must | DBC-53 | no | a stop in between leaves both or neither | Implemented | test | AC-3 |
| FEAT-118.FR-005 | The engine shall keep an answer for 24 hours, also after a new start. | Should | DBC-53 | no | long enough for a repeat | Implemented | test | AC-3 |
| FEAT-118.FR-006 | When a watched bond is removed, the engine shall delete the kept answers that name its entry. | Must | DBC-32 | no | Remove leaves no trace | Implemented | test | AC-3 |

### Acceptance criteria

1. **FEAT-118.AC-1** (FR-001, FR-002) — Given a write was answered, when the app sends it again with the same key, then (1) the same status, body and ETag come back, (2) the entry stands there once, and (3) a write that was refused is judged anew. Data: C E-saved_answer.idempotency_key, R E-saved_answer.answer_body; DBC-53.
2. **FEAT-118.AC-2** (FR-003) — Given a write, when its key is missing, is no UUID version 4 or was used for another request, then (1) the engine answers 400 for a wrong key and 422 for a used one, and (2) the stored entries stay as they were. Data: R E-saved_answer.request_digest; DBC-53.
3. **FEAT-118.AC-3** (FR-004, FR-005, FR-006) — Given a save was stored and the engine stopped before its answer arrived, when the same request comes again after the start and within 24 hours, then (1) the first answer comes back and (2) the bond stands there once. Data: C E-saved_answer.answer_body, R E-saved_answer.answered_at; DBC-53.

### Cross-cutting criteria (security, accessibility, privacy, performance, audit)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-118.XC-1 | performance (DBC-53) | Given 1,000 answers of the same day, when the next write is stored, then (1) every answer of the last 24 hours stays. |
| FEAT-118.XC-2 | SEC-01, SEC-15 (DBC-53) | Given a kept answer, when its request comes without the nonce of this start, then (1) the engine answers 401 and (2) the stored rows stay as they were. |
| FEAT-118.XC-3 | SEC-05, SEC-09, SEC-18 (DBC-53) | Given a key that is wrong or used, when the engine refuses it, then (1) the answer holds a fixed code and a sentence, without the key, a table name or a statement, and (2) the text of the key never becomes a part of a statement. Given any built address or any kind of error, when the engine refuses or fails, then (3) a missing or wrong nonce gets 401 before anything runs, and (4) the answer carries the number of the request and nothing of the inside. |
| FEAT-118.XC-4 | SEC-03, SEC-11, SEC-12, SEC-14, SEC-20 (DBC-53) | Given a repeat, when it is answered, then (1) no website is asked, (2) no stored value changes, also not the hidden amounts, and (3) no kept row holds the nonce. The feature draws nothing of its own, so the preview of the app (SEC-12) stays as it is. |
| FEAT-118.XC-5 | accessibility, analytics | none — the feature has no screen of its own and sends no use data. |

### Criteria that do not apply

- **Copy and localisation:** no words on a screen; the words of a failed save belong to FEAT-042.
- **Defaults, lists, notifications:** none — nothing is shown.
- **Destructive actions:** old answers go away by age; a bond is never touched by that.

## 3. Edge cases

| # | Kind | Scene and expected result | Mark |
|---|---|---|---|
| 1 | Empty | no kept answer: the write is a first one (AC-1) | Blocker |
| 2 | Duplicate | the same request twice: one entry (AC-1) | Blocker |
| 3 | Permission | a request without the nonce is refused (XC-2) | Blocker |
| 4 | Outside-call failure | none — a repeat asks no website (XC-4) | Not applicable (no outside call) |
| 5 | Concurrency | two taps at the same moment: the second waits for the transaction of the first; other threads never join it (AC-3) | Blocker |
| 6 | Boundary values | 23 hours, 25 hours, 1,000 answers (AC-3, XC-1) | Blocker |
| 7 | Malformed data | a key that is empty, too long or of another version (AC-2) | Blocker |
| 8 | Timing and interruption | the engine stops before the answer is stored: neither the bond nor the answer is there (AC-3) | Blocker |
| 9 | Special characters | a quotation mark in the key is refused (XC-3) | Blocker |
| 10 | Three kinds of empty | an answer without a body is repeated without a body (AC-3) | Blocker |
| 11 | Time | the clock of the phone moves back by more than a day: the answer goes away (AC-3) | Blocker |
| 12 | Must-not rules | a refusal must not be kept (AC-1) | Blocker |
| 13 | Blockers versus accepted risks | every blocker of this table has a test in §8 | Not applicable (a summary row) |
| 14 | State check | a changed bond with an old If-Match is another request (AC-2) | Blocker |
| 15 | Network loss mid-action | the hop stays on the phone; a lost answer is repeated (AC-3) | Blocker |
| 16 | Scale limits | 1,000 answers in a day (XC-1) | Blocker |
| 17 | Role change mid-session | none — one role | Not applicable (one role) |
| 18 | Partial success | none — a save and its answer are one transaction (AC-3) | Not applicable (one transaction) |
| 19 | Combined conditions | a repeat after a new start and after Remove: the kept answer is gone (AC-3) | Blocker |
| 20 | Error copy | fixed code and sentence (XC-3) | Blocker |
| 21 | Offline and sync conflict | the engine answers without internet; a save needs none (XC-4) | Blocker |
| 22 | App lifecycle | a new start of the engine (AC-3); a page that keeps its key while the app is closed is DBC-54 | Accepted risk (owner: the Developer; closed with Move to Portfolio) |
| 23 | Rate limit reached | none — a repeat counts like every request | Not applicable (rule of the engine) |
| 24 | Edit conflict | If-Match is a part of the request, so the key counts for one version (AC-2) | Blocker |
| 25 | Other user's data | none — one owner on one phone | Not applicable (one owner) |
| 26 | Deep link into the feature | none — the feature has no page | Not applicable (no page) |
| 27 | Old app version | a database of version 2 to 5 is updated and keeps every value (AC-3) | Blocker |

## 4. Business rules and dependencies

### Business rules

1. DBC-53: a write, its key and its answer are stored in one transaction; for 24 hours a repeat changes nothing.
2. DBC-32: a removed bond leaves no trace, so its kept answers go too.
3. DBC-54: the later pages of the Portfolio keep their key until the answer came; not built.

### Dependencies

| Operation | Features that use it |
|---|---|
| `applyLookup` | FEAT-012, FEAT-014, FEAT-118 |
| `archiveGoal` | FEAT-070, FEAT-118 |
| `autoFetchConsent` | FEAT-118, FEAT-164 |
| `autoFetchSync` | FEAT-118, FEAT-164 |
| `checkExtraLock` | FEAT-118, FEAT-163 |
| `clearAlerts` | FEAT-007, FEAT-118 |
| `createBackup` | FEAT-118, FEAT-163 |
| `createBond` | FEAT-009, FEAT-011, FEAT-012, FEAT-013, FEAT-014, FEAT-020, FEAT-021, FEAT-042, FEAT-118, FEAT-242, FEAT-243, FEAT-246 |
| `createGoal` | FEAT-032, FEAT-050, FEAT-060, FEAT-061, FEAT-063, FEAT-072, FEAT-118 |
| `createPayment` | FEAT-098, FEAT-108, FEAT-118 |
| `disconnectDrive` | FEAT-118, FEAT-163 |
| `disconnectGmail` | FEAT-118, FEAT-160, FEAT-210 |
| `dismissAlert` | FEAT-007, FEAT-118, FEAT-162, FEAT-178 |
| `dismissUpdate` | FEAT-118, FEAT-213, FEAT-214 |
| `markAllAlertsRead` | FEAT-007, FEAT-118 |
| `markChangesSeen` | FEAT-047, FEAT-118 |
| `moveBond` | FEAT-026, FEAT-030, FEAT-031, FEAT-033, FEAT-115, FEAT-118 |
| `refreshBondFacts` | FEAT-103, FEAT-114, FEAT-118 |
| `refreshWatchlist` | FEAT-042, FEAT-047, FEAT-118 |
| `removeExtraLock` | FEAT-118, FEAT-163 |
| `removeInvalidBond` | FEAT-042, FEAT-113, FEAT-118 |
| `restoreBackup` | FEAT-118, FEAT-163 |
| `retryFeedback` | FEAT-118, FEAT-210 |
| `sendFeedback` | FEAT-118, FEAT-210 |
| `setExtraLock` | FEAT-118, FEAT-163 |
| `setListingStatus` | FEAT-103, FEAT-118 |
| `setWatchSort` | FEAT-045, FEAT-118 |
| `testEmailAlert` | FEAT-118, FEAT-160 |
| `triggerSync` | FEAT-047, FEAT-080, FEAT-087, FEAT-118, FEAT-123, FEAT-186, FEAT-219, FEAT-220 |
| `updateBond` | FEAT-018, FEAT-035, FEAT-042, FEAT-118, FEAT-242, FEAT-246 |
| `updateGoal` | FEAT-074, FEAT-118 |
| `updatePayment` | FEAT-098, FEAT-106, FEAT-107, FEAT-110, FEAT-111, FEAT-112, FEAT-113, FEAT-115, FEAT-118 |
| `updatePrefs` | FEAT-118, FEAT-151, FEAT-156, FEAT-157, FEAT-158, FEAT-160, FEAT-161, FEAT-162 |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `monthly_payment` U | `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getGoalDetail`, `getGoals`, `getPayments`, `searchEntities` |
| `saved_answer` CDR | none |

| depends on → | FEAT-118 |
|---|---|
| FEAT-118 | — |

What crosses the links: the kept answer only. The feature changes no body and no status of these operations; it repeats them.

## 5. Paths

### Happy path

The answer of a save gets lost, and the second tap brings it back.

- **Starting state:** a form of the Watchlist is filled, and the app made one key for it.
- **Steps:**
  1. The owner taps Save; the engine stores the bond and its answer.
  2. The engine stops before the answer arrives; the app shows the box of a failed save.
  3. The owner taps Try again; the app sends the same key.
  4. The engine sends the kept answer.
- **Finished when:** the app shows the saved bond, and the bond stands in the Watchlist once.

### Alternate routes

| Route | What decides it | Steps | End state |
|---|---|---|---|
| A1 First save | no row has this key | 1 | the bond and its answer are stored |
| A2 Corrected form | the first try was refused | 1, corrected, 1 | the corrected form is stored |

### Error path for every step

| Step | Failure | What decides it | What the owner sees | What the owner can do |
|---|---|---|---|---|
| 1 | the storage is full or fails | the transaction is taken back | the red box "Could not save the bond" | tap Try again |
| 2 | the engine is gone | no answer in the time limit | the same box | tap Try again |
| 3 | the form was changed under the old key | the mark of the request differs | the same box | save again; the app makes a new key |
| 4 | the answer is older than 24 hours | the time of the row | the bond is refused as already in the Watchlist | open the bond |

### Failures the app handles

400 and 422 of a wrong or used key; the app makes the keys itself, so the owner meets them only after a mistake in the app.

### Screen states

None of its own — the states of a save belong to FEAT-042.

### Flow diagram

```mermaid
flowchart LR
  tap[Write with a key] --> known{Key known?}
  known -->|no| store[Store the entry and the answer together] --> answer[Answer]
  known -->|yes, same request| keptrow[Kept answer] --> answer
  known -->|yes, another request| refuse[422]
```

## 6. Flow edges

| Edge | Answer |
|---|---|
| Abandonment and return | An answer nobody asks for goes away after 24 hours. |
| Prerequisites | The nonce of this start and a key. |
| Multi-actor steps | None — one owner. |
| Timing and expiry | 24 hours. |
| Reversal | A saved bond is removed with Remove; its kept answers go with it. |
| Cross-device continuation | Not supported: the rows belong to one phone. |
| End states | Stored once with its answer, or not stored; a refusal is not kept. |

## 7. Roles and data

### Roles

One role, the owner. New and returning owner see the same.

### Data collected and where it lives

| Input | Field | Rules | Where it lives |
|---|---|---|---|
| one tap on Save | the key made by the app | UUID version 4 | `saved_answer.idempotency_key` |
| the request | its SHA-256 mark | 64 signs | `saved_answer.request_digest` |

### Data per criterion

| Criterion | Data (element, action, rule) |
|---|---|
| AC-1 | C E-saved_answer.idempotency_key, R E-saved_answer.answer_body; DBC-53. |
| AC-2 | R E-saved_answer.request_digest; DBC-53. |
| AC-3 | C E-saved_answer.answer_body, R E-saved_answer.answered_at; DBC-53. |

### New data elements

The seven columns of `saved_answer`; definition, size, values and owner stand in `design/db/coverage/data-requirements-inventory.json` and `design/db/dictionary.json` (CR-047).

### History and deletion

No history. A row goes after 24 hours or with the bond it names.

### Error paths, their tests and safe answers

The refusals are tested by TC-2, TC-3, TC-16 and TC-17; each answer has a fixed code and a sentence.

## 8. Test cases

### Test cases

Every automated case carries its number in the name of the test. The test data is made up; after each test nothing stays stored. Owner of all cases: Claude.

| ID | Criterion | Kind | Given | Steps | Then | Level | Tags and automation | Priority |
|---|---|---|---|---|---|---|---|---|
| FEAT-118.TC-1 | AC-1 | positive | a stored bond | 1. Send the save again with its key | the same status, body and ETag; one bond | integration | feature · automated | critical |
| FEAT-118.TC-2 | AC-2 | negative | a stored bond | 1. Send another broker with the same key. 2. Send a change with it | 422 both times; one bond | integration | feature · automated | critical |
| FEAT-118.TC-3 | AC-2 | negative | keys that are empty, short, too long or of version 1 | 1. Save with each key | 400; no bond | integration | feature · automated | critical |
| FEAT-118.TC-4 | AC-1 | negative | a save that was refused for its risk | 1. Fetch a better rating. 2. Save with the same key | 201 | integration | feature · automated | critical |
| FEAT-118.TC-5 | XC-1 | boundary | 1,000 newer answers of the same day | 1. Save. 2. Store 1,000 answers. 3. Save another. 4. Repeat the first | the first answer comes back | integration | feature · automated | critical |
| FEAT-118.TC-6 | AC-3 | positive | databases of version 5, 4, 3 and 2 with bonds | 1. Start the new engine | every bond and every value is there | integration | feature · automated | critical |
| FEAT-118.TC-7 | AC-3 | negative | the new table | 1. Write a wrong value into each column | the database refuses it | integration | feature · automated | critical |
| FEAT-118.TC-8 | AC-3 | positive | a stored bond | 1. Start the engine again. 2. Send the save again | the first answer; one bond | integration | feature · automated | critical |
| FEAT-118.TC-9 | AC-3 | positive | a stored sort order | 1. Start again. 2. Send it again | 204 without a body | integration | feature · automated | critical |
| FEAT-118.TC-10 | AC-3 | negative | the answer cannot be stored | 1. Save. 2. Save again | 500 and nothing stored; then 201 | integration | feature · automated | critical |
| FEAT-118.TC-11 | AC-3 | negative | a save without the needed confirmation | 1. Save | 409 and no kept answer | integration | feature · automated | critical |
| FEAT-118.TC-12 | AC-3 | boundary | an answer 23 hours, 25 hours and minus 25 hours old | 1. Write something else | kept at 23 hours, gone at the others | integration | feature · automated | critical |
| FEAT-118.TC-13 | AC-3 | positive | two stored bonds | 1. Remove one | no kept answer names it; the other stays | integration | feature · automated | critical |
| FEAT-118.TC-14 | AC-3 | positive | a fetched bond | 1. Save and follow the transactions | one transaction | integration | feature · automated | critical |
| FEAT-118.TC-15 | AC-3 | negative | an open transaction of a write | 1. Read from another thread | it has its own connection | integration | feature · automated | critical |
| FEAT-118.TC-16 | XC-2 | negative | a kept answer | 1. Send the same key without the nonce | 401; the rows stay | integration | feature · automated | critical |
| FEAT-118.TC-17 | XC-3 | negative | a kept answer | 1. Send a key with quotation marks. 2. Send the used key with another broker | 400 and 422 without key, table or statement; the rows stay | integration | feature · automated | critical |
| FEAT-118.TC-18 | XC-4 | negative | a kept answer; every website is a trap | 1. Send the save again | 201, no website asked, no value changed, no nonce in a row | integration | feature · automated | critical |
| FEAT-118.TC-19 | XC-3 | negative | every built address | 1. Ask each without the nonce, with an empty one and with a wrong one | 401 each time; nothing ran and the database stays the same | integration | feature · automated | critical |
| FEAT-118.TC-20 | XC-3 | negative | the built addresses and the contract | 1. Compare both lists | every built address is written in the contract | integration | feature · automated | critical |
| FEAT-118.TC-21 | XC-3 | negative | the list of the kinds of error | 1. Compare it with the file of the errors | every kind is in the list of TC-22 | integration | feature · automated | critical |
| FEAT-118.TC-22 | XC-3 | negative | each kind of error, made from an inner error with a statement, a path and the nonce | 1. Let an address fail with it | a problem with the number of the request, without any of the inner words | integration | feature · automated | critical |
| FEAT-118.TC-23 | XC-3 | negative | the code of the engine | 1. Look for a sentence made of another error | there is none | integration | feature · automated | critical |

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-1 | TC-4 | not applicable — covered by the other kinds |
| AC-2 | not applicable — covered by the other kinds | TC-2, TC-3 | not applicable — covered by the other kinds |
| AC-3 | TC-6, TC-8, TC-9, TC-13, TC-14 | TC-7, TC-10, TC-11, TC-15 | TC-12 |
| XC-1 | not applicable — covered by the other kinds | not applicable — covered by the other kinds | TC-5 |
| XC-2 | not applicable — covered by the other kinds | TC-16 | not applicable — covered by the other kinds |
| XC-3 | not applicable — covered by the other kinds | TC-17, TC-19, TC-20, TC-21, TC-22, TC-23 | not applicable — covered by the other kinds |
| XC-4 | not applicable — covered by the other kinds | TC-18 | not applicable — covered by the other kinds |
| XC-5 | none — nothing to test | — | — |

### Results

| Case | Status | Environment | Date | Tester | Defect or note |
|---|---|---|---|---|---|
| TC-1 | pass | GitHub, `test_feat047_sync.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-2 | pass | GitHub, `test_feat047_sync.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-3 | pass | GitHub, `test_feat047_sync.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-4 | pass | GitHub, `test_feat047_sync.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-5 | not run | GitHub, `test_feat047_sync.py` | — | the job engine-tests | changed with CR-049; the result comes with the pull request |
| TC-6 | pass | GitHub, `test_feat118_version_6.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-7 | pass | GitHub, `test_feat118_version_6.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-8 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-9 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-10 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-11 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-12 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-13 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-14 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-15 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-16 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-17 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-18 | pass | GitHub, `test_feat118_replays.py` | 2026-12-30 | the job engine-tests | commit 44ea417d7 |
| TC-19 | not run | GitHub, `test_feat118_every_door.py` | 2026-12-31 | the job engine-tests | waits for the run on GitHub |
| TC-20 | not run | GitHub, `test_feat118_every_door.py` | 2026-12-31 | the job engine-tests | waits for the run on GitHub |
| TC-21 | not run | GitHub, `test_feat118_every_door.py` | 2026-12-31 | the job engine-tests | waits for the run on GitHub |
| TC-22 | not run | GitHub, `test_feat118_every_door.py` | 2026-12-31 | the job engine-tests | waits for the run on GitHub |
| TC-23 | not run | GitHub, `test_feat118_every_door.py` | 2026-12-31 | the job engine-tests | waits for the run on GitHub |

### Exploratory charter

Test Plan §9.10, 30 minutes on the practice app before the release that brings version 6 of the database: tap Save ten times, close the app while it saves, open it and save again. Not run yet.

## 9. Open questions, assumptions and decisions

### Open questions

| # | Question | Owner | Resolve by | Status | Blocks |
|---|---|---|---|---|---|
| 1 | Where does the app keep the key of a payment while it is closed? | Claude | before Move to Portfolio | deferred | nothing in this version |

### Decision log

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-12-30 | the Developer | A save is remembered in the database (line 13 of the audit report) | the engine forgot its answers when it stopped |
| 2026-12-30 | Claude | One table, 24 hours, 500 rows, the same transaction (`design/db/adr/0019-a-save-is-remembered.json`) | no write without its answer |
| 2026-12-30 | the Developer | The limit of 500 rows is dropped: an answer stays the full 24 hours (line 20 of the audit report, `design/db/adr/0020-a-failed-job-is-kept.json`) | the promise is 24 hours, not 500 answers |

### Assumptions

1. We assume 24 hours are enough for a repeat, because the owner taps Try again within minutes. If that is not true, the time in `answers.py` must be revisited.

### Boundaries for the builder

1. Do not keep a refusal.
2. Do not store an answer outside the transaction of its write.
3. Do not change the body or the status of an operation here.

## 10. Review record

### Review record

| Field | Value |
|---|---|
| Spec version reviewed | none yet — 0.2.0 is in review |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0; the whole list (risk class High) |
| Reviewers by role | the Developer — product owner; Kimi — developer, tester and security reviewer |
| Where | pull request 560 |
| In review → verdict | 2026-12-30 → open |
| Outcome | open |
| Rationale | This page was written after the code, on the same day: the criteria stood in `docs/planning/watchlist-sync.md`, and the tracking check asked for a page of its own. |
| Open risks | the pages of the Portfolio do not keep their key yet (DBC-54); owner: the Developer |
| Conditions and deadlines | the review ends before pull request 560 is merged |
| Follow-ups | the criteria of DBC-54 with Move to Portfolio |

### Review items

| Item | Status | Note |
|---|---|---|
| Clarity | open | waits for the reviewers |
| Completeness | open | waits for the reviewers |
| Consistency | open | waits for the reviewers |
| Correctness | open | waits for the reviewers |
| Testability | open | waits for the reviewers |
| Scope | open | waits for the reviewers |
| Contracts and data | open | waits for the reviewers |
| Release safety | open | waits for the reviewers |
| Dependencies | open | waits for the reviewers |

## 11. Four-layer outline

- **Front end:** page Portfolio, locked board `design/frontend/stitch/confirmed/portfolio/`; components E11 Banner, F19 Action bar; states — E11: default · loading (if async) · empty · error+retry; edge: long text wrap, missing value; F19: default · saving(lock) · error(strip) · empty n/a.
- **Contract:** `applyLookup` POST /watch/lookup/applied, request: Idempotency-Key (header, required); body {isin*} → 200, 400, 401, 404, 413, 415, 422, 429, 500, 502; `archiveGoal` POST /goals/{goalId}/archive, request: goalId (path, required); Idempotency-Key (header, required) → 200, 401, 404, 500; `autoFetchConsent` POST /prefs/auto-fetch/consent, request: Idempotency-Key (header, required); body {consent*} → 200, 400, 401, 413, 415, 422, 500; `autoFetchSync` POST /prefs/auto-fetch/sync, request: Idempotency-Key (header, required) → 200, 401, 429, 500, 502; `checkExtraLock` POST /backups/extra-lock/check, request: Idempotency-Key (header, required); body {password*} → 200, 400, 401, 409, 413, 415, 422, 429, 500; `clearAlerts` POST /alerts/clear, request: Idempotency-Key (header, required) → 204, 401, 500; `createBackup` POST /backups, request: Idempotency-Key (header, required); body {automatic*} → 200, 400, 401, 409, 413, 415, 422, 500, 502; `createBond` POST /bonds, request: Idempotency-Key (header, required); body {isin*, amount, watchState*, expectedYieldPercent, qty, broker, sourceNote, ownValues, confirmedRisk} → 201, 400, 401, 409, 413, 415, 422, 500; `createGoal` POST /goals, request: Idempotency-Key (header, required); body {name*, monthlyAmount*, startDate*, endDate*} → 201, 400, 401, 409, 413, 415, 422, 500; `createPayment` POST /bonds/{bondId}/payments, request: bondId (path, required); Idempotency-Key (header, required); body {month*, amount*, paid, tdsApplied, paymentType, cycleNumber, scheduledGross, expectedNet, interest, principal, tds, creditDate, remarksChip*, note, exitDate, liquidationProceeds, exitReasonChip, exitRemark} → 201, 400, 401, 409, 413, 415, 422, 500; `disconnectDrive` POST /drive/disconnect, request: Idempotency-Key (header, required) → 204, 401, 500, 502; `disconnectGmail` POST /gmail/disconnect, request: Idempotency-Key (header, required) → 204, 401, 500, 502; `dismissAlert` POST /alerts/{alertId}, request: alertId (path, required); Idempotency-Key (header, required) → 204, 401, 404, 500; `dismissUpdate` POST /about/update/dismiss, request: Idempotency-Key (header, required); body {mode} → 204, 400, 401, 413, 415, 422, 500; `markAllAlertsRead` POST /alerts/read-all, request: Idempotency-Key (header, required) → 204, 401, 500; `markChangesSeen` POST /watch/bonds/{bondId}/seen, request: bondId (path, required); Idempotency-Key (header, required) → 204, 401, 404, 500; `moveBond` POST /bonds/{bondId}/move, request: bondId (path, required); Idempotency-Key (header, required); body {target*, quantity*, amount*, executionDate*, brokerRef, goalId, creditDay, limitOverride} → 200, 400, 401, 404, 409, 413, 415, 422, 429, 500, 502; `refreshBondFacts` POST /bonds/{bondId}/refresh, request: bondId (path, required); Idempotency-Key (header, required) → 200, 401, 404, 429, 500, 502; `refreshWatchlist` POST /watch/refresh, request: Idempotency-Key (header, required) → 200, 401, 429, 500, 502; `removeExtraLock` POST /backups/extra-lock/remove, request: Idempotency-Key (header, required) → 200, 401, 409, 500, 502; `removeInvalidBond` POST /bonds/{bondId}/remove-invalid, request: bondId (path, required); Idempotency-Key (header, required) → 204, 401, 404, 409, 500; `restoreBackup` POST /backups/{backupId}/restore, request: backupId (path, required); Idempotency-Key (header, required); body {password*} → 200, 400, 401, 404, 409, 413, 415, 422, 429, 500, 502; `retryFeedback` POST /feedback/retry, request: Idempotency-Key (header, required) → 204, 401, 500, 502; `sendFeedback` POST /feedback, request: Idempotency-Key (header, required); body {message*, route*} → 202, 400, 401, 413, 415, 422, 500; `setExtraLock` POST /backups/extra-lock, request: Idempotency-Key (header, required); body {password*} → 200, 400, 401, 409, 413, 415, 422, 500, 502; `setListingStatus` POST /bonds/{bondId}/listing-status, request: bondId (path, required); Idempotency-Key (header, required); body {listingStatus*} → 200, 400, 401, 404, 413, 415, 422, 500; `setWatchSort` POST /watch/sort, request: Idempotency-Key (header, required); body {sort*} → 204, 400, 401, 413, 415, 422, 500; `testEmailAlert` POST /prefs/email/test, request: Idempotency-Key (header, required) → 200, 400, 401, 429, 500, 502; `triggerSync` POST /sync, request: Idempotency-Key (header, required) → 200, 401, 429, 500, 502; `updateBond` PATCH /bonds/{bondId}, request: bondId (path, required); If-Match (header); Idempotency-Key (header, required); body {amount, expectedYieldPercent, qty, broker, sourceNote, ownValues} → 200, 400, 401, 404, 409, 412, 413, 415, 422, 500; `updateGoal` PATCH /goals/{goalId}, request: goalId (path, required); If-Match (header); Idempotency-Key (header, required); body {name, monthlyAmount, startDate, endDate} → 200, 400, 401, 404, 409, 412, 413, 415, 422, 500; `updatePayment` PATCH /payments/{paymentId}, request: paymentId (path, required); If-Match (header); Idempotency-Key (header, required); body {amount, paid, tdsApplied, paymentType, cycleNumber, scheduledGross, expectedNet, interest, principal, tds, creditDate, remarksChip, note, exitDate, liquidationProceeds, exitReasonChip, exitRemark} → 200, 400, 401, 404, 409, 412, 413, 415, 422, 500; `updatePrefs` PATCH /prefs, request: If-Match (header); Idempotency-Key (header, required); body {hideAmounts, startupHideAmounts, emailAddress, notificationRetentionDays, biometricLock, lockTimeout, alertPayout, alertRating, alertSync, emailAlert, watchlistAutoDeleteDays, autoFetch} → 200, 400, 401, 412, 413, 415, 422, 500 (* = required) — linked, never copied: `contracts/openapi.yaml`.
- **Database:** `monthly_payment` U, `saved_answer` CDR; all existing tables of the locked schema (`design/db/schema.sql`); migration: no.
- **Back end:** controller → service `about_service alerts_service backup_service feedback_service goals_service oauth_service portfolio_service settings_service sync_service watchlist_service` → repository; each write is one transaction (NFR-CAP-002); authorization: the nonce guard (SEC-15) before routing, then the service rules. Outside call: Feedback desk gateway Google Drive gateway Google gateway Source gateways.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.json`).
- **Security:** SEC-01, SEC-03, SEC-05, SEC-09, SEC-11, SEC-12, SEC-14, SEC-15, SEC-18, SEC-20.
- **Non-functional:** NFR-CAP-002, NFR-OBS-003, NFR-PERF-002, NFR-PERF-003, NFR-REL-001, NFR-UX-001, NFR-UX-002, NFR-UX-003; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-008, DC-010, DC-011, DC-013, DC-014, DC-023.
- **Domain entities:** Monthly Payment, Saved Answer.
- **Observability:** `request_summary` per operation; the outbound-call events of the gateway (`design/backend/errors-logs/errors-detail.json` event catalog); no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.

## 12. Impact and launch

### Breaking-change test

| Condition | This feature |
|---|---|
| Removes or renames a field, endpoint or parameter | no — the contract is not changed |
| Adds a required input | no — the key was needed before |
| Tightens validation | no |
| Changes a field's type or meaning | no |
| Alters status codes, error shapes or event behaviour | no |

Result: not breaking.

### Parallel window

Not applicable — no breaking change.

### Data migration

Version 6 of the database adds the empty table `saved_answer` (CR-047). No row of an existing table changes; the app makes its safety copy before the update, and TC-6 updates databases of version 2 to 5. Going back: the safety copy.

### Downstream impact

| Area | Impact | Decision |
|---|---|---|
| Tests | the tests of the upgrade expect version 6 | accept |
| Stored data | the writes of 24 hours | accept |
| Security, privacy | a kept answer holds what the bond table holds; Remove deletes both | accept |
| Old app versions | an older app cannot open a database of version 6; the safety copy is there | accept |

Decided by Claude for the Developer, 2026-12-30, PROVISIONAL.

### Additive changes

1. No existing field removed or renamed — yes, confirmed.
2. No existing parameter made required — yes, confirmed.
3. No existing behaviour altered — yes, confirmed: a repeat was answered before too, but only until the engine stopped.

### Launch records

- **Analytics events, experiment, flag, stages, kill switch, sunset plan:** not applicable — nothing leaves the phone.
- **Success measure:** 0 double entries in the tests of every release.
- **Rollback:** the release before this one, with the safety copy.
- **User communication:** one line in the release notes.
- **Support, localisation, store:** not applicable — no new words and no store listing.

## 13. Approval and version history

- **Outline approval:** the Developer, 2026-12-30, with line 13 of the audit report of tab 1; this page itself is PROVISIONAL.
- **Approval of the whole spec:** open (§10).
- **Readiness:** the engine part is built; its tests run on GitHub; the review is open.
- **Version history:**
  1. 0.1.0 · 2026-12-30 · scaffold from the locked sources.
  2. 0.2.0 · 2026-12-30 · criteria and tests moved from `docs/planning/watchlist-sync.md` 0.4.0 with their numbers; new are XC-2 to XC-5 and TC-16 to TC-18.
  3. 0.2.2 · 2026-12-30 · the limit of 500 answers is dropped (FR-005, XC-1, TC-5; CR-049).
  4. 0.2.3 · 2026-12-31 · every built address and every kind of error is tested (XC-3, TC-19 to TC-23; line 22 of the audit report).
