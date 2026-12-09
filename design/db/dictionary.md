# DK Bond Tracker — Logical Data Dictionary (`design/db/dictionary_agy.md`)

- **Version**: `v1.0.0` (`2026-12-09`)
- **Status**: `draft` (Stage 2/3 Data Dictionary aligned to `.IDE_Plans/db_stage2_erd/checkpoint_20261209_stage2_erd.json` `v1.0.0`)
- **Standards Basis**: `DAMA-DMBOK2` Ch. 5 & Ch. 10 (Data Modeling & Metadata/Reference Data) · `ISO/IEC 11179-4` & `-5` (Data Element Definitions and `ObjectClass.Property.RepresentationTerm` naming) · `ISO/IEC/IEEE 15289` §10.14/§10.21
- **Authoritative Sources Only (No Invention)**:
  - `.IDE_Plans/db_stage2_erd/checkpoint_20261209_stage2_erd.json` (`11` entities, `154` attributes, `22` enums, `2` invariant notes)
  - `contracts/schemas/*.json` + `contracts/shared-conventions.json` + `contracts/openapi.yaml` (`v0.2.9`)
  - `docs/requirements/dk_bond_tracker_global_rtm_20261130.json` (`250` RTM rows)
- **Scope Rule**: Logical-level type hints only (`identifier`, `text`, `code`, `amount`, `number`, `date`, `datetime`, `flag`, `map`). Physical storage types (`TEXT`, `INTEGER`, `REAL`, `TIMESTAMPTZ`, `VARCHAR`) are excluded until Physical design. Single-user local-first ownership sits with the Developer (`contracts/stage_selection.json` §1.1) across the named bounded contexts below.

---

## Logical Type Hint Legend

| Logical Type Hint | Meaning & Representation Convention | Contract Basis |
| --- | --- | --- |
| `identifier` | Opaque stable identity reference (never a raw database rowid). | `shared-conventions.json`, `bond.json#id`, `goal.json#id` |
| `code` | Constrained enumerated code or standard format string (`ISIN`, `YYYY-MM`, enum set). | `shared-conventions.json#$defs` |
| `text` | UTF-8 human-readable string bounded by explicit character length. | `shared-conventions.json`, `schemas/*.json` |
| `amount` | Monetary value with implied currency `INR` (logical whole/minor currency domain). | `shared-conventions.json#$defs/Money` |
| `number` | Numeric quantity, percentage rate (`0..100`), day (`1..31`), or count. | `schemas/*.json` |
| `date` | UTC calendar date (`YYYY-MM-DD`, ISO 8601). | `shared-conventions.json#$defs/DateUtc` |
| `datetime` | UTC timestamp instant (`YYYY-MM-DDTHH:MM:SSZ`, RFC 3339 / ISO 8601). | `shared-conventions.json#$defs/DateTimeUtc` |
| `flag` | Binary truth value (`true` / `false`). | `schemas/*.json` |
| `map` | Structured key-to-code provenance lookup map (`fieldSources`). | `bond.json#fieldSources` |

---

## 1. `Bond`

