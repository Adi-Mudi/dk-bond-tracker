# Changelog

Contract changes are recorded here per contract-lock.

## 0.9.1 — 2027-01-02 (CR-API-37, words only; PROVISIONAL)

CR-API-37 (2027-01-02, task 688; FEAT-118): the port of the engine is a free one. On the phone Android gives the engine a free port at each start, and the engine writes it into the private folder of its own app, so two apps with different ids run together (ADR-0073). The address always had the port as a variable; 5000 is now only the example for a computer. Words only: no operation, field, error or rule changed; TLS 1.3, the certificate of this start and the key X-DKBT-Nonce stay. PROVISIONAL: the Developer said yes to the repair and to changing the contract on 2027-01-02 06:51 ('Yes, proceed'); the final signature comes at the end of all main tabs.

## 0.9.0 — 2026-12-31 (CR-API-35, breaking: another address; approved 2027-01-01, PROVISIONAL)

CR-API-35 (2026-12-31, issue 564; FEAT-118): the address of the engine is https://127.0.0.1:{port}, TLS 1.3 only. The phone makes a new certificate at each start and the app trusts only this one (ADR-0068). No operation, field or error changed; the key X-DKBT-Nonce stays. PROVISIONAL: approved by the Developer on 2027-01-01 00:39 ('all okay i think'), final signature at the end of all main tabs. Marked breaking: a caller with the old address gets no answer. App and engine ship in one file, so no older reader exists.

## 0.8.0 — 2026-12-31 (CR-API-34, breaking: rules became tighter)

CR-API-34 (2026-12-31; FEAT-018, FEAT-021, FEAT-242): stricter messages. updateBond needs If-Match with the exact ETag: 400 without it, 412 with any other value, also with "*"; the app sent it always. An ISIN is an Indian one (IN at the start). The amount and the own face value of one bond have the new shared type BondAmount: at most 1,00,00,00,000 rupees; an amount that was saved before stays readable, because answers use Money. The text names the 4 decimals of a percentage. Marked breaking: rules became tighter. App and engine ship in one file, so no older reader exists.

## 0.8.0 — 2026-12-31 (CR-API-33, breaking for a strict reader)

CR-API-33 (2026-12-31, the Developer: decision FE-D-53; FEAT-047): a Sync without NSE says so. The Sync answer has nseReading, true while the trading days are being read; nseSilent, true when the last reading was given up at a day that is still missing, also after a new start of the app; and latestTradingDay, the newest stored day of NSE or null. Nothing was taken away. Marked breaking: required fields were added. App and engine ship in one file, so no older reader exists.

## 0.7.0 — 2026-12-28 (CR-API-31, breaking for a strict reader)

CR-API-31 (2026-12-28, the Developer: decision FE-D-51, design 2.7; FEAT-047, FEAT-026): Sync shows what changed. Bond has hasNewDetails and the counts of getBonds have newDetails: a website changed a fact of a watched bond and the owner has not opened its Details since. getWatchDetail has before: the old value of each changed fact, null for the others. New markChangesSeen stores that the Details were opened. Marked breaking: required fields were added. App and engine ship in one file, so no older reader exists.

## 0.7.0 — 2026-12-28 (CR-API-30, breaking for a strict reader)

CR-API-30 (2026-12-28, the Developer: decisions FE-D-45 and FE-D-47, design 2.4; FEAT-240, FEAT-246): each entry of ratingHistory in the lookup answer has latest, the rating of today with its day, or null without a valid rating or without a day; it is the same as in agencyRatings, which is empty with one agency. Marked breaking: a required field was added. App and engine ship in one file, so no older reader exists.

## 0.7.0 — 2026-12-28 (CR-API-29, breaking for a strict reader)

CR-API-29 (2026-12-28, the Developer: decisions FE-D-41 to FE-D-44, design 2.3; FEAT-242): the order, the groups and two signs of the Watchlist. getBonds sorts by the new shared type WatchSort (monthsLeft, expectedYield, company) in place of status, name and nextPayout; without sort it uses the order the owner chose last, and the answer names it in sort. Its counts have danger, maturing, onGoing and matured. A cursor belongs to one sort, one status and one q. New setWatchSort stores the choice. The refusal has noEndDate: a bond without an end date is a high risk like a risky rating, with the same 30 seconds. The lookup answer has deepDiscount: a website itself calls the bond a deep discount bond. Marked breaking: required fields were added and words of sort replaced. App and engine ship in one file, so no older reader exists.

## 0.7.0 — 2026-12-27 (CR-API-28, words only; 0.7.0 as a whole is breaking for a strict reader)

