# Import of the old app's data (first start after the update)

**Version 0.2.0 · 2026-12-20 · draft, not audited yet.** Requirement: NFR-CMP-002 and DC-018 (the new app updates the old one in place and keeps 100 % of the rows). Developer order of 2026-12-20: the new app installs as an update, never as a second app.

## 1. Facts checked

| Fact | Evidence |
|---|---|
| Application id `com.dkbondtracker.app` in both apps | `legacy/android/app/build.gradle`, `frontend/android/app/build.gradle.kts` |
| Published APKs 1.0.8, 1.0.9 and 1.0.12 carry one certificate, SHA-256 `64193af35c7c0d8ed79a8f8bd240127d56fe1e35f52b1d555dfa2237c71018c8`, valid to 2054-04-01 | read from the APK signing block 2026-12-20; the CI run of 1.0.12 compared the same value |
| 1.0.7 was signed with an Android debug key: it cannot be updated in place | same check |
| Old versionCode 7 (1.0.8) to 11 (1.0.12); the new code starts above 2,000,000 | `design/deployment/deployment-design.json` versioning |
| 1.0.8 → 1.0.12 updates in place and `files/bonds.db` stays, on Android 9 and Android 16 | official emulator, 2026-12-20 |
| Both apps name their file `files/bonds.db`, with different tables | `legacy/android/app/src/main/python/main.py`; `design/db/schema.sql` |

## 2. Steps, before the engine opens its own database

1. If `files/bonds.db` does not exist: nothing to import.
2. Open it read-only. New app: `application_id` is ours. Old app: `application_id` 0 and the tables `bonds` and `payment_ledger` exist. Anything else: stop with the fault screen; nothing is changed.
3. Old app: checkpoint the WAL, close, rename the file to `files/legacy-bonds.db` (one atomic rename, with its side files). It is never written again and never deleted by the app.
4. Create the new `bonds.db` (v001) and import in **one transaction**. A crash rolls the import back.
5. The state is read from the files: `legacy-bonds.db` present and no finished import in `bonds.db` means "import again". Finished = the import marker, written in the same transaction (its place is decided with the Back End change; `schema.sql` has no field for it today).
6. Count check before COMMIT: every old bond, payment and goal is either imported or in the list of rows not imported. A difference rolls back.

`migrate.py` refuses a foreign `application_id`, so without step 3 the new app would stop at its first start on every phone that has the old app.

## 3. Field map

| Old | New | Rule |
|---|---|---|
| `bonds.isin` | `bond_instrument.isin`, `issuer_company.issuer_code` (characters 4–7) | upper case, trimmed; check digit verified |
| `company`, `name` | `company_name`, `bond_name` | trimmed |
| `coupon_pct`, `expected_yield_pct` | `coupon_percent`, `offered_yield_percent` | percent to the integer scale of `conventions.md`, exact decimal |
| `face_value`, `rating`, `rating_agency`, `payout_cycle`, `issuer_type`, `secured`, `listing_status`, `maturity_date` | the same facts of `bond_instrument` | empty stays empty; the next sync refreshes them |
| `broker`, `broker_ref`, `goal_id`, `source_note` | `bond_position`, `holding.broker_ref` | cut never; a text that is too long goes to the list |
| `watch_state = 'watching'` with `watch_investment`, `qty` | `watchlist_entry`, `planned_amount_minor`, `planned_quantity` | |
| `watch_state = 'holding'` with `amount`, `qty`, `purchase_date`, `credit_day` | `watchlist_entry` then `holding` (the Move rule B4) | rupees to paise by exact decimal; no guessed value |
| `payment_ledger.amount`, `paid = 1` | `received_minor` | the old amount is the **net** amount (`legacy/src/phase4.py` tds_breakdown) |
| `tds_applied` | `tds_minor` | 1: net ÷ 0.9 × 0.1, rounded to the paisa; 0: zero |
| `credit_date`, `note` | `credit_on`, `note` | empty stays empty |
| (no old field) | `remarks_chip` | `other`: the old app did not ask for it |
| `paid = 0` | an open month | |
| `financial_goals` | `goal` | a goal without dates or monthly amount goes to the list |
| `notifications`, `alert_prefs`, `bond_master` | not copied | old messages, app switches and a cache that is fetched again; they stay in `legacy-bonds.db` |
| `gmail_*` keys in `alert_prefs` | not copied | the owner connects Google again; tokens are kept only in the Keystore (SEC). The old values are also removed from `legacy-bonds.db` once the import has finished: the one exception to "never written again" |

## 4. Rows that do not fit

No value is invented and no row is dropped silently.

- **(Approved by the Developer 2026-12-20.) Bought bond without purchase date, quantity or amount, or with a part of a unit:** it is imported as a Watchlist entry. The owner moves it to the Portfolio with the right values; its old payments are then filled in from `legacy-bonds.db`.
- **Amount above the company limit (DBC-06):** imported with the limit override of that bond set to the old amount, because the purchase already happened.
- **No valid ISIN:** stays in `legacy-bonds.db` and is named in one alert, so that the owner can add it by hand.
- **Two unfinished bonds of one company (DBC-01):** §6.

## 5. Tests (written before the code)

Update 1.0.8, 1.0.9 and 1.0.12 → new app on Android 9 and the newest Android; counts and paise totals equal; a kill at every step; a second start imports nothing twice; an empty old database; every case of §4; the signature check of the release job against the fingerprint of §1. Last, the Developer's own phone, with a copy of the old data first.

## 6. Two unfinished bonds of one company

DBC-01 stays as it is: one unfinished bought bond per company. If old data has two, the one bought first is imported; the other stays in `legacy-bonds.db` and is named in an alert. Default chosen by Claude on 2026-12-20 under the Developer's order to focus on the new app and to decide such points without asking; PROVISIONAL until the final signature.

From the old app the new one takes four things only: the application id, the signing key, a higher versionCode and the owner's data. No old code, screen or rule is taken over.

## 7. Follow-up in other documents

Back End: an import step in the start sequence and the import marker. Deployment: signing key record (done 2026-12-20). Requirements: one new core rule for the import, its test cases and RTM rows.