- **Name**: `Bond`
- **Purpose**: Stores each user-tracked fixed-income candidate (`watching`) or portfolio position (`holding`) identified uniquely per `(isin, broker)`.
- **Data Category**: `Master`
- **Bounded Context & Owner**: `Holdings & Payments` (`Watchlist` is the `watch_state='watching'` subset, not a separate entity; owned locally by User / Developer).
- **Model Notes**: Intentionally denormalizes fetched instrument facts alongside `field_sources` provenance; user-entered edits remain authoritative over subsequent depository refreshes (`INV-D4`). Held positions are never hard-deleted (`WL-F3`, `WL-F4`).

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `Bond.Identifier.Identifier` | Stable opaque identifier for a user-tracked bond position or candidate. | `identifier` | No (PK) | `bond.json#id`, `DB-O7`, `PF-H6` | Holdings & Payments |
| `isin` | `Bond.ISIN.Code` | Twelve-character uppercase alphanumeric instrument code; immutable once saved. | `code` (12-char ISIN) | No | `WL-C2`, `WL-C5`, `shared-conventions.json#Isin`, `bond.json#isin` | Holdings & Payments |
| `company` | `Bond.IssuingCompany.Name` | Display name of the company that issued the bond instrument. | `text` (max 120) | No | `WL-D1`, `WL-C5`, `bond.json#company` | Holdings & Payments |
| `name` | `Bond.Instrument.Name` | Human-readable bond display name; defaults to issuing company when absent. | `text` (max 120) | No | `DB-O4`, `PF-H2`, `bond.json#name`, `openapi.yaml#createBond` | Holdings & Payments |
| `series` | `Bond.Series.Text` | Instrument series label shown beside the ISIN on holding cards. | `text` (max 60) | Yes | `PF-H2`, `bond.json#series` | Holdings & Payments |
| `exchange` | `Bond.ListingExchange.Code` | Stock exchange code where the bond trades (for example `NSE` or `BSE`). | `text` (max 20) | Yes | `PF-D4`, `bond.json#exchange` | Holdings & Payments |
| `amount` | `Bond.Invested.Amount` | Target investment amount (while watching) or invested principal amount (when held). | `amount` (`INR`) | No | `WL-C11`, `PF-H2`, `DB-O4`, `bond.json#amount` | Holdings & Payments |
| `watch_state` | `Bond.WatchState.Code` | Lifecycle membership distinguishing a watchlist candidate (`watching`) from a held position (`holding`). | `code` (`WatchState`, default `watching`) | No | `WL-D1`, `WL-E1`, `WL-X7`, `shared-conventions.json#WatchState`, `bond.json#watchState` | Holdings & Payments |
| `status` | `Bond.PositionStatus.Code` | Derived four-/six-tier health status (`Danger`, `Maturing`, `On-going`, `Matured`, `Delayed`, `Settled`). | `code` (`BondStatus`, default `On-going`) | No | `WL-D2`, `PF-H4`, `DB-O5`, `shared-conventions.json#BondStatus`, `bond.json#status` | Holdings & Payments |
| `credit_day` | `Bond.InterestCreditDay.Number` | Day of month (`1`–`31`) when interest credits; auto-derived on Add Bond and settable on Move. | `number` (`1..31`) | Yes | `WL-C8`, `PF-D4`, `bond.json#creditDay`, `openapi.yaml#createBond` | Holdings & Payments |
| `listing_status` | `Bond.ListingStatus.Code` | Exchange listing status of the bond (`listed`, `unlisted`, or `unknown`). | `code` (`ListingStatus`, default `unknown`) | No | `WL-C7`, `shared-conventions.json#ListingStatus`, `bond.json#listingStatus` | Holdings & Payments |
| `start_date` | `Bond.Start.Date` | Position or tracking start date in UTC calendar format. | `date` (`YYYY-MM-DD`) | Yes | `bond.json#startDate` | Holdings & Payments |
| `end_date` | `Bond.End.Date` | End or maturity-planning date in UTC calendar format. | `date` (`YYYY-MM-DD`) | Yes | `bond.json#endDate` | Holdings & Payments |
| `tenure_months` | `Bond.Tenure.Count` | Derived duration of the bond tenure expressed in whole months (`>= 1`). | `number` (`>= 1`) | Yes | `bond.json#tenureMonths` | Holdings & Payments |
| `maturity` | `Bond.MaturityPayout.Amount` | Expected maturity redemption amount in INR. | `amount` (`INR`) | Yes | `bond.json#maturity` | Holdings & Payments |
| `maturity_date` | `Bond.Maturity.Date` | Scheduled instrument maturity date in UTC calendar format. | `date` (`YYYY-MM-DD`) | Yes | `WL-C7`, `PF-D4`, `bond.json#maturityDate` | Holdings & Payments |
| `face_value` | `Bond.FaceValue.Amount` | Par or face value per unit of the bond in INR. | `amount` (`INR`) | Yes | `WL-C4`, `bond.json#faceValue` | Holdings & Payments |
| `rating` | `Bond.CreditRating.Code` | Credit rating symbol assigned to the bond (for example `AAA`). | `text` (max 10) | Yes | `PF-H2`, `PF-D3`, `DB-D2`, `bond.json#rating` | Holdings & Payments |
| `agency` | `Bond.RatingAgency.Code` | Rating agency identifier (`crisil`, `icra`, `care`, `acuite`, `indiaRatings`, `other`). | `code` (`RatingAgency`) | Yes | `PF-D3`, `shared-conventions.json#RatingAgency`, `bond.json#agency` | Holdings & Payments |
| `coupon_percent` | `Bond.CouponRate.Number` | Annual contractual coupon rate expressed as a percentage (`0`–`100`). | `number` (`0..100`) | Yes | `WL-C4`, `bond.json#couponPercent` | Holdings & Payments |
| `expected_yield_percent` | `Bond.ExpectedYield.Number` | Expected annualized yield expressed as a percentage (`0`–`100`). | `number` (`0..100`) | Yes | `WL-C4`, `WL-D5`, `WL-D6`, `bond.json#expectedYieldPercent` | Holdings & Payments |
| `payout_cycle` | `Bond.PayoutCycle.Code` | Scheduled interest distribution frequency (`monthly`, `quarterly`, `annual`). | `code` (`PayoutCycle`) | Yes | `WL-C4`, `PF-D4`, `shared-conventions.json#PayoutCycle`, `bond.json#payoutCycle` | Holdings & Payments |
| `issuer_type` | `Bond.IssuerType.Code` | Instrument/issuer classification (`corporate_bond`, `ncd`, `sdi`, `government`, `fd`, `nbfc`). | `code` (`IssuerType`) | Yes | `WL-C7`, `PF-D4`, `shared-conventions.json#IssuerType`, `bond.json#issuerType` | Holdings & Payments |
| `secured` | `Bond.SecuredClaim.Flag` | Indicates whether the instrument carries a secured senior claim (`true`) or is unsecured. | `flag` | Yes | `WL-C10`, `bond.json#secured` | Holdings & Payments |
| `broker` | `Bond.BrokerPlatform.Name` | Platform or broker name where the position is tracked; unique together with `isin`. | `text` (max 60) | Yes | `WL-C4`, `WL-C13`, `WL-D5`, `WL-D6`, `bond.json#broker` | Holdings & Payments |
| `purchase_date` | `Bond.PurchaseExecution.Date` | Execution date when a held position was purchased; basis for Goal invested derivation. | `date` (`YYYY-MM-DD`) | Yes | `WL-E1`, `GL-20`, `bond.json#purchaseDate` | Holdings & Payments |
| `goal_id` | `Bond.LinkedGoal.Identifier` | Optional reference to the financial goal this bond is attached to. | `identifier` (FK -> `Goal`) | Yes | `WL-E2`, `GL-22`, `bond.json#goalId` | Holdings & Payments |
| `source_note` | `Bond.SourceNote.Text` | Optional user free-text provenance note recorded during entry or edit. | `text` (max 200) | Yes | `WL-C14`, `bond.json#sourceNote` | Holdings & Payments |
| `qty` | `Bond.UnitQuantity.Number` | Planned (watchlist) or purchased (portfolio) unit count (`> 0`). | `number` (`> 0`) | Yes | `WL-C11`, `WL-D4`, `WL-E1`, `bond.json#qty` | Holdings & Payments |
| `broker_ref` | `Bond.BrokerReference.Text` | Transaction or order reference recorded on Move to Portfolio. | `text` (max 60) | Yes | `WL-E1`, `WL-E4`, `bond.json#brokerRef` | Holdings & Payments |
| `interest_payout` | `Bond.TotalInterestPayout.Amount` | Total scheduled interest payout basis for return/schedule calculations. | `amount` (`INR`) | Yes | `PF-P1`, `bond.json#interestPayout` | Holdings & Payments |
| `field_sources` | `Bond.FieldProvenance.Map` | Per-field provenance flags (`fetch`, `user`, `default`) distinguishing fetched vs user-typed economics fields. | `map` (`FieldSourceMap`) | Yes | `WL-C6`, `WL-C8`, `WL-C14`, `FEAT-013`, `FEAT-014`, `bond.json#fieldSources` | Holdings & Payments |
| `created_at` | `Bond.Creation.DateTime` | UTC creation timestamp; also the age anchor for `watching`-only auto-delete sweeps. | `datetime` | No | `WL-X7`, `ST-X5`, `bond.json#createdAt` | Holdings & Payments |
| `updated_at` | `Bond.LastUpdate.DateTime` | UTC timestamp of the last modification; used for optimistic concurrency control. | `datetime` | No | `bond.json#updatedAt` | Holdings & Payments |

---

## 2. `BondMaster`