CR-API-28 (2026-12-27, a finding of the walk on the phone; FEAT-246, DBC-28, DBC-34): words only. Bond.creditDay is the day of the holding, else the own value, else the one of the websites, and null when none is known. The day of the maturity date no longer stands in for it: the app never invents a fact. The field could be null before, so no field, type, bound, path or error code changed. This request itself breaks nothing. The mark breaking stands for 0.7.0 as a whole: it is not released yet, and against the released contract it is breaking because of CR-API-25 to CR-API-27.

## 0.7.0 — 2026-12-27 (CR-API-27, breaking for a strict reader)

CR-API-27 (2026-12-27, the Developer: decision FE-D-35, the final Watchlist design; FEAT-242, FEAT-246 to FEAT-250): the facts of the final page. New shared types LiquidityGrade and NeededFact, new schemas PayoutPlan and Liquidity. The lookup answer and a watched bond have payoutPlan: months, days and interest payments left and the next interest, one count in the engine. getWatchMonths, which had no code and no page, now answers this count for the values typed in the form instead of a months strip. The lookup answer has earlyEnd (the company may pay back early), paidLast (other lenders get their money first), liquidity (trades on NSE on the latest 30 trading days) and factDays (the day on which the website last said each fact); each row of agencyRatings names its website and that day. New getLiquidity: the same trades for the open box while the engine still reads the day files. getWatchDetail lists the brokers of the ISIN with their expected yield, for Share. A bond has liquidityGrade and missing, the empty boxes of an entry saved earlier. A refusal has the reason detailsMissing and the list missing: createBond and updateBond refuse a bond with an empty box of the groups A, B and C. Marked breaking: required fields were added and the answer of getWatchMonths changed. App and engine ship in one file, so no older reader exists.

## 0.7.0 — 2026-12-27 (CR-API-26, breaking for a strict reader)

CR-API-26 (2026-12-27, the Developer: decision FE-D-34, the whole Watchlist page in one go; FEAT-242, FEAT-021, FEAT-047): the contract of the Watchlist page. New: getWatchDetail (one watched bond with the stored facts of the websites), the shared words RatingGrade and RiskLevel, and the object refusal in a Problem, which says why a Save, change or Remove was refused. createBond and updateBond take ownValues, always the whole set; company and name left both requests, because a company name is now an own value; createBond takes confirmedRisk and refuses a riskier bond until the owner confirmed it after the wait. A bond answers with companyKey, agencyName, unrated, noEndDate, daysToMaturity and ownValues; amount and creditDay can be null. getBonds counts ratingLowered and never cuts a company in two. An alert has ratingChange, the lookup ownValues. refreshWatchlist starts the Sync and answers at once; a sync result tells done, total, failed, failure and waitSeconds. Marked breaking: required fields were added and two request fields removed. App and engine ship in one file, so no older reader exists.

## 0.7.0 — 2026-12-27 (CR-API-25, breaking for a strict reader)

CR-API-25 (2026-12-27, the Developer: decisions FE-D-18 and FE-D-26 to FE-D-32; FEAT-240 step 1, CR-042): the lookup answer has eight more fields. agencyName names the agency of the rating when it has no code. noEndDate says that the bond never ends. assetCover holds the percentage, what it covers and the website's text about the pledged assets of a secured bond, and factSources names its website. agenciesDiffer, ratingSignals, ratingHistory and negativeWatches hold the facts of the messages under Rating; the app writes every sentence. agencyRatings changed: it names the latest rating of every agency with its day, also when they agree and also older than two years, the newest day first. No path, request field or error code changed. Marked breaking: the fields are required, and a strict reader with the old schema would refuse them. App and engine ship in one file, so no older reader exists.

## 0.7.0 — 2026-12-26 (CR-API-24, not breaking)

CR-API-24 (2026-12-26, the Developer: the facts are stored at Fetch, and any step down of one agency is Danger; FEAT-237, CR-031): two optional fields, one wider list and texts. IsinLookup gets olderFacts: the names of the facts that make staleData true, in the order of the form, rating once. lookupIsin stores the facts of the websites and makes no Watchlist Entry; staleData is also true when a fact of the answer comes from an earlier Fetch or no website confirmed a stored rating; ratingLowered compares each agency with its own earlier rating. agencyRatings holds up to 20 ratings instead of 6 and has one more optional field, agencyName: the name of an agency without a code. No path or error code changed, one bound is wider, and no field was removed. Not breaking.

## 0.6.0 — 2026-12-25 (CR-API-23, breaking for a strict reader)

