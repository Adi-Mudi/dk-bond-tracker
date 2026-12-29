# Import of the old app's data (first start after the update)

**Version 0.3.4 · 2026-12-22 · draft, audited with FEAT-236 (CR-023).** Requirement: NFR-CMP-002 and DC-018 (the new app updates the old one in place and keeps 100 % of the rows). Developer order of 2026-12-20: the new app installs as an update, never as a second app.

## 1. Facts checked

| Fact | Evidence |
|---|---|
| Application id `com.dkbondtracker.app` in both apps | `legacy/android/app/build.gradle`, `apps/frontend/android/app/build.gradle.kts` |
| Published APKs 1.0.8, 1.0.9 and 1.0.12 carry one certificate, SHA-256 `64193af35c7c0d8ed79a8f8bd240127d56fe1e35f52b1d555dfa2237c71018c8`, valid to 2054-04-01 | read from the APK signing block 2026-12-20; the CI run of 1.0.12 compared the same value |
| 1.0.7 was signed with an Android debug key: it cannot be updated in place | same check |
| Old versionCode 7 (1.0.8) to 11 (1.0.12); the new code starts above 2,000,000 | `design/deployment/deployment-design.json` versioning |
| 1.0.8 → 1.0.12 updates in place and `files/bonds.db` stays, on Android 9 and Android 16 | official emulator, 2026-12-20 |
| Both apps name their file `files/bonds.db`, with different tables | `legacy/android/app/src/main/python/main.py`; `design/db/schema.sql` |

## 2. Steps, before the engine opens its own database

1. `files/bonds.db` is ours (`application_id`): start normally. No database file at all: create a new one, nothing to import.
2. `files/bonds.db` is the old app's (`application_id` 0 and the tables `bonds` and `payment_ledger` exist): import, steps 3 to 6. Any other file: stop with the fault screen; nothing is changed.
3. Delete a left-over `files/bonds.new.db`, create it again with v001, and import in one transaction. The old file is opened read-only and is not written before the import commits (no checkpoint before step 5).
4. Count check before COMMIT: every old bond, payment and goal is either imported or in the list of rows not imported; the paise totals agree. A difference rolls back, deletes `bonds.new.db` and shows the fault screen. The old file keeps its exact bytes.
5. After the commit: checkpoint and close both files, so that no `-wal` or `-shm` file is left. Rename `bonds.db` to `legacy-bonds.db`, then `bonds.new.db` to `bonds.db`.
6. Open `legacy-bonds.db` read-write once and remove the old Google keys: `secure_delete` on, delete every `alert_prefs` row whose key starts with `gmail_` (the old app writes six: `gmail_access_token`, `gmail_refresh_token`, `gmail_token_expiry`, `gmail_user`, `gmail_client_id`, `gmail_client_secret`), with or without a value, `VACUUM`, checkpoint, close. No byte of them stays in free pages.

**A stop at any moment is safe, and no marker is needed, because the file names tell the state:**

| Found at the start | Meaning | Action |
|---|---|---|
| old `bonds.db`, with or without `bonds.new.db` | the import did not finish | step 3 again |
| no `bonds.db`, but `legacy-bonds.db` and `bonds.new.db` | stopped between the two renames | do the second rename |
| our `bonds.db` and `legacy-bonds.db` | the import is finished | start; do step 6 if a `gmail_` key is still there |

`legacy-bonds.db` is kept as a safety copy; the app never deletes it and it is not part of the Drive backup. It holds all rows of the old app, also of a bond that the owner removes later; the 30 days of DBC-49 do not count for it (question for the Developer when the Portfolio is ready). `migrate.py` refuses a foreign `application_id`, so without these steps the new app would stop at its first start on every phone that has the old app.

## 3. Field map

**Money:** every old amount is in rupees (REAL) and becomes whole paise: exact decimal × 100, half up. This holds for all money columns below.

The old app writes fewer columns than its tables have. Columns marked "never written" exist in `legacy/src/db.py`, but no code of 1.0.8 to 1.0.12 fills them; if one holds a value after all, the value is used before the calculated one.

**`bonds`**