- **Name**: `BondMaster`
- **Purpose**: Caches read-only depository and rating-agency instrument reference facts keyed by ISIN.
- **Data Category**: `Reference (External Copy)`
- **Bounded Context & Owner**: `Holdings & Payments` — cached locally from external System of Record (`NSDL`, `CDSL`, exchanges, and rating agencies `CRISIL`/`ICRA`/`CARE`/`Acuite`/`India Ratings`; never user-edited).
- **Model Notes**: Outlives individual user `Bond` rows (`restrict` delete policy); one `BondMaster` row may back multiple broker-specific `Bond` entries (`WL-D6`).

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `isin` | `BondMaster.ISIN.Code` | Twelve-character uppercase ISIN natural identifier supplied by the depository. | `code` (12-char ISIN) | No (PK) | `WL-C2`, `WL-D8`, `PF-D4`, `bond-master.json#isin` | Depository Cache (External SoR) |
| `company` | `BondMaster.IssuingCompany.Name` | Official issuing company name returned by depository or rating feeds. | `text` (max 120) | No | `WL-C5`, `WL-D8`, `bond-master.json#company` | Depository Cache (External SoR) |
| `coupon_percent` | `BondMaster.CouponRate.Number` | Annual coupon percentage fetched from depository reference data (`0`–`100`). | `number` (`0..100`) | Yes | `WL-C4`, `SE-N2`, `bond-master.json#couponPercent` | Depository Cache (External SoR) |
| `payout_cycle` | `BondMaster.PayoutCycle.Code` | Instrument interest payout frequency (`monthly`, `quarterly`, `annual`). | `code` (`PayoutCycle`) | Yes | `WL-C4`, `PF-D4`, `bond-master.json#payoutCycle` | Depository Cache (External SoR) |
| `face_value` | `BondMaster.FaceValue.Amount` | Par/face value per bond unit in INR from depository facts. | `amount` (`INR`) | Yes | `WL-C4`, `bond-master.json#faceValue` | Depository Cache (External SoR) |
| `rating` | `BondMaster.CreditRating.Code` | Latest agency-published credit rating string used to populate forms and rating audits. | `text` (max 10) | Yes | `PF-D3`, `SE-N2`, `bond-master.json#rating` | Depository Cache (External SoR) |
| `rating_agency` | `BondMaster.RatingAgency.Code` | Credit rating agency code that published the cached rating. | `code` (`RatingAgency`) | Yes | `PF-D3`, `SE-N2`, `bond-master.json#ratingAgency` | Depository Cache (External SoR) |
| `issuer_type` | `BondMaster.IssuerType.Code` | Instrument/issuer category (`corporate_bond`, `ncd`, `sdi`, `government`, `fd`, `nbfc`). | `code` (`IssuerType`) | Yes | `WL-C7`, `PF-D4`, `bond-master.json#issuerType` | Depository Cache (External SoR) |
| `secured` | `BondMaster.SecuredClaim.Flag` | Indicates whether depository facts classify the bond as secured. | `flag` | Yes | `WL-C10`, `bond-master.json#secured` | Depository Cache (External SoR) |
| `listing_status` | `BondMaster.ListingStatus.Code` | Exchange listing state (`listed`, `unlisted`, `unknown`). | `code` (`ListingStatus`) | Yes | `WL-C7`, `FEAT-103`, `bond-master.json#listingStatus` | Depository Cache (External SoR) |
| `maturity_date` | `BondMaster.Maturity.Date` | Contractual maturity date in UTC calendar format. | `date` (`YYYY-MM-DD`) | Yes | `WL-C7`, `PF-D4`, `bond-master.json#maturityDate` | Depository Cache (External SoR) |
| `source` | `BondMaster.FeedSource.Code` | External provider tag that supplied the cached record (`nsdl`, `bse`, `crisil`, etc.). | `code` (max 60) | No | `WL-X1`, `PF-X1`, `IF-EXT-001`, `bond-master.json#source` | Depository Cache (External SoR) |
| `fetched_at` | `BondMaster.Fetch.DateTime` | UTC timestamp of the last successful external fetch populating this record. | `datetime` | No | `WL-X1`, `PF-X1`, `bond-master.json#fetchedAt` | Depository Cache (External SoR) |

---

## 3. `PaymentLedgerEntry`

- **Name**: `PaymentLedgerEntry`
- **Purpose**: Records one scheduled or received monthly payout event (interest, principal, TDS, or early exit) uniquely per `(bond_id, month)`.
- **Data Category**: `Transaction`
- **Bounded Context & Owner**: `Holdings & Payments` (owned locally by User / Developer; cascades only when an unheld `watching` `Bond` is removed or auto-deleted per `WL-X7`).

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `PaymentLedgerEntry.Identifier.Identifier` | Stable opaque identifier for a payout ledger row. | `identifier` | No (PK) | `PF-P4`, `PF-D5`, `payment.json#id` | Holdings & Payments |
| `bond_id` | `PaymentLedgerEntry.Bond.Identifier` | Reference to the parent `Bond` whose payout is tracked. | `identifier` (FK -> `Bond`) | No | `PF-P1`, `PF-E8`, `payment.json#bondId` | Holdings & Payments |
| `month` | `PaymentLedgerEntry.PaymentMonth.Period` | Target payout month key (`YYYY-MM`), unique together with `bond_id`. | `code` (`YYYY-MM`) | No | `PF-P1`, `PF-E1`, `DB-R4`, `payment.json#month` | Holdings & Payments |
| `amount` | `PaymentLedgerEntry.BankCashflow.Amount` | Net or gross payout amount recorded for the month (`>= 0`). | `amount` (`INR`) | No | `PF-E2`, `PF-E5`, `PF-X2`, `payment.json#amount` | Holdings & Payments |
| `paid` | `PaymentLedgerEntry.PaidStatus.Flag` | Indicates whether the payout has been received (`true`) or remains unpaid/scheduled (`false`). | `flag` (default `false`) | No | `PF-P2`, `PF-D5`, `DB-R5`, `payment.json#paid` | Holdings & Payments |
| `tds_applied` | `PaymentLedgerEntry.TdsApplied.Flag` | Indicates whether 10% TDS was deducted on the interest portion only (`false` = gross). | `flag` (default `true`) | No | `PF-E3`, `PF-E5`, `payment.json#tdsApplied` | Holdings & Payments |
| `ledger_state` | `PaymentLedgerEntry.MatrixCellState.Code` | Matrix display status (`due`, `sched`, `paid`, `settled`) for calendar cell pills. | `code` (`MatrixCellState`) | Yes | `PF-P2`, `PF-D5`, `portfolio-matrix.json#cells.kind` | Holdings & Payments |
| `payment_type` | `PaymentLedgerEntry.PayoutType.Code` | Six-option payout classification auto-matched from amount and user-editable. | `code` (`PayoutType`) | Yes | `PF-E4`, `shared-conventions.json#PayoutType`, `payment.json#paymentType` | Holdings & Payments |
| `cycle_number` | `PaymentLedgerEntry.CycleSequence.Number` | Payout cycle ordinal (`Cycle #N`, `>= 1`) displayed in Payment Edit header context. | `number` (`>= 1`) | Yes | `PF-E1`, `FEAT-105`, `payment.json#cycleNumber`, `portfolio-matrix.json#cycleNumber` | Holdings & Payments |
| `scheduled_gross` | `PaymentLedgerEntry.ScheduledGross.Amount` | Scheduled gross payout amount for the cycle before TDS. | `amount` (`INR`) | Yes | `PF-E1`, `payment.json#scheduledGross`, `portfolio-matrix.json#scheduledGross` | Holdings & Payments |
| `expected_net` | `PaymentLedgerEntry.ExpectedNet.Amount` | Scheduled net payout expected in bank after statutory TDS. | `amount` (`INR`) | Yes | `PF-E1`, `payment.json#expectedNet`, `portfolio-matrix.json#expectedNet` | Holdings & Payments |
| `interest` | `PaymentLedgerEntry.InterestComponent.Amount` | Interest portion of the payout on which TDS applies exclusively. | `amount` (`INR`) | Yes | `PF-E3`, `PF-E5`, `payment.json#interest` | Holdings & Payments |
| `principal` | `PaymentLedgerEntry.PrincipalComponent.Amount` | Principal repayment portion (exempt from TDS). | `amount` (`INR`) | Yes | `PF-E3`, `PF-E5`, `payment.json#principal` | Holdings & Payments |
| `tds` | `PaymentLedgerEntry.TaxDeducted.Amount` | Tax deducted at source on interest (`0` when gross). | `amount` (`INR`) | Yes | `PF-E3`, `PF-E5`, `DB-R4`, `payment.json#tds` | Holdings & Payments |
| `credit_date` | `PaymentLedgerEntry.Credit.Date` | Actual or scheduled bank credit date displayed with status chip. | `date` (`YYYY-MM-DD`) | Yes | `PF-E6`, `DB-C4`, `payment.json#creditDate` | Holdings & Payments |
| `remarks_chip` | `PaymentLedgerEntry.RemarksChip.Code` | Required timing/adjustment chip (`onTime`, `lateBankHoliday`, `lateOther`, `tdsAdjusted`, `other`) on saved payments. | `code` (`RemarksChip`) | No | `PF-E7`, `shared-conventions.json#RemarksChip`, `payment.json#remarksChip`, `openapi.yaml#createPayment` | Holdings & Payments |
| `note` | `PaymentLedgerEntry.RemarksNote.Text` | Optional free-text remark accompanying the remarks chip. | `text` (max 200) | Yes | `PF-E7`, `payment.json#note` | Holdings & Payments |
| `exit_date` | `PaymentLedgerEntry.EarlyExit.Date` | Execution date recorded when closing a bond early via call, put, or secondary sale. | `date` (`YYYY-MM-DD`) | Yes | `PF-E9`, `payment.json#exitDate` | Holdings & Payments |
| `liquidation_proceeds` | `PaymentLedgerEntry.LiquidationProceeds.Amount` | Proceeds received on early exit (`earlyExit` flow). | `amount` (`INR`) | Yes | `PF-E9`, `payment.json#liquidationProceeds` | Holdings & Payments |
| `exit_reason_chip` | `PaymentLedgerEntry.ExitReasonChip.Code` | Structured reason chip for early exit (`secondaryMarketSale`, `issuerCallOption`, `putExercised`, `other`). | `code` (`ExitReasonChip`) | Yes | `PF-E9`, `shared-conventions.json#ExitReasonChip`, `payment.json#exitReasonChip` | Holdings & Payments |
| `exit_remark` | `PaymentLedgerEntry.ExitRemark.Text` | Free-text exit explanation; required when `payment_type='earlyExit'` and mutually exclusive with regular saves. | `text` (max 200) | Yes | `PF-E9`, `payment.json#exitRemark` | Holdings & Payments |
| `updated_at` | `PaymentLedgerEntry.LastUpdate.DateTime` | UTC timestamp of the latest update to the ledger row. | `datetime` | No | `payment.json#updatedAt` | Holdings & Payments |