CR-API-23 (2026-12-25, the Developer: "that one is a good idea, add this one."; FEAT-009): the lookup answer has one more field, agencyRatings: the rating of each agency when the agencies differ, the shown one first; an empty list when they agree. No path, bound or error code changed. Marked breaking: the field is required, and a strict reader with the old schema would refuse it. App and engine ship in one file, so no older reader exists.

## 0.6.0 — 2026-12-25 (CR-API-22, breaking for a strict reader)

CR-API-22 (2026-12-25, the Developer: "Could you make it work India bonds", "we need Grip, GoldenPi, EZBond"; FEAT-009): the shared type SourceCode has four more values, indiabonds, grip, ezbond and goldenpi (17 websites). They appear in factSources of the lookup answer. No path, field, bound or error code changed. Marked breaking: a strict reader with the old list would refuse a new value. App and engine ship in one file, so no older reader exists.

## 0.6.0 — 2026-12-25 (CR-API-21, breaking for a strict reader)

CR-API-21 (2026-12-25, the Developer: an alternative for NSDL India Bond Info, "yes, add"; FEAT-009): the shared type SourceCode has one more value, bondcentral (Bond Central, the 13th website). It appears in factSources of the lookup answer. No path, field, bound or error code changed. Marked breaking: a strict reader with the old list would refuse the new value. App and engine ship in one file, so no older reader exists.

## 0.6.0 — 2026-12-24 (CR-API-20, breaking for a strict reader)

CR-API-20 (2026-12-24, the Developer: an unrated bond must be easy to see, and the next interest date; FEAT-009): the lookup answer has three more fields. unrated is true when a website says that no agency rates the bond, nextInterestDate is the next interest payment, nextInterestEstimated tells whether the engine worked the date out. No path, request field, bound or error code changed. Marked breaking after the check of GitHub (2026-12-25): the answer has new required fields and refuses unknown ones, so an older strict reader would refuse it. App and engine ship in one file, so no older reader exists.

## 0.6.0 — 2026-12-23 (CR-API-19, breaking for a strict reader)

CR-API-19 (2026-12-23, the Developer: twelve websites, one engine each, one combined answer; FEAT-009): PayoutCycle has two more values, halfYearly and atMaturity, because many listed bonds pay twice a year or only at maturity. New shared type SourceCode (the 12 websites, NSDL India Bond Info added). The lookup answer has two more fields: factSources names the website that gave each fact and fetchedAt is the time of the answer (DS-06). Texts: duplicateInWatchlist says what lookupIsin can know (it has no broker input). No path, request field, bound or error code changed. Marked breaking after the check of GitHub (2026-12-25): the answer has new required fields and refuses unknown ones, so an older strict reader would refuse it. App and engine ship in one file, so no older reader exists.

## 0.5.0 — 2026-12-20 (CR-API-11, behaviour)