| Old column | New | Rule |
|---|---|---|
| `isin` | `bond_instrument.isin`; characters 4–7 → `issuer_company.issuer_code` | trimmed, upper case, check digit verified |
| `company`, `name` | `company_name`, `bond_name` | |
| `face_value`, `coupon_pct`, `rating`, `rating_agency`, `payout_cycle`, `issuer_type`, `secured`, `listing_status`, `maturity_date` | `face_value_minor`, `coupon_percent`, `instrument_rating`: `sent_grade` (the text as stored), `grade` (only when it is one of the 26), `rating_agency` (one valid row without a day and a website; an empty agency is `other`; an unknown name goes to `agency_name`; CR-031), `payout_cycle`, `issuer_type`, `is_secured`, `listing_status`, `maturity_on` | coupon: percent × 10,000, exact decimal (8.5 → 85,000); face value in paise; first the fetched value of the old `bond_master`, then this one; `field_sources` = `{"all":"oldApp"}`, `last_fetched_at` = import time; the next successful fetch replaces them (DBC-28) |
| `broker`, `expected_yield_pct`, `source_note`, `goal_id` | `broker_name`, `offered_yield_percent`, `source_note`, `goal_id` | percent × 10,000, exact decimal |
| `watch_investment` (bought bond: `amount`) | `planned_amount_minor` | rupees to paise, exact decimal |
| `qty` | `planned_quantity`, `holding.quantity` | whole units only |
| `amount`, `purchase_date`, `credit_day` | `invested_minor`, `purchase_on`, `credit_day` | only with `watch_state = 'holding'` |
| `broker_ref` | `holding.broker_ref` | never written |
| `created_at` | `bond_position.saved_at` | UTC time to milliseconds; import time when it is empty |
| `start_date`, `end_date`, `tenure_months` | not stored | typed by the owner in the old app; `bond_instrument.start_on` is an official fact and comes only from a data source (DBC-28). Used for `cycle_number` and for "finished" (§4); the new app calculates the schedule |
| `status` | not stored | the new app calculates the state (DBC-29) |
| `maturity`, `interest_payout`, `interest_payout_minor`, `tlp_amount`, `payment_type` | not copied | calculated or unused values; they stay in `legacy-bonds.db` |

Required new values without an old one: ids are new ULIDs; one `app_settings` row with its defaults is written first.

**`payment_ledger`** (rows with `paid = 1` and an amount above 0; the other rows are open months: an amount typed there without "paid" is not money received, so it is not imported; the new app calculates the expected amount)

| New column | Value |
|---|---|
| `payout_month` | `month` |
| `cycle_number` | (month − month of `start_date`) ÷ months of the payout cycle + 1; without `start_date` the first paid month counts as the first; at least 1 |
| `received_minor` | `amount` in paise: the old amount is the **net** amount (`legacy/src/phase4.py` tds_breakdown) |
| `tds_minor` | `tds_applied` 1: net ÷ 9, rounded to the paisa (10 % of the gross amount); 0: zero. The old app showed net and TDS rounded to whole rupees but never stored the TDS; that rounding is not kept. `tds_minor` of the old table: never written |
| `principal_minor` | 0: the old app did not record principal. `principal_minor`, `interest_minor` of the old table: never written |
| `payment_type` | `interestAfterTds` with TDS, `grossInterest` without; `maturityRedemption` for the last payment of a finished bond (§4) |
| `remarks_chip`, `note` | `other`, "From the old app". `remarks_chip`, `note`, `exit_remark` of the old table: never written |
| `credit_on` | empty: `credit_date` was never written |
| `recorded_at` | import time |

**`financial_goals`:** `name` → `goal_name`, `monthly_amount` → `monthly_amount_minor` (paise), `start_date` → `start_on`, `target_end_date` → `end_on`, `note` → `note`; `status` `archived` stays archived, every other value becomes `active`. `target_amount`, `saved_amount` and `checkins` are not copied, because the new app calculates them from the amount, the dates and the payments. A goal without a monthly amount or a date goes to the list.