---

## 4. `BondChangeHistory`

- **Name**: `BondChangeHistory`
- **Purpose**: Maintains an append-only per-field change log recording manual user edits and depository-fetch updates on a `Bond`.
- **Data Category**: `History / Audit`
- **Bounded Context & Owner**: `Holdings & Payments` (append-only child of `Bond`; feeds Watchlist/Portfolio `View history` sheet).

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `BondChangeHistory.Identifier.Identifier` | Stable opaque identifier for a bond change-history entry. | `identifier` | No (PK) | `WL-F2`, `checkpoint_20261209_stage2_erd.json#BondChangeHistory` | Holdings & Payments |
| `bond_id` | `BondChangeHistory.Bond.Identifier` | Reference to the `Bond` whose attribute changed. | `identifier` (FK -> `Bond`) | No | `WL-F2`, `openapi.yaml#getBondHistory` (`bondId`) | Holdings & Payments |
| `at` | `BondChangeHistory.Occurred.DateTime` | UTC timestamp recording when the field change occurred (newest first on read). | `datetime` | No | `WL-F2`, `openapi.yaml#getBondHistory` (`at`) | Holdings & Payments |
| `field` | `BondChangeHistory.ChangedField.Name` | Logical field name modified on the bond record. | `text` (max 40) | No | `WL-F2`, `openapi.yaml#getBondHistory` (`field`) | Holdings & Payments |
| `from_value` | `BondChangeHistory.PreviousValue.Text` | Stringified prior value before the edit or refresh (`null` when newly populated). | `text` (max 120) | Yes | `WL-F2`, `openapi.yaml#getBondHistory` (`from`) | Holdings & Payments |
| `to_value` | `BondChangeHistory.NewValue.Text` | Stringified new value recorded by the edit or refresh (`null` when cleared). | `text` (max 120) | Yes | `WL-F2`, `openapi.yaml#getBondHistory` (`to`) | Holdings & Payments |
| `source` | `BondChangeHistory.ChangeSource.Code` | Origin of the modification: user edit (`user`) versus depository refresh (`fetch`). | `code` (`ChangeSource`) | No | `WL-C6`, `WL-F2`, `openapi.yaml#getBondHistory` (`source`) | Holdings & Payments |

---

## 5. `Goal`