CR-API-11 (2026-12-20, the Developer's company rule): createBond accepts the same ISIN once per broker while nothing of the company is bought (before: 409); the same broker again, another ISIN of the company, and any bond of a company with a bought bond that is not finished stay 409. moveBond records only the bought entry and removes the other brokers' entries of the same ISIN in the same transaction. Texts of createBond, moveBond, Conflict, lookup.duplicateInWatchlist, lookup.existingBroker and the 409 convention follow. No path, field, type, bound or error code changed; documents that name contract 0.4.3 stay valid.

CR-API-12 (2026-12-20, the Developer's answer FE-S-20): BondStatus has four values (Danger, Maturing, On-going, Matured); Delayed is now Danger with dangerReason missedPayout, Settled is now Matured. New optional response field dangerReason (missedPayout | ratingLowered) on bond, dashboard holdings and search results. The kind value settled is now matured in the portfolio matrix and the payout schedule; the schedule lists upcoming payouts only. No path, request field, bound or error code changed.

CR-API-13 (2026-12-20, the Developer's answers FE-S-19): Google Drive backup. New operations startDriveConnect, disconnectDrive, listBackups, createBackup, restoreBackup, setExtraLock, removeExtraLock and checkExtraLock (58 operations, 48 paths, 13 tags); new schemas backup, backup-list, backup-result, restore-result and extra-lock-check; new read-only field prefs.extraLockOn. Restore is refused as soon as one bond or goal is saved. No operation deletes, exports or shares a backup. restoreBackup and the other backup operations have one error code per cause (driveNotConnected, appNotEmpty, appUpdateRequired, backupDamaged, backupPasswordWrong); prefs also gets driveEmailAddress and lastEmailSentAt, which the approved pages show. This change itself is additive; release 0.5.0 as a whole is breaking (CR-API-12).

## 0.4.3 — 2026-12-19 (CR-API-08, wording only)

CR-API-08 (2026-12-19, Developer answer FE-S-06 of 2026-12-18 written into the requirements, change batch FE-ANS-1): wording only — info.description no longer says the Share-prospectus action was routed to the front-end lane for a Stitch edit: the action is not built, nothing is ever shared from the app (PRD WL-F2, AF-A11), and the contract stays no-export and no-share. search-page.total no longer names the INDEXED chip, which SE-R1 no longer has (Developer answer FE-S-14). No path, field, type, bound, default or behaviour changed; documents that name contract 0.4.2 stay valid.

## 0.4.2 — 2026-12-18 (CR-API-07, wording only)

CR-API-07 (2026-12-18, requirements audit finding RQ-F-01): wording only — updatePrefs.watchlistAutoDeleteDays no longer describes an automatic deletion: it is COMING SOON, stored and returned only (DBC-11 supersedes WL-X7 / ST-X5; planned meaning with approval = DBC-H2), the same text as contracts/schemas/prefs.json; the undefined id BR-S23 is gone; the prefs schema summary and bond.createdAt no longer mention an active auto-delete sweep. layer_contract MaintenanceService.watchlist_expiry: the job is off in version 1 (regenerated from the back-end service plan, CR-BE-L-05). No path, field, type, bound or default changed; documents that name contract 0.4.1 stay valid.

## 0.4.1 — 2026-12-17 (CR-API-06, wording only)

CR-API-06 (2026-12-17, Developer answer to FE-D-09 "proceed your recommendation … update in the requirements and backend and all other documents"): wording only — an ISIN is 12 characters (letters and digits), not 12 digits: lookupIsin and searchEntities summaries, search-page exactIsinDetected and exactIsinPreview descriptions, the NSDL row of the third-party contract. No path, field, type, bound or behaviour changed (the Isin pattern was already right); documents that name contract 0.4.0 stay valid.

## 0.4.0 — 2026-12-16 (CR-API-04 additive; CR-API-05 2026-12-17 BREAKING, pre-1.0)

Company limit on Move: optional limitOverride (the acknowledged override for that one company, DBC-07/08); 409 also covers the company maximum = limit + Rs 5,000 with the new error code companyLimitExceeded (DBC-05/06). SMTP wording replaced by the Gmail API (testEmailAlert, email-test-result, third-party Gmail row; ADR-BE-0007). Whole units (DBC-33) and the required Move date (WL-E1) written as 422 checks; createBond duplicate text follows DBC-01 (other broker = v1.1, DBC-H4). Held for the next MAJOR version (breaking): prefs.companyLimit and bond.limitOverride in responses, integer qty / quantity, non-null executionDate. [Superseded 2026-12-17: integer qty / quantity and non-null executionDate shipped by CR-API-05 inside 0.4.0 (pre-1.0); prefs.companyLimit and bond.limitOverride in responses stay not taken (OD-1).] oasdiff: no breaking changes (231 warnings = the new error code value, allowed). Approval PROVISIONAL (Developer's delegation), final sign-off pending.

Contract checklist batch 1 (Overview), same version: every operation and field described (45 operation descriptions added; all 481 API schema properties now carry their own description; wrong texts fixed: prefs.driveConnected = Gmail grant, watchlistAutoDeleteDays coming soon per DBC-11, bond.creditDay fallback, bond.amount zero Money, official facts read-only DBC-28, setListingStatus unused); default UnexpectedProblem response on all 50 operations; ErrorCode x-catalog (status, type URI, retryable, client action); x-data-class on personal and financial fields; x-conventions null_vs_absent, unknown_fields, data_classes; new contracts/catalog.json (inventory, owners, consumers, lifecycle, exceptions EX-1…EX-8, open decisions OD-1…OD-4). oasdiff: still no breaking changes. Audit round 1 (AGY + OpenCode): official facts in createBond / updateBond described read-only (DBC-28, removal in the MAJOR, EX-10 — removed by CR-API-05 2026-12-17, EX-10 closed); Problem.errors[].field = RFC 6901 JSON Pointer with query:/path:/header: prefixes, maxItems 50; x-extensible-enum on 14 growable enums; server port variable; Cache-Control no-store on the 2 OAuth redirects; catalog EX-9…EX-12, files index, hand-off HO-CT-01. oasdiff: still no breaking changes.

Contract checklist batch 4 (Stage 1 External API), same version: every 401 declares WWW-Authenticate: DKBT-Nonce (RFC 9110 11.6.1); info.description records the transport and response headers (no HTTPS on loopback, no-store, nosniff, X-Frame-Options DENY, no CORS), the status codes not used on purpose (403, 428, 503, 426) and 414 / 431, and the in-flight Idempotency-Key rule (waits, then stored answer); the 9 identical 502 bodies now reference components.responses.UpstreamFailed. oasdiff: still no breaking changes.

Batch 4 auditor minors: format: email on the prefs response (the request side waits for the MAJOR); info.x-audience / x-consumers; oauthCallback documents its protocol side effect (EX-13); the dismissUpdate example moved to the media type; IF-P1 marked closed in info.description; CI example step also validates shared response examples (212). oasdiff: still no breaking changes.

Contract checklist batch 8 (Stage 5 Third-party), same version: third_party_contract vendor rows point at the backend gateway modules and gain operations_used, criticality, fallback, legal_basis, sla_support, supplier_assessment, quota and vendor_references; Google auth aligned with the backend design (gmail.send only, no openid / ID token, Desktop-app client); contradictions with the backend removed (GitHub token, retry classes, Gmail guards, alert copy marker, legacy test claims); open items TP3-P7…P10, handoffs HO-CT-07…09.

CR-API-05 (2026-12-17), same version — BREAKING, accepted before 1.0.0 (SemVer 2.0.0 §4; no code consumes the contract yet); OD-1…OD-4 decided PROVISIONAL: integer qty / quantity; executionDate required non-null; official bond facts removed from the createBond / updateBond request bodies; request bounds in the schemas (qty / quantity ≤ 10,000,000, cycleNumber ≤ 1,200, moveBond.goalId ≤ 30 characters, Money.amountMinor ≤ 2^53 − 1); searchEntities query → q; format email on the PATCH /prefs emailAddress; RateLimit-Policy / RateLimit replace X-RateLimit-*; setListingStatus deprecated; prefs.gmailConnected added and driveConnected now means the Drive backup grant; the version 1 app sends no limitOverride (no override screen in the locked front end). The contract-lint oasdiff gate still treats any breaking change as a failure — its pre-1.0 rule needs the Developer's approval (recorded in contracts/catalog.json HO-CT-12).

Migration (CR-API-05) — client (Flutter app, not yet built): send qty / quantity as whole numbers and executionDate always; never send official bond facts on createBond / updateBond; call searchEntities with q; read RateLimit-Policy / RateLimit; read prefs.gmailConnected for the Gmail state and prefs.driveConnected for Drive; do not call setListingStatus. Example — createBond body before: {"isin":"INE000A00001","watchState":"watching","qty":10.0,"couponPercent":9.5,"rating":"AA"} → after: {"isin":"INE000A00001","watchState":"watching","qty":10} (official facts come from the depository sync; sending them is now 400). Full examples: contracts/openapi.yaml. Back end: catalog HO-CT-10.

Contract lock batch 11a, same version: x-data-class tags completed on the owner Money / yield fields (personal-financial) and goal.name (user-text); official facts (faceValue, couponPercent) stay untagged (class app). Lock records in contracts/locks/.

## 0.3.2 — 2026-12-15 (CR-API-03, additive)

Backend design Stage 3 data access: 409 Conflict on removeInvalidBond (the position is held or moved). Fetch merges get no 409: a provider record the database refuses is skipped and logged. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending.

## 0.3.1 — 2026-12-15 (CR-API-02, additive)

Backend design Stage 3 data access: 409 Conflict on updateBond (fill-once rule refused), createGoal and updateGoal (same name and dates exist). Stale If-Match stays 412; without If-Match a stale write cannot happen. A replayed sendFeedback returns 202 from the stored outbox row. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending.

## 0.3.0 — 2026-12-14 (CR-API-01, additive)

Backend design Stage 2 API: jsonSchemaDialect; Location + ETag on 201s; ETag + optional If-Match (412) on the four PATCH operations; 413 / 415 / 422 on writes with a body; rate-limit headers on the shared 429 response; Allow on 405; 406 defined; an example on every error response; x-feature-ids on updateBond and getBondHistory. Every response object now lists all its properties (unknown = null); five inline response schemas moved to contracts/schemas/; examples on the six older shared error responses; X-RateLimit-Reset is seconds until reset, not Unix time; PATCH semantics written; maxItems on bounded lists; api_style_selection §1.9/§1.10 wording updated. Inline list responses follow the same field rule; Problem uses the RFC 9457 omit rule (type/instance not nullable); bond.qty is an integer; retry guidance, request bounds and the 405/406 note added to the description. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending. getHealth checks the database for real (500 when not ready). CI: 7 Spectral house rules; oasdiff now fails the build on a breaking change.