**Not copied:** `notifications` (old messages), `alert_prefs` (switches of the old app), `bond_master` as a table. The Google keys (every `gmail_` key, the client secret included) are not copied and are removed (§2, step 6); the owner connects Google again.

## 4. Rows that do not fit

No value is invented and no row is dropped silently. Order of the import: bought bonds before watched ones, finished ones first, then by purchase date; each bond with its payments before the next one, so that rule B1 sees the finished exit.

- **(Approved by the Developer 2026-12-20.) Bought bond without purchase date, quantity or amount, or with a part of a unit:** it is imported as a Watchlist entry. The owner moves it to the Portfolio with the right values. The same transaction then fills in its old payments from `legacy-bonds.db`, from the purchase month on; B4 is met because the Move has just been made, B17 because the holding has no final exit yet.
- **Finished bond** (the end date has passed; the old app calls it Matured): its last payment becomes the final exit (`maturityRedemption`) with the amount as recorded, principal 0 and the note "From the old app; the principal was not recorded there". Without it the bond would count as unfinished and block the company for ever (DBC-01). A finished bond without any payment stays unfinished; the owner records its exit.
- **Amount above the company limit (DBC-06):** `limit_override_minor` = the old amount and `limit_override_acknowledged_at` = import time, because the purchase already happened.
- **Missing versus unreadable:** a detail is missing when the old cell is empty (NULL or blank); only then does the Watchlist rule above apply. A value that is there but cannot be read (a date not in the form YYYY-MM-DD or not a real date, an amount or quantity that is not a number or is below 0) is never treated as missing: the bond stays in `legacy-bonds.db`. An amount of 0 is a value, not a missing one (the schema allows 0).
- **Stays in `legacy-bonds.db`:** a bond with an unreadable date, amount or quantity, a bond that a rule of the new schema refuses (the alert names the rule), a bond without a valid ISIN, a second unfinished bond of one company (§6), a watched bond of a company with a bought one, a goal without its dates or amount.

Each row that stays is named in one alert, so the owner can add it by hand. Each bought bond that went to the Watchlist because a detail is missing gets one alert too: which bond, and how many recorded payments come in when the owner moves it to the Portfolio. No alert type fits exactly; `fetchFailed` with its own title and message is used (the exact texts are those of `docs/specs/FEAT-236.md` AC-4 and AC-5: title "Not brought over from the old app" or "Please complete this bond", the message names the ISIN or the goal name, never a row number), so no table changes (PROVISIONAL); `severity` = `Reminder`, `raised_at` = import time, no link to a bond or holding. Payments have no alert of their own: their number is in the alert of their bond.

## 5. Proof and tests

**Design proof:** `design/db/verification/legacy_import_proof.py` fills the old tables (`legacy/src/db.py`) with every case of §4, imports them into the real new schema with all its triggers, stops the start sequence after each of its steps and starts again. Result 2026-12-20: OK, the same 7 bonds, 7 payments and paise total after each stop, no second import, no token left in the old file.

**Tests of the app (written before its code):** update 1.0.8, 1.0.9 and 1.0.12 → new app on Android 9 and the newest Android; counts and paise totals equal; a kill at every step; a second start imports nothing twice; an empty old database; every case of §4; the signature check of the release job against the fingerprint of §1. Last, the Developer's own phone.

## 6. Two unfinished bonds of one company

DBC-01 stays as it is: one unfinished bought bond per company. If old data has two, the one bought first is imported; the other stays in `legacy-bonds.db` and is named in an alert. Default chosen by Claude on 2026-12-20 under the Developer's order to focus on the new app and to decide such points without asking; PROVISIONAL until the final signature.

From the old app the new one takes four things only: the application id, the signing key, a higher versionCode and the owner's data. No old code, screen or rule is taken over.

## 7. Links to other documents

- Requirement and test: NFR-CMP-002 (100 % of the rows kept, update-path test) and DC-018. No new requirement is needed; the cases of §5 are its acceptance cases.
- Back End: the import is a step of the start sequence, before the migrations (`design/backend/runtime-config/runtime-outline.json` D8-3).
- Deployment: the signing key record (`design/deployment/deployment-design.json` certs_keys).
- No table, column or contract operation changes.