- **Name**: `Goal`
- **Purpose**: Tracks a user savings target with monthly contribution amount and date bounds whose lifecycle ends via automatic achievement or user archiving without deleting portfolio bonds.
- **Data Category**: `Master`
- **Bounded Context & Owner**: `Goals` (owned locally by User / Developer; hard-delete forbidden per `GL-17`, `GL-23`, `Q-DELETE`).
- **Model Notes**: Only `name`, `start_date`, `end_date`, and `monthly_amount` are user-entered (`GL-13`). Attributes marked `(derived)` represent contract/domain-derived metrics (`GL-14`, `GL-15`, `GL-24`, `GL-08..GL-11`) evaluated from goal bounds and linked portfolio purchase/interest rows.

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `Goal.Identifier.Identifier` | Stable opaque identifier for a financial goal. | `identifier` | No (PK) | `GL-06`, `GL-27`, `goal.json#id` | Goals |
| `name` | `Goal.GoalTitle.Name` | Human-readable goal title entered as input 1 of the create form. | `text` (max 120) | No | `GL-07`, `GL-13`, `goal.json#name` | Goals |
| `monthly_amount` | `Goal.MonthlyContribution.Amount` | Target monthly investment commitment in INR entered as input 4 of the create form. | `amount` (`INR`) | No | `GL-13`, `GL-25`, `goal.json#monthlyAmount` | Goals |
| `start_date` | `Goal.Start.Date` | Inclusive start date of the goal window entered as input 2. | `date` (`YYYY-MM-DD`) | No | `GL-07`, `GL-13`, `goal.json#startDate` | Goals |
| `end_date` | `Goal.TargetEnd.Date` | Inclusive end date of the goal window entered as input 3. | `date` (`YYYY-MM-DD`) | No | `GL-07`, `GL-13`, `SE-R5`, `goal.json#endDate` | Goals |
| `total_months` | `Goal.DurationMonths.Count` | Derived read-only number of months between `start_date` and `end_date` (`>= 1`). | `number` (`>= 1`, derived) | No | `GL-08`, `GL-14`, `goal.json#totalMonths` | Goals |
| `target_amount` | `Goal.TargetTotal.Amount` | Derived read-only total target (`monthly_amount * total_months`), never user-entered and suppressed on reading views. | `amount` (`INR`, derived) | No | `GL-07`, `GL-15`, `GL-18`, `GL-25`, `GL-26`, `goal.json#targetAmount` | Goals |
| `saved_amount` | `Goal.SavedTotal.Amount` | Auto-tracked saved amount derived from linked portfolio holdings and returns, never manually entered. | `amount` (`INR`, derived) | Yes | `GL-07`, `GL-18`, `GL-24`, `goal.json#savedAmount` | Goals |
| `note` | `Goal.LegacyNote.Text` | Legacy optional free-text note retained for backward compatibility only; omitted from `GL-13` create/edit forms. | `text` (max 500) | Yes | `GL-13`, `goal.json#note` | Goals |
| `status` | `Goal.LifecycleStatus.Code` | Lifecycle state (`active`, `achieved` automatic, or `archived` user-triggered). | `code` (`GoalStatus`, default `active`) | No | `GL-17`, `GL-23`, `GL-36`, `shared-conventions.json#GoalStatus`, `goal.json#status` | Goals |
| `health` | `Goal.HealthTier.Code` | Derived four-tier pace pill (`behind`, `onTrack`, `safe`, `achieved`). | `code` (`GoalHealth`, derived) | Yes | `GL-07`, `GL-09`, `GL-34`, `shared-conventions.json#GoalHealth`, `goal.json#health` | Goals |
| `completed_months` | `Goal.CompletedMonths.Count` | Derived numerator (`X` in green `X/Y ✓`) of months meeting monthly targets. | `number` (`>= 0`, derived) | Yes | `GL-08`, `goal.json#completedMonths` | Goals |
| `missed_months_count` | `Goal.MissedMonths.Count` | Derived count of missed months; takes UI signal precedence (`red N months missed`) when > 0. | `number` (`>= 0`, derived) | Yes | `GL-08`, `GL-26`, `GL-28`, `goal.json#missedMonthsCount`, `goal-detail.json#missedMonthsCount` | Goals |
| `pace_text` | `Goal.PaceSummary.Text` | Derived inert read-only pace line rendered on each goal card. | `text` (max 60, derived) | Yes | `GL-07`, `GL-11`, `goal.json#paceText` | Goals |
| `updated_at` | `Goal.LastUpdate.DateTime` | UTC timestamp of the last modification to the goal record. | `datetime` | No | `goal.json#updatedAt` | Goals |

---

## 6. `Alert`

- **Name**: `Alert`
- **Purpose**: Represents an in-app notification card (missed payout, rating mismatch/upgrade/downgrade, or upcoming payout reminder) subject to preference gating and retention aging.
- **Data Category**: `Transaction`
- **Bounded Context & Owner**: `Alerts & Notifications` (raised locally by alert-sweep/rating-audit engine when enabled in `AppPrefs`).

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `Alert.Identifier.Identifier` | Stable opaque identifier for a raised alert record. | `identifier` | No (PK) | `AL-L5`, `AL-D3`, `alert.json#id` | Alerts & Notifications |
| `bond_id` | `Alert.TargetBond.Identifier` | Optional link to the related `Bond` for the `Open bond` action; null for non-bond alerts. | `identifier` (FK -> `Bond`) | Yes | `AL-D3`, `WL-B2`, `alert.json#bondId` | Alerts & Notifications |
| `created_at` | `Alert.Creation.DateTime` | UTC timestamp when the alert was raised; formatted as day words in UI and checked for retention expiry. | `datetime` | No | `AL-L4`, `AL-D2`, `ST-N3`, `alert.json#createdAt` | Alerts & Notifications |
| `severity` | `Alert.SeverityTier.Code` | Alert category (`Danger`, `Mismatch`, `Reminder` shown as `PAYOUTS`) determining feed sort order. | `code` (`AlertSeverity`) | No | `AL-F1`, `AL-L2`, `AL-L3`, `WL-B1`, `shared-conventions.json#AlertSeverity`, `alert.json#severity` | Alerts & Notifications |
| `title` | `Alert.Headline.Text` | Concise headline displayed on the one-line alert card and advisory detail header. | `text` (max 80) | Yes | `AL-L1`, `AL-D2`, `alert.json#title` | Alerts & Notifications |
| `body` | `Alert.AdvisoryBody.Text` | Expanded advisory explanation displayed inside the advisory detail card. | `text` (max 500) | Yes | `AL-D2`, `WL-B1`, `alert.json#body` | Alerts & Notifications |
| `message` | `Alert.SummaryMessage.Text` | Single-line plain-English alert summary text (`<= 300` chars). | `text` (max 300) | No | `AL-L1`, `WL-B1`, `alert.json#message` | Alerts & Notifications |
| `action` | `Alert.DirectAction.Code` | Single card CTA (`dismiss` for danger alerts or `open` for reviewable items). | `code` (`AlertAction`) | Yes | `AL-L5`, `WL-B2`, `alert.json#action` | Alerts & Notifications |
| `direction` | `Alert.RatingDirection.Code` | Rating-change polarity (`upgrade` positive green vs `downgrade` danger red). | `code` (`RatingDirection`) | Yes | `AL-L3`, `AL-L6`, `AL-X2`, `alert.json#direction` | Alerts & Notifications |
| `read` | `Alert.ReadStatus.Flag` | Indicates whether the user has opened or marked the alert as read. | `flag` (default `false`) | No | `FEAT-007`, `alert.json#read` | Alerts & Notifications |
| `dismissed_at` | `Alert.Dismissal.DateTime` | UTC timestamp when an individual alert card was dismissed via `POST /alerts/{alertId}`. | `datetime` | Yes | `AL-L5`, `AL-D3`, `WL-B2`, `openapi.yaml#dismissAlert` | Alerts & Notifications |

---

## 7. `AppPrefs`

- **Name**: `AppPrefs`
- **Purpose**: Holds the singleton local application preferences governing privacy masking, app lock, alert category gates, retention windows, coming-soon auto-fetch flags, and Drive backup status.
- **Data Category**: `Configuration (Singleton)`
- **Bounded Context & Owner**: `Settings & Backup` (singleton instance owned by User / App Settings).

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `AppPrefs.Singleton.Identifier` | Singleton configuration identifier (`1` instance per local device store). | `identifier` | No (PK) | `ST-O1`, `prefs.json` | Settings & Backup |
| `hide_amounts` | `AppPrefs.HideAmountsRuntime.Flag` | Active runtime privacy toggle masking money displays in UI (`false` default). | `flag` (default `false`) | No | `AF-A2`, `ST-A1`, `ST-X4`, `SE-R6`, `prefs.json#hideAmounts` | Settings & Backup |
| `startup_hide_amounts` | `AppPrefs.HideAmountsOnStartup.Flag` | Sets whether amount masking turns ON automatically each time the app launches. | `flag` (default `false`) | No | `ST-P1`, `ST-X4`, `prefs.json#startupHideAmounts` | Settings & Backup |
| `biometric_lock` | `AppPrefs.BiometricLock.Flag` | Requires biometric or device credential authentication to unlock the app. | `flag` (default `true`) | No | `ST-O2`, `ST-P2`, `ST-X4`, `prefs.json#biometricLock` | Settings & Backup |
| `lock_timeout` | `AppPrefs.LockTimeout.Code` | Idle duration before app lock re-engages (`immediate`, `oneMinute`, `fiveMinutes`, `never`). | `code` (`LockTimeout`, default `immediate`) | No | `ST-O2`, `ST-P3`, `ST-X4`, `prefs.json#lockTimeout` | Settings & Backup |
| `alert_payout` | `AppPrefs.PayoutAlertEnabled.Flag` | Enables or suppresses generation of upcoming/missed payout alerts. | `flag` (default `true`) | No | `ST-N2`, `ST-X4`, `prefs.json#alertPayout` | Settings & Backup |
| `alert_rating` | `AppPrefs.RatingAlertEnabled.Flag` | Enables or suppresses generation of credit-rating mismatch/upgrade/downgrade alerts. | `flag` (default `true`) | No | `ST-N2`, `ST-X4`, `prefs.json#alertRating` | Settings & Backup |
| `alert_sync` | `AppPrefs.SyncAlertEnabled.Flag` | Enables or suppresses generation of depository synchronization failure alerts. | `flag` (default `true`) | No | `ST-N2`, `ST-X4`, `prefs.json#alertSync` | Settings & Backup |
| `email_alert` | `AppPrefs.EmailAlertEnabled.Flag` | Master switch enabling outbound email delivery for alerts (`false` default). | `flag` (default `false`) | No | `ST-N1`, `ST-X4`, `prefs.json#emailAlert` | Settings & Backup |
| `email_address` | `AppPrefs.AlertEmailAddress.Text` | Configured recipient/sender email address for alert emails (`null` until configured; PII). | `text` (max 254) | Yes | `ST-N1`, `FEAT-160`, `prefs.json#emailAddress` | Settings & Backup |
| `notification_retention_days` | `AppPrefs.AlertRetentionDays.Count` | Retention window (`1`–`365` days, default `90`) after which aged alerts expire locally. | `number` (`1..365`, default `90`) | Yes | `ST-N3`, `FEAT-161`, `prefs.json#notificationRetentionDays` | Settings & Backup |
| `watchlist_auto_delete_days` | `AppPrefs.WatchlistAutoDeleteDays.Count` | Days from `created_at` before `watching`-only bonds auto-delete (`0`–`90`, default `3`; `0` disables). | `number` (`0..90`, default `3`) | No | `WL-X7`, `ST-X5`, `BR-S23`, `prefs.json#watchlistAutoDeleteDays` | Settings & Backup |
| `auto_fetch` | `AppPrefs.AutoFetchEnabled.Flag` | Background auto-fetch toggle; fixed `false` while feature remains `COMING SOON`. | `flag` (default `false`) | No | `ST-D2`, `ST-X4`, `WL-C9`, `prefs.json#autoFetch` | Settings & Backup |
| `auto_fetch_coming_soon` | `AppPrefs.AutoFetchComingSoon.Flag` | Feature-lock indicator (`true`) disabling background auto-fetch UI controls. | `flag` (default `true`) | No | `ST-D2`, `FEAT-164`, `prefs.json#autoFetchComingSoon` | Settings & Backup |
| `auto_fetch_last_synced_at` | `AppPrefs.AutoFetchLastSync.DateTime` | UTC timestamp of last auto-fetch cycle (`null` shows `Never synced` while `COMING SOON`). | `datetime` | Yes | `ST-D2`, `prefs.json#autoFetchLastSyncedAt` | Settings & Backup |
| `drive_connected` | `AppPrefs.GoogleDriveConnected.Flag` | Indicates whether the user's Google account is connected for Drive-only backup. | `flag` (default `false`) | No | `ST-D1`, `ST-X4`, `FEAT-163`, `prefs.json#driveConnected` | Settings & Backup |
| `last_backup_at` | `AppPrefs.LastDriveBackup.DateTime` | UTC timestamp of the latest successful encrypted Google Drive ledger backup. | `datetime` | Yes | `ST-D1`, `IF-EXT-002`, `prefs.json#lastBackupAt` | Settings & Backup |
| `snapshot_status` | `AppPrefs.SnapshotStatus.Code` | Freshness status of the local ledger backup snapshot (`fresh`, `stale`, `none`). | `code` (`SnapshotStatus`) | Yes | `ST-D3`, `prefs.json#snapshotStatus` | Settings & Backup |
| `app_version` | `AppPrefs.AppVersion.Text` | Read-only installed application version mirrored in Settings System & Environment rows. | `text` (max 40) | Yes | `ST-P4`, `prefs.json#systemInformation.appVersion` | Settings & Backup |
| `platform` | `AppPrefs.HostPlatform.Text` | Read-only OS/platform identifier shown in Settings System & Environment rows. | `text` (max 40) | Yes | `ST-P4`, `prefs.json#systemInformation.platform` | Settings & Backup |
| `locale` | `AppPrefs.LocaleCode.Code` | Optional formatting locale tag (for example `en-IN`) exposed in system info rows. | `code` (max 20) | Yes | `ST-P4`, `prefs.json#systemInformation.locale` | Settings & Backup |
| `auto_fetch_consent` | `AppPrefs.AutoFetchConsent.Flag` | Recorded user consent flag from `POST /prefs/auto-fetch/consent`; `null` before prompt. | `flag` | Yes | `ST-D2`, `FEAT-164`, `prefs.json#autoFetchConsent`, `openapi.yaml#autoFetchConsent` | Settings & Backup |

---

## 8. `FeedbackOutboxEntry`

- **Name**: `FeedbackOutboxEntry`
- **Purpose**: Persists outbound user feedback submissions (`email` or `github` route) for reliable asynchronous retry when offline or upstream delivery fails.
- **Data Category**: `Operational Outbox`
- **Bounded Context & Owner**: `Feedback / Operations` (`FEAT-210`, `IF-ASYNC-001` local outbox backing `POST /feedback` `202` and `POST /feedback/retry`).

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `FeedbackOutboxEntry.Identifier.Identifier` | Stable opaque identifier for a queued user feedback item. | `identifier` | No (PK) | `AB-P2`, `FEAT-210`, `IF-ASYNC-001`, `openapi.yaml#sendFeedback` | Feedback / Operations |
| `message` | `FeedbackOutboxEntry.MessageBody.Text` | User-submitted feedback text capped at 2,000 characters. | `text` (max 2000) | No | `FEAT-210`, `openapi.yaml#sendFeedback` (`message`) | Feedback / Operations |
| `route` | `FeedbackOutboxEntry.DeliveryRoute.Code` | Selected delivery channel (`email` or `github`). | `code` (`FeedbackRoute`) | No | `AB-P2`, `FEAT-210`, `openapi.yaml#sendFeedback` (`route`) | Feedback / Operations |
| `status` | `FeedbackOutboxEntry.DeliveryStatus.Code` | Outbox processing state (`pending`, `sent`, `failed`). | `code` (`FeedbackStatus`, default `pending`) | No | `FEAT-210`, `IF-ASYNC-001`, `checkpoint_20261209_stage2_erd.json#FeedbackOutboxEntry` | Feedback / Operations |
| `attempts` | `FeedbackOutboxEntry.RetryAttempt.Count` | Count of delivery attempts performed for this outbox item (`>= 0`). | `number` (`>= 0`, default `0`) | No | `FEAT-210`, `openapi.yaml#retryFeedback` | Feedback / Operations |
| `last_error` | `FeedbackOutboxEntry.LastError.Text` | Safe non-sensitive failure summary from the most recent failed send attempt. | `text` (max 500) | Yes | `FEAT-210`, `SEC-09`, `checkpoint_20261209_stage2_erd.json#FeedbackOutboxEntry` | Feedback / Operations |
| `created_at` | `FeedbackOutboxEntry.Creation.DateTime` | UTC timestamp when the feedback entry was queued into the outbox. | `datetime` | No | `FEAT-210`, `checkpoint_20261209_stage2_erd.json#FeedbackOutboxEntry` | Feedback / Operations |
| `updated_at` | `FeedbackOutboxEntry.LastUpdate.DateTime` | UTC timestamp of the last send or retry status change. | `datetime` | No | `FEAT-210`, `checkpoint_20261209_stage2_erd.json#FeedbackOutboxEntry` | Feedback / Operations |

---

## 9. `SyncState`

- **Name**: `SyncState`
- **Purpose**: Persists the singleton global depository-sync status, last-fetched timestamp, and failure state across app restarts and crashes until a manual sync succeeds.
- **Data Category**: `Operational State (Singleton)`
- **Bounded Context & Owner**: `Sync / App Shell` (`AF-A3`–`AF-A5`, `GET /sync`, `POST /sync`).
- **Model Notes**: `id` is an internal singleton surrogate; `error_title` and `error_status` persist the `Problem` subfields of `sync-result.json#error` cleanly at row level.

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `SyncState.Singleton.Identifier` | Internal singleton record key (`1` row per device database). | `number` | No (PK) | `checkpoint-only (structural)`; `contracts/openapi.yaml` (`GET /sync#getSyncState`), `checkpoint_20261209_stage2_erd.json#SyncState` | Sync / App Shell |
| `state` | `SyncState.LifecycleState.Code` | Top-bar sync indicator state (`synced`, `syncing`, `success`, `failure`) derived from sync outcome scalars. | `code` (`SyncLifecycleState`) | Yes | `AF-A4`, `AF-A5`, `FEAT-219`, `FEAT-220`, `sync-result.json#state` | Sync / App Shell |
| `last_fetched` | `SyncState.LastSuccessfulFetch.DateTime` | UTC timestamp of the last successful sync rendered as relative age (`just now`, `2h ago`, `yesterday`). | `datetime` | Yes | `AF-A3`, `FEAT-219`, `sync-result.json#lastFetched` | Sync / App Shell |
| `failed` | `SyncState.FailureActive.Flag` | Persisted failure marker (`!success`) keeping the top-bar sync icon red across crashes until next success. | `flag` (default `false`) | No | `AF-A5`, `sync-result.json#success` (inverse) | Sync / App Shell |
| `stale` | `SyncState.StaleData.Flag` | Indicates UI is displaying last-known cached data following a failed refresh. | `flag` (default `false`) | No | `AF-A5`, `WL-X1`, `PF-X1`, `sync-result.json#stale` | Sync / App Shell |
| `error_code` | `SyncState.ErrorCode.Code` | Stable non-internal error code persisted from `sync-result.error.code` on sync failure. | `text` (max 40) | Yes | `AF-A5`, `sync-result.json#error`, `shared-conventions.json#Problem.code` | Sync / App Shell |
| `error_detail` | `SyncState.ErrorDetail.Text` | Safe non-sensitive problem detail from `sync-result.error.detail` retained until recovery. | `text` (max 500) | Yes | `AF-A5`, `SEC-09`, `sync-result.json#error`, `shared-conventions.json#Problem.detail` | Sync / App Shell |
| `updated_at` | `SyncState.LastUpdate.DateTime` | UTC timestamp when sync state was last updated. | `datetime` | No | `AF-A4`, `checkpoint_20261209_stage2_erd.json#SyncState` | Sync / App Shell |
| `error_title` | `SyncState.ErrorTitle.Text` | Short human-readable problem summary persisted from `Problem.title` on sync failure. | `text` (max 120) | Yes | `sync-result.json#error`, `shared-conventions.json#Problem.title` | Sync / App Shell |
| `error_status` | `SyncState.ErrorHttpStatus.Number` | HTTP/upstream status code persisted from `Problem.status` on sync failure. | `number` | Yes | `sync-result.json#error`, `shared-conventions.json#Problem.status` | Sync / App Shell |

---

## 10. `UpdateState`

- **Name**: `UpdateState`
- **Purpose**: Stores the singleton local app-update check status, cached GitHub release metadata, and user modal dismissal/snooze timestamps across launches.
- **Data Category**: `Operational State (Singleton)`
- **Bounded Context & Owner**: `About & Updates` (`AB-F2`, `AB-U1`–`AB-U3`; local state synced from external `GitHub Releases` `IF-EXT-003`).

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `UpdateState.Singleton.Identifier` | Internal singleton record key (`1` row per device database). | `number` | No (PK) | `checkpoint-only (structural)`; `contracts/openapi.yaml` (`GET /updates#checkUpdates`, `GET /about#getAbout`), `checkpoint_20261209_stage2_erd.json#UpdateState` | About & Updates |
| `check_status` | `UpdateState.CheckStatus.Code` | Status of the update check (`notChecked` by default until `Check for updates` runs, `upToDate`, `updateAvailable`, `error`). | `code` (`UpdateCheckStatus`) | Yes | `AB-F2`, `about.json#checkStatus` | About & Updates |
| `last_checked_at` | `UpdateState.LastChecked.DateTime` | UTC timestamp when GitHub Releases was last queried (24h cadence). | `datetime` | Yes | `AB-F2`, `SEC-18`, `about.json#lastCheckedAt` | About & Updates |
| `latest_version` | `UpdateState.LatestReleaseVersion.Text` | Semantic version tag of the newest available release when `update_available=true`. | `text` (max 40) | Yes | `AB-U1`, `AB-U2`, `about.json#latestVersion` | About & Updates |
| `update_dismissed` | `UpdateState.ModalDismissed.Flag` | Indicates whether the user tapped `Later` to close the update prompt until the next check. | `flag` (default `false`) | No | `AB-U3`, `FEAT-213`, `about.json#updateDismissed`, `openapi.yaml#dismissUpdate` | About & Updates |
| `remind_tomorrow_at` | `UpdateState.SnoozeUntil.DateTime` | UTC timestamp until which the update modal stays silent after tapping `Remind me tomorrow`. | `datetime` | Yes | `AB-U3`, `FEAT-214`, `about.json#remindTomorrowAt`, `openapi.yaml#dismissUpdate` | About & Updates |
| `updated_at` | `UpdateState.LastUpdate.DateTime` | UTC timestamp of the last update-state write. | `datetime` | No | `checkpoint-only (structural)`; `shared-conventions.json#$defs/DateTimeUtc`, `contracts/openapi.yaml` (`GET /updates#checkUpdates`), `checkpoint_20261209_stage2_erd.json#UpdateState` | About & Updates |
| `update_available` | `UpdateState.UpdateAvailable.Flag` | Persisted flag confirming a newer release exists so the modal can display after restart without re-fetching. | `flag` (default `false`) | No | `AB-U1`, `SEC-18`, `about.json#updateAvailable` | About & Updates |
| `release_notes_body` | `UpdateState.ReleaseNotesBody.Text` | Cached release-notes body displayed inside the update modal across restarts. | `text` (max 2000) | Yes | `AB-U2`, `about.json#releaseNotesBody` | About & Updates |

---

## 11. `AlertFeedState`

- **Name**: `AlertFeedState`
- **Purpose**: Tracks the singleton cleared-through timestamp watermark so `Clear alerts` hides older alerts from unread badge counts without deleting alert history.
- **Data Category**: `Operational State (Singleton)`
- **Bounded Context & Owner**: `Alerts & Notifications` (`AL-X3` zero destructive purge; backs `POST /alerts/clear` legacy watermark semantics).
- **Model Notes**: Checkpoint open item (`freebuff G1`): `feed_cleared_through` models the server-side watermark referenced in `openapi.yaml#clearAlerts` summary and awaits an optional contract exposure decision if surfaced to clients.

| Field Name | ISO/IEC 11179 Data Element Name | Business Definition | Logical Type Hint | Nullable | RTM / Contract Source | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `AlertFeedState.Singleton.Identifier` | Internal singleton record key (`1` row per device database). | `number` | No (PK) | `checkpoint-only (structural)`; `contracts/openapi.yaml` (`POST /alerts/clear#clearAlerts`), `checkpoint_20261209_stage2_erd.json#AlertFeedState` | Alerts & Notifications |
| `feed_cleared_through` | `AlertFeedState.ClearedThrough.DateTime` | Watermark UTC timestamp; alert rows at or before this instant are excluded from unread feed views while retained. | `datetime` | Yes | `AL-X3`, `FEAT-007`, `openapi.yaml#clearAlerts` (`summary`), `checkpoint_20261209_stage2_erd.json#AlertFeedState` | Alerts & Notifications |
| `updated_at` | `AlertFeedState.LastUpdate.DateTime` | UTC timestamp of the last feed-clear watermark update. | `datetime` | No | `FEAT-007`, `checkpoint_20261209_stage2_erd.json#AlertFeedState` | Alerts & Notifications |

---

## Enumeration Value Domains (`22` Codes)

| Logical Code Domain | Allowed Values | Source |
| --- | --- | --- |
| `WatchState` | `holding`, `watching` | `shared-conventions.json#$defs/WatchState` |
| `BondStatus` | `Danger`, `Maturing`, `On-going`, `Matured`, `Delayed`, `Settled` | `shared-conventions.json#$defs/BondStatus` |
| `PayoutCycle` | `monthly`, `quarterly`, `annual` | `shared-conventions.json#$defs/PayoutCycle` |
| `IssuerType` | `corporate_bond`, `ncd`, `sdi`, `government`, `fd`, `nbfc` | `shared-conventions.json#$defs/IssuerType` |
| `ListingStatus` | `listed`, `unlisted`, `unknown` | `shared-conventions.json#$defs/ListingStatus` |
| `RatingAgency` | `crisil`, `icra`, `care`, `acuite`, `indiaRatings`, `other` | `shared-conventions.json#$defs/RatingAgency` |
| `ChangeSource` | `user`, `fetch` | `openapi.yaml#getBondHistory` (`source`) |
| `PayoutType` | `interestAfterTds`, `grossInterest`, `interestPlusPrincipal`, `principalOnly`, `maturityRedemption`, `earlyExit` | `shared-conventions.json#$defs/PayoutType` |
| `RemarksChip` | `onTime`, `lateBankHoliday`, `lateOther`, `tdsAdjusted`, `other` | `shared-conventions.json#$defs/RemarksChip` |
| `ExitReasonChip` | `secondaryMarketSale`, `issuerCallOption`, `putExercised`, `other` | `shared-conventions.json#$defs/ExitReasonChip` |
| `MatrixCellState` | `due`, `sched`, `paid`, `settled` | `portfolio-matrix.json#rows.cells.kind` |
| `GoalStatus` | `active`, `achieved`, `archived` | `shared-conventions.json#$defs/GoalStatus` |
| `GoalHealth` | `behind`, `onTrack`, `safe`, `achieved` | `shared-conventions.json#$defs/GoalHealth` |
| `AlertSeverity` | `Danger`, `Mismatch`, `Reminder` | `shared-conventions.json#$defs/AlertSeverity` |
| `AlertAction` | `dismiss`, `open` | `alert.json#action` |
| `RatingDirection` | `upgrade`, `downgrade` | `alert.json#direction` |
| `LockTimeout` | `immediate`, `oneMinute`, `fiveMinutes`, `never` | `prefs.json#lockTimeout` |
| `SnapshotStatus` | `fresh`, `stale`, `none` | `prefs.json#snapshotStatus` |
| `SyncLifecycleState` | `synced`, `syncing`, `success`, `failure` | `shared-conventions.json#$defs/SyncState` |
| `UpdateCheckStatus` | `notChecked`, `upToDate`, `updateAvailable`, `error` | `about.json#checkStatus` |
| `FeedbackRoute` | `email`, `github` | `openapi.yaml#sendFeedback` (`route`) |
| `FeedbackStatus` | `pending`, `sent`, `failed` | `checkpoint_20261209_stage2_erd.json#enums` |

---

## Coverage Summary

| # | Entity | Data Category | Checkpoint Attributes | Covered Attributes | Coverage |
| --- | --- | --- | ---: | ---: | ---: |
| 1 | `Bond` | Master | 34 | 34 | 100% |
| 2 | `BondMaster` | Reference (External Copy) | 13 | 13 | 100% |
| 3 | `PaymentLedgerEntry` | Transaction | 22 | 22 | 100% |
| 4 | `BondChangeHistory` | History / Audit | 7 | 7 | 100% |
| 5 | `Goal` | Master | 15 | 15 | 100% |
| 6 | `Alert` | Transaction | 11 | 11 | 100% |
| 7 | `AppPrefs` | Configuration (Singleton) | 22 | 22 | 100% |
| 8 | `FeedbackOutboxEntry` | Operational Outbox | 8 | 8 | 100% |
| 9 | `SyncState` | Operational State (Singleton) | 10 | 10 | 100% |
| 10 | `UpdateState` | Operational State (Singleton) | 9 | 9 | 100% |
| 11 | `AlertFeedState` | Operational State (Singleton) | 3 | 3 | 100% |
| **Total** | **11 Entities** | — | **154** | **154** | **154 / 154 (100%)** |
