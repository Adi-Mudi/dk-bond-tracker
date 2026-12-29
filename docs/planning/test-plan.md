# Test Plan — DK Bond Tracker

| | |
|---|---|
| Version | 0.3.0 · **complete**: chapters 1 to 15. Pass 1 (chapters 1 to 6) locked 2026-12-18 (`docs/planning/locks/test-plan-pass1-v0.2.0.json`); the whole plan locked 2026-12-18 (`docs/planning/locks/test-plan-v0.3.0.json`) |
| Status | all 127 checks audited in 5 batches, each passed by AGY and OpenCode; 17 checks partial and 5 not applicable, each with its reason (`docs/reviews/test-plan/`) |
| Date | 2026-12-18 |
| Owner (QA lead) | the Developer |
| Approval | version 0.2.0 approved PROVISIONAL on 2026-12-18 for the QA lead, product owner and tech lead (one person, the Developer); final signature at step 6.2; baselined with the requirements at step 4.3 |
| Standard | ISO/IEC/IEEE 29119-3 test plan, 29119-2 process, ISTQB levels |

This is the one test plan of the product. There is no separate company test policy, so this plan also sets the test policy and the test strategy. The older plan in `legacy/` belongs to the retired app and is reference only.

## 1. Inputs

| Input | Where | State |
|---|---|---|
| Requirements and acceptance criteria | `docs/planning/` PRD 1.6.0 (292 requirements, 403 criteria), core data rules DBC (49 rules, 75 criteria) | draft, audited in step 4.2 |
| Traceability | RTM 1.6.0: 341 rows, one test case each. **326 belong to version 1**, the others to a later version, 4 are on hold, 3 are replaced by newer rules | in use |
| Features | `docs/planning/feature-inventory.html` (228 screen features) | in use |
| Quality targets | `design/nfr/nfr-design.json` (34 records with check and level) | locked, provisional |
| Security requirements | `design/security/security-design.json` (SEC-01 to SEC-20), `threat-model.json`, `risks.json` | locked, provisional |
| Contract | `contracts/openapi.yaml` 0.6.0 (58 operations) | locked, provisional |
| Screens | `design/frontend/stitch/confirmed/`; open points in `docs/planning/front-end-gaps-report.html` | locked by the Developer; 25 answers open |

## 2. Context

### 2.1 In scope

| Test item | Baseline | What is tested |
|---|---|---|
| Android app (Flutter shell) | screens in `design/frontend/stitch/confirmed/`, map in `app-navigation.yaml` | every page, sheet and dialog of version 1, app lock, hidden amounts, offline use |
| Engine (Python, inside the app) | `design/backend/`, contract 0.6.0 | all 58 operations, business rules, jobs, errors; the two automatic-fetch operations only as "coming soon" (they answer, but nothing is fetched) |
| Database (SQLite `bonds.db`) | physical model v0.9.0, migrations in `db/on-device/` | rules, triggers, migrations, recovery after a crash |
| Outside connections | `design/integration/` (17 bond websites, Gmail, GitHub releases) | reading saved sample pages, timeouts, failures, blocked websites, sign-in pages; by hand, every real website (§9.1) |
| Release package (APK) | `design/deployment/` | fresh install, update over an older version, signature, permissions |

### 2.2 Out of scope, with reason

| Not tested | Why |
|---|---|
| Web app, iOS, tablets, foldables | not part of version 1 (phone only) |
| Google Play tracks and store checks | the app is installed directly, not through Play |
| Later versions: WL-B1, WL-B2 (rating card), WL-C9 (default history), WL-C34 (FEAT-241, report a Fetch problem: nothing is sent before a tap, the content shows first, no amounts and no holdings), WL-D6, WL-D7 (broker comparison), WL-D8 (NSDL list), WL-E2, WL-E3 (link to goal), ST-X7 (text size option), ST-X8 (themes), phone notifications (OD-AR-1) | not in version 1. **WL-E2 and WL-E3 move into scope if the Developer says yes to FE-S-18** |
| Later parts of WL-C14, DBC-04, DBC-07 (source note, editable limit, limit exception) | only their version 1 part is tested |
| On hold: DBC-H1 to DBC-H4 (with real automatic fetch) | no design yet |
| Replaced: WL-C4, WL-X7, ST-X5 | the newer rules DBC-01 and DBC-11 are tested instead |
| Google Drive backup and restore | part of version 1; designed in `design/security/backup-encryption.md`; its tests are section 8 there and run before the flag DRIVE_BACKUP is switched on |
| Other languages and right-to-left text | English (India) only |
| Sessions with several users | one owner, one phone |
| Files in `legacy/` | reference only |

### 2.3 Assumptions and constraints

- One developer. Builder, tester and approver are the same person; the auditors AGY (first) and Kimi (last) (AGY and OpenCode until 2026-12-22) check the high-risk results independently.
- One reference phone. Since 2026-12-24 the spare phone 1dffcaf1 of the Developer is used for every test on a device.
- No automatic test calls a live website. Saved sample pages stand in for the sources; Gmail uses a test mailbox. The one exception is `make live-test`, started by hand (§9.1).
- The owner's real data is never copied into a test.
- The release version cannot be read over USB. Which build is measured is open (OD-OBS-1).
- No test budget except the phone; tools are free.

### 2.4 Who is told what

| Who | What | When |
|---|---|---|
| Developer | result of every automated run | on every pull request |
| Developer | one-page test report | before every release |
| AGY, then Kimi | results of high-risk areas | before every release that changes them |

## 3. Objectives

The plan must prove four things before version 1 is released:

1. Every acceptance criterion of version 1 was executed at least once and passed.
2. Every quality target is met, or the Developer has accepted the gap in writing.
3. No critical or major defect is open.
4. The engine and the app both follow the contract.

The objectives are checked at the release gate (pass 2).

### 3.1 Quality characteristics (ISO/IEC 25010:2023)

| Characteristic | Targets | Test type | Level |
|---|---|---|---|
| Functional suitability | 291 requirements of version 1, NFR-FS-001 | function tests; review of the traceability list before each release | L1 to L6, review |
| Performance efficiency | NFR-PERF, NFR-CAP | speed, volume, long run | L3, L5 |
| Compatibility | NFR-CMP-001 (oldest Android version), NFR-CMP-002 (update keeps the data) | install and update on the oldest and the newest supported Android | L5 |
| Interaction capability | NFR-UX, AF-A9, AF-A13 | accessibility, owner walk-through | L2, L5, L6 |
| Reliability | NFR-REL | crash during save, restart, outage of a source | L3, L5 |
| Security | SEC-01 to SEC-20, NFR-SEC-001 | scans, access tests, misuse cases, hidden amounts and lock on every page | L1 to L5 |
| Maintainability | NFR-MNT | layer rules, static checks, coverage | L1, L2 |
| Analysability (part of maintainability) | NFR-OBS | reading the log file of the phone, time until an alert appears | L3, L5 |
| Flexibility | NFR-FLX-001 (migrations), NFR-FLX-002 (updates) | migration from every older version, signed update | L3, L5 |
| Safety | no harm to persons possible; money data is covered by reliability | not applicable | — |

### 3.2 The four quadrants

| | Supports building | Looks for problems |
|---|---|---|
| **Business side** | examples from the acceptance criteria (L3, L4, L5) | owner walk-through, exploratory sessions (L6) |
| **Technical side** | unit and widget tests (L1, L2) | speed, long run, security, crash tests (L3, L5) |

## 4. Risks

### 4.1 Scale

Likelihood and impact from 1 to 5. Score = likelihood × impact. **High** 15 or more · **medium** 8 to 14 · **low** 7 or less.

Impact 5 = money data lost or wrong for ever · 4 = app unusable or data seen by others · 3 = a function fails, a way around exists · 2 = annoying · 1 = cosmetic.

### 4.2 Product risks (what may fail for the owner)

| ID | Risk | L | I | Score | Source | Areas |
|---|---|---|---|---|---|---|
| TR-01 | A wrong amount, tax or total is saved or shown, and cannot be corrected later | 3 | 5 | **15 high** | DBC-17, DBC-24 to DBC-27, FE-S-15 | payments, totals, TDS, goals |
| TR-02 | Data is lost or damaged by a crash, a full disk or a migration | 2 | 5 | 10 medium, **treated as high** | ARCH-R-04, NFR-REL-001 | every save, migrations, start |
| TR-03 | An update cannot be installed, or installs without the data | 2 | 4 | 8 medium, **treated as high** | ARCH-R-07, ARCH-R-09, NFR-CMP-002 | release package |
| TR-04 | Amounts are visible although hidden, or in logs, previews or mails | 3 | 4 | 12 medium | SEC-03, SEC-09, SEC-12, SE-R6 | all pages, logs |
| TR-05 | The engine does not start, or starts too slowly | 3 | 4 | 12 medium | ARCH-R-02, NFR-PERF-004 | app start |
| TR-06 | A rule is broken: two active bonds of one company, a limit exceeded, a holding deleted | 2 | 4 | 8 medium | DBC-01 to DBC-08, DBC-22, DBC-23 | Add Bond, Move, Remove |
| TR-07 | Wrong facts are taken from a source page that changed (ARCH-R-05 scores the missing page, 8; this row the wrong value) | 4 | 3 | 12 medium | ARCH-R-05, DS-03, DS-06 | lookup, sync |
| TR-08 | A missed payment or a lower rating is not shown | 2 | 4 | 8 medium | DBC-29, DBC-30, ARCH-R-10, WL-C24 to WL-C26 | alerts, status, Add Bond |
| TR-16 | A website goes silent, asks for a login or changes, and nobody sees it | 4 | 4 | **16 high** | DS-07, FEAT-009 XC-15, XC-38 to XC-40 | lookup |
| TR-17 | An own value of the owner hides a danger, or an old value looks new | 3 | 4 | 12 medium | DBC-28, WL-C24, WL-C30, WL-C32 | Add Bond, Edit target |
| TR-09 | Another app or a web page on the phone uses the engine | 1 | 4 | 4 low, **treated as medium** | T-02, T-03, HO-SEC-01, SEC-15 | engine access |
| TR-10 | Pages become slow with 500 bonds and 10,000 payments | 2 | 3 | 6 low | NFR-CAP-001, NFR-CAP-003 | lists, totals |
| TR-11 | The app cannot be used with large text | 3 | 3 | 9 medium | AF-A13 | all pages |
| TR-12 | A package from outside brings harmful code | 3 | 4 | 12 medium | ARCH-R-03, SEC-07 | build |
| TR-13 | The app lock can be passed, or the owner is locked out | 2 | 4 | 8 medium | SEC-02, T-01 | app lock, return to the app |
| TR-14 | The Google connection leaks its key, or stays broken without notice | 2 | 4 | 8 medium | SEC-11, SEC-14, SEC-15, HO-SEC-02 | email alerts, feedback, connect and disconnect |
| TR-15 | The phone is lost and no second copy exists | 2 | 5 | 10 medium | ARCH-R-01, SEC-P7 | backup: the proofs of `design/security/backup-encryption.md` section 8; open until they pass |

TR-02 and TR-03 are treated as high although their score is lower: their result cannot be undone. Where a risk also stands in `design/architecture/risk-register.json`, the score is the same; a different score is explained in the row.

### 4.3 Project risks (what may stop testing)

| ID | Risk | L | I | Score | What is done |
|---|---|---|---|---|---|
| TP-01 | One person builds, tests and approves (ARCH-R-08) | 2 | 4 | 8 medium, **treated as high** | AGY and then Kimi check high-risk results; the Developer signs |
| TP-02 | The reference phone is not chosen | 3 | 3 | 9 medium | choose it before the first engine test on a phone (HO-NFR-04) |
| TP-03 | Screens are missing or not decided when their tests are written | 3 | 3 | 9 medium | close the front-end gaps report before the build |
| TP-04 | The measured build cannot be read | 3 | 2 | 6 low | decide OD-OBS-1 at the final signature |
| TP-05 | Saved sample pages get old and tests pass against yesterday's website | 4 | 2 | 8 medium | a manual check of the live sources before each release |
| TP-06 | A test follows an outdated line, because locked designs still have open change requests (ARCH-R-11) | 3 | 3 | 9 medium | the readiness document lists every open request; it is closed before the feature is built |

Owner of every risk: the Developer.

### 4.4 The risk decides how deep we test

| Score | What every area with this risk gets |
|---|---|
| High, or treated as high | every criterion, boundary values, decision tables, misuse cases, a crash in the middle of the action, and an independent check |
| Medium | every criterion, boundary values, at least two failure cases |
| Low | every criterion, one failure case |

An area without a risk row gets the depth "low", **except security (app lock, keys, engine access, hidden amounts): never below medium**. The risks are reviewed at the planning of every iteration and after every critical defect.

## 5. Test levels

Each level has one purpose. It has one tool; only L1 has two, because the product has two programming languages.

| Level | Purpose | Tool | Test basis | Expected result comes from |
|---|---|---|---|---|
| L1 Unit | one rule or calculation, in the engine or in the app code behind the pages (reading answers, error types, ISIN format, page state) | pytest for Python, flutter_test for Dart: one tool per language | core data rules, service design, contract | worked examples in the rules |
| L2 Widget | one part of a page in each of its states | flutter_test (with pictures) | screens, shared component list | confirmed screens, AF and page criteria |
| L3 Integration | engine with a real SQLite file and saved sample pages | pytest with a temporary database | database design, integration design | database rules, checked sample results |
| L4 Contract | every operation against the contract | Schemathesis | `contracts/openapi.yaml` | schemas and status codes of the contract |
| L5 Device | whole app on the phone: main journeys, speed, update, crash, accessibility | integration_test; a written hand check where no tool can do it (200 % text, update of the installed app, reading the log) | acceptance criteria, quality targets | criteria and numbers of the targets |
| L6 Owner acceptance | the owner uses the staging app and decides | written walk-through | the five main journeys (NFR-UX-007) | the owner: yes or no |

The quality design names four levels (L1 unit, L2 integration, L3 device, L4 owner). They map to this table as follows: its L1 = L1 and L2 here, its L2 = L3 and L4, its L3 = L5, its L4 = L6.

### 5.1 Owner acceptance

- **Starts when:** the staging app is installed, L1 to L5 are green, and no critical or major defect is open.
- **Ends when:** all five journeys are done without help, and the owner has written yes with the date.

### 5.2 What runs when

| When | What | Time limit |
|---|---|---|
| every commit and pull request | L1, L2, fast part of L3, contract check, static checks | 10 minutes |
| every merge to `feat` | all of L1 to L4 | 15 minutes (NFR-MNT-004 sets 15 minutes also for pull requests; 10 is our own, stricter limit) |
| once a week | dependency scan, long random tests of L4 | 2 hours |
| before every release | everything, plus L5 on the phone and L6 | no limit |

A slow test never blocks a small change; it moves to a later row.

## 6. Order of the work

Understand the context (2) → find and score the risks (4) → choose how deep to test (4.4) → choose levels and tools (5) → staffing and schedule (pass 2) → write the plan → check by AGY first and Kimi last, in a new session each time → approval by the Developer → publish on `feat`.

Pass 2 adds: coverage targets, test types, data, environments, defects, reports, release gate, estimates and schedule.


# Pass 2 — details

Chapters 7 to 15 were written after the outline was locked on 2026-12-18.

## 7. Tools and test split

### 7.1 Tools

One tool per level, decided in `docs/adr/0003-test-tools.md`: pytest and flutter_test (L1), flutter_test with golden files (L2), pytest with a temporary SQLite file (L3), Schemathesis (L4), integration_test with written hand checks (L5), a written walk-through (L6).

### 7.2 How many tests per level

| Level | Share of all tests | From |
|---|---|---|
| L1 Unit | at least 70 % | `design/backend/api/api-detail.json` S4-L5-7.3 |
| L2 Widget and L3 Integration | about 20 % | same |
| L4 Contract and L5 Device | at most 10 % | same |

### 7.3 Static checks count as tests

| Check | Pass rule |
|---|---|
| Code review | every pull request is read once before it is merged; high-risk areas also by AGY or Kimi |
| ruff, flutter analyze | 0 errors, 0 warnings |
| import-linter and layer guard | 0 forbidden imports between layers or features |
| Contract lint (Spectral, oasdiff) | 0 errors; no breaking change without a changelog line |

### 7.4 A tool is trusted only after it failed once

Before a tool's result counts, it runs once on a planted fault and must fail: a wrong TDS sum for pytest (L1), a wrong ISIN check digit accepted for flutter_test (L1 Dart), a removed database trigger for pytest on SQLite (L3), a changed field for Schemathesis (L4), a moved button for the golden files (L2), a missing button on the Dashboard for integration_test (L5), a removed spoken name for the accessibility check, and a planted change that mutmut must report as surviving when its test is removed. The run is written into the test report.

| Tool | Planted fault | Found | Run |
|---|---|---|---|
| golden files (L2), FEAT-242 XC-21 | one colour by the smallest step; one gap 4 dp larger; Coupon and Expected Yield swapped; the button Cancel missing; the month of the Rating history in two lines | all five, in 8, 6, 7, 6 and 5 pictures; the unchanged app passed | 2026-12-28, a Codespace, commit 87bc67af |
| integration_test (L5), FEAT-242 XC-22 | Back does not close the open sort list, it leaves the page | yes, TC-94 failed at that step; the other journeys of that part passed | 2026-12-28, Android 16, run 52355373105 |
| the update of an older app (L5), FEAT-242 XC-23 | the update changes the note of one bond, which the ledger does not show | yes, by the comparison of the rows: 1 of 3 rows of bond_position; the page itself looked right | 2026-12-29, Android 16, run 52426822568 |
| Schemathesis (L4), FEAT-242 XC-25 | a field of an answer has another name; an engine that refuses every request; a renamed operation | yes, TC-110, TC-129 and TC-130 plant them in every run and must find them; the last two were added after audit E69; the first run also found a real difference: `instance` with { } was no URI reference | 2026-12-29, a Codespace, branch feat-242-tests-part-2 |
| OWASP ZAP (test 9.2), FEAT-242 XC-26 | the search of the bonds puts its text into the SQL | yes, SQL Injection at GET /bonds; the engine of the app had no finding in 3,098 requests, all 15 operations reached | 2026-12-29, a Codespace, network without a way out |
| speed test (tests 9.1 and 9.16), FEAT-242 XC-27 | one address waits half a second; the engine keeps 150 MB more | yes, both named. The engine of the app: every operation within its limit on 3.2.1, in both of two runs; the slower run: getBonds with 400 watched bonds p95 158 ms alone and 184 ms at the peak (limit 200 ms), start 1.4 s, at most 89 MB, no damaged row. Before FEAT-022 (pull request 547) getBonds was over it: 346 and 411 ms on 3.1.0. The numbers of the phone are still to be measured | 2026-12-29, a Codespace, network without a way out |
| mutmut (8.5), FEAT-242 XC-28 | nearly all tests are left out | yes, 14.9 % noticed and the script failed; with the tests 95.1 % of 914 changes noticed (85.7 % before TC-117 to TC-128 were written); most of the other 45 change nothing that can be seen | 2026-12-29, a Codespace |

The faults were planted on the test computer only; no commit holds one in the app. The attack scan, the speed test and mutmut plant theirs in their own test engine when they are asked to.

The speed test times every built operation but `lookupIsin`: that one waits for websites, so its time is theirs. Its limit, the answer after at most 30 seconds, has a test of its own (FEAT-009 TC-34).

The way of the phone (`journeys.sh` with the installed app) was tried on the emulator of Android 16 before any phone: in run 52365632664 a journey failed, in the runs 52369730995 and 52375704817 all passed. Each time the bonds of the test app had the same checksum before and after, and the same test app came back.

On the Developer's phone (Android 10, letters at 115 %) all four parts passed on 2026-12-29 with the app of commit cd21975f: 26 data files of the test app had the same checksum before and after, the same test app came back, and the original app kept running. There the journeys only say "offline"; the network is really switched off on the emulators.

The speed of the Watchlist is measured on the same phone in the TEST app with 100 and 400 invented bonds (`journeys.sh` with `DKBT_SPEED`), as a profile build with the page, the engine and the database of the app. The first run, 2026-12-29, with the app of commit 2dfdfe34: tap on the icon to the first bond 5.6 s (100 bonds) and 6.1 s (400), the list from the engine 566 ms and 879 ms, a new order 0.7 s and 1.0 s, the Details 0.25 s, 99 of 100 pictures of a scroll ready within 35 ms and 24 ms, memory 233 MB and 257 MB. NFR-PERF-004 (3.5 s) is not met there; the repairs are on the branch feat-022-phone-speed.

### 7.5 Who checks high-risk work

Every test of a high-risk area (TR-01, TR-02, TR-03, TP-01) is read by AGY or Kimi before its feature is closed. The writer of a test never closes its review.

## 8. Coverage and how tests are designed

### 8.1 Coverage per layer

| Layer | Target | Kind |
|---|---|---|
| Engine services and rules (`rules.py`) | at least 90 % | branches |
| Engine repositories and controllers | at least 80 % | branches |
| Engine gateways | at least 80 % | lines, on the saved sample pages |
| App code behind the pages (Dart: state, data, rules) | at least 85 % | lines |
| App parts (widgets) | at least 70 % | lines |

One number for the whole product is never used.

### 8.2 Every acceptance criterion has a test

Each criterion of version 1 has at least one test that names it (for example `TC-PF-E8`). The traceability list shows which test, which run and which build.

### 8.3 How test cases are chosen

| Risk | Techniques |
|---|---|
| High | boundary values, decision tables, state changes, misuse cases, error guessing, a written exploratory session |
| Medium | equivalence classes, boundary values, two failure cases |
| Low | equivalence classes, one failure case |

Examples: the company limit Rs 1,00,000 + Rs 5,000 is tested at 1,05,000 and 1,05,000.01 (DBC-05); TDS at 0 % and 10 % on an interest payment, and a principal payment that TDS never reduces (PF-E3); the holding status as states and their changes: Danger (missed payout, rating lowered), Maturing, On-going and Matured, calculated when read and never stored (DBC-29).

### 8.4 Contract tests on both sides

The engine is tested against `contracts/openapi.yaml` (L4). The app is tested against a fake engine that answers with the examples of the same contract: in L1 and L2 a small Dart fake built from those examples; the separate mock server the app can be started against (Prism is suggested) is **not chosen yet** and stays open in HO-CT-16, for the Developer, together with pinning the contract tool versions. A second, separate consumer does not exist, so consumer contracts (Pact) are not used (S4-L5-7.12).

### 8.5 Test strength

mutmut runs on the rules of the engine before each release (`config/scripts/strength_test.py`). At least 70 % of the planted changes must make a test fail. Tests longer than 0.1 s are left out of this run; that can only make the share smaller. The services of the engine are not measured yet; the weekly run needs a line in a workflow and waits for the Developer's yes. A test without an assertion fails the review.

### 8.6 Generated requests

Schemathesis sends 100 generated requests per operation on every pull request and every merge to `feat`, and 1,000 per operation once a week (`DKBT_REQUESTS=1000`). The first 1,000 passed on 2026-12-29 in a Codespace; the weekly run needs a line in a workflow and waits for the Developer's yes.

### 8.7 Every fixed fault gets its own test

A fix is complete only with a test that fails without the fix and passes with it.

### 8.8 Test cases record

ID, requirement, preconditions, inputs, steps, expected result, priority (P1 to P3, from the risk), level. The PRD test cases already have the first and the last ones; the rest is added when a feature is planned.

## 9. Test types beyond functions

| # | Type | What | Pass value | Level |
|---|---|---|---|---|
| 9.1 | Speed and volume | 3 × the one-user peak for 60 s with the full data set (500 bonds, 10,000 payments, 1,000 alerts, 5,000 cached facts); a soak of 30 minutes. A stress test is not done: one user cannot overload the app | reads p95 ≤ 200 ms and p99 ≤ 500 ms, writes p95 ≤ 300 ms and p99 ≤ 800 ms (back-end latency budget); dashboard open ≤ 2.0 s (NFR-PERF-001); every page open ≤ 3.0 s p95 with the full data set (NFR-CAP-001); start ≤ 3.5 s (NFR-PERF-004); engine ≤ 150 MB; 0 damaged rows or deadlocks while a sync runs during scrolling and editing (NFR-CAP-002); 0 crashes | L3, L5 |
| 9.2 | Security | ruff and a bandit-class static check of the engine, flutter analyze, pip-audit and osv-scanner on every pull request (blocking high findings) and weekly; secret scan; a dynamic scan: CI starts the engine on 127.0.0.1 with a test key and runs an OWASP ZAP API scan beside Schemathesis (security design, dast); nonce tests on every operation (missing or wrong key → 401); one test per core data rule; misuse cases from the threat model (T-01 to T-03). **App lock (SEC-02, TR-13):** fingerprint and phone PIN, success and failure, the fallback message, the timeout, locked again after the app was in the background or force-stopped, never a silent way past. **Google connection (SEC-14, SEC-15, TR-14):** connect and disconnect, PKCE sign-in, no plain-text traffic, a lost or broken connection is noticed and shown to the owner with a message, disconnect revokes the key at Google and clears it from the Keystore, keys never in the log. A static check of the release APK (MobSF-class) and hand checks for storage, network and platform. Before the first public app release: our own ASVS / MASVS check of app lock, backup and fetch, reviewed by AGY (first) and Kimi (last); no paid outside check (Developer 2026-12-20, OQ-10) (security design, external_check) | 0 high or critical findings | L1, L3, L4, L5 |
| 9.3 | Accessibility | automatic: touch area and contrast in every widget test; by hand on the phone, following a written list of steps per journey: the five journeys (NFR-UX-007) at 200 % text, and once with Switch Access and Voice Access (FE-B-11). TalkBack is retired (2026-12-28, the Developer: the owner is the only user and does not use it); tests of spoken names that exist keep running | 0 failures of WCAG 2.2 A or AA on the main journeys | L2, L5 |
| 9.4 | Compatibility | the oldest supported Android (API 28, Android 9) on an emulator with at most 4 GB of memory, the newest Android on the emulator and the Developer's phone; 360 and 412 dp wide (NFR-CMP-001). No browsers: there is no web app | every journey works | L5 |
| 9.5 | Language | English only, so no right-to-left layout; a pseudo-locale (every text 40 % longer, with accents) in the widget tests; 200 % text on every page (NFR-UX-003) | nothing cut off or overlapping | L2, L5 |
| 9.6 | Install, update, migration | fresh install; update from every released version still in use (at first: none) with data, until then from the first app that can save bonds, database version 3 (`config/scripts/update_test.sh`, FEAT-242 XC-23, on every pull request that changes the app); migration of the database from every older version | no data lost, signature checked | L3, L5 |
| 9.7 | Network and interruptions | offline, slow network (the throttled 4G profile of HO-NFR-04), a call during a save, turning the phone, the app in the background, Android closing the app, a permission refused (the Google sign-in cancelled, notifications refused once they exist) | typed text kept (HO-NFR-06), no double save, a message with Retry | L5 |
| 9.8 | Recovery | the app killed during a save, repeated; restart; a source down | no saved data lost, the database starts cleanly every time (NFR-REL-006), usable again in ≤ 10 s (NFR-REL-005). Backup and restore, with their recovery point and time: the proofs of SEC-P7. No failover: one phone, no server | L3, L5 |
| 9.9 | Usability | the owner does the five main journeys without help (NFR-UX-007). Five or more users are not possible: one owner | 5 of 5 journeys; the owner says yes | L6 |
| 9.10 | Exploratory | a 30-minute session with a written goal for every high-risk feature when it is finished, and again before each release; notes kept | findings recorded | L5 |
| 9.11 | Pictures | golden files of the shared parts and the main pages at 360 and 412 dp and at 200 % text, compared on every pull request; screenshots of the main pages on the reference phone with each release | no change that was not intended | L2, L5 |
| 9.12 | Check after install | after installing a new version: the app starts, the five main pages open, one payment can be entered on test data | all pass | L5 |
| 9.13 | Faults on purpose | a source answers slowly, a source is down, the engine is stopped | the last data stays, a message with Retry, the engine restarts once; the matching local alert and log line appear (9.14) | L3, L5 |
| 9.14 | Log lines, metrics, alerts | every new operation writes its log line and its local metric; every alert rule fires on a planted fault; no amounts, ISINs, e-mail addresses or keys in any line (NFR-OBS-003). No traces: one process on one phone. Which build's log can be read is still open (OD-OBS-1, TP-04) | 0 forbidden values; every rule fired once | L3, L5 |
| 9.15 | Privacy | email alerts and the Google connection only after the owner turns them on, and off again; hidden amounts on every page; screenshots blocked as decided (FE-S-23); Remove leaves no trace in `bonds.db`; clearing the e-mail address and disconnecting Gmail remove them (security design, erasure). Data export and account deletion do not exist | as decided | L5 |
| 9.16 | Phone resources | start time, memory (engine ≤ 150 MB), battery over the 30-minute soak, processor use of the moving name (AF-A1: at most 3% of one core over a minute; measured 2.4% on 2026-12-25 with a round every 30 seconds), app size and whole-app memory (budgets still to be set, HO-NFR-05), frames while scrolling: p99 frame stall ≤ 100 ms with the full data set (NFR-CAP-003) | the numbers of the quality design; a missing budget is recorded, not invented | L5 |
| 9.17 | Web speed | not applicable: no web pages | — | — |
| 9.18 | Help tools tested | 200 % text, Switch Access, Voice Access | as 9.3 | L5 |
| 9.19 | Usability score | no score for one person; the target is 5 of 5 journeys and the owner's yes | as 9.9 | L6 |
| 9.20 | Outside services | each source on its saved pages, including its errors and blocking; the Google sign-in and Gmail with a test account and test mailbox, including a refused, expired and revoked grant; GitHub releases with saved answers; a live check of every source by hand before a release | every failure case answered as designed | L3, L5 |
| 9.21 | AI features | not applicable: the app has no AI feature | — | — |

### 9.1 Bond websites and the Add Bond form (FEAT-009, added 2026-12-25)

| Test | How | When |
|---|---|---|
| Each of the 17 engines alone | saved real answers: every kind of bond, an unknown bond, a changed page, a fault (`apps/backend/tests/test_feat009_*.py`, `test_feat237_*.py`) | every commit |
| All engines together | one website after the other fails with 8 kinds of fault; the others still answer | every commit |
| Ratings | newest rating, low rating wins, old rating of a seller never hides it, "Agencies differ", "Not known", "Unrated", a withdrawn or suspended rating never shows on the form; each agency only against itself: raised, lowered by any step, ended and rated again (WL-C26, WL-C31, DBC-29) | every commit |
| Random texts | 400 random texts for each reader of website texts | every commit |
| Code broken on purpose | each new rule is broken once by a script; a test must fail | with each new rule |
| Every real website | `make live-test`; one website: `make source-check SOURCE=<name>`. A website without data fails the run and names its repair guide | by hand: before each release and when a website fails |
| CDSL and CRISIL | `make live-test PERSON=1`, started by a person, because both refuse AI assistants | as above |
| The form | widget tests of WL-C5 to WL-C33: own values, "No end date", "Already ended", limits with their exact messages, commas, broker names, Hide amounts; the app with the real engine and saved answers | every commit |
| The phone | real bonds in the separate test app; then the newest real app is installed | before each hand-over |

Test cases: TC-1 to TC-191 in `docs/specs/FEAT-009.md` §8. Retired by the Developer, 2026-12-28: the walk with TalkBack (TC-30, issue #504).

### 9.1a Own values and stored facts (FEAT-237, FEAT-240, FEAT-242, FEAT-243, added 2026-12-26)

| Test | How | When |
|---|---|---|
| The owner's values are safe | a Fetch with other values for every fact changes no own value (DS-10, DBC-28) | every commit |
| Warnings stay | a better own value never removes a sign, in every combination of website and own value (WL-C24) | every commit |
| Old data is named | a Fetch without some values: the line names each shown saved value in the order of the form, and no other (WL-C32) | every commit |
| Fetch counts down | a fixed clock at 60, 45, 1 and 0 seconds: the ring and the message show the same second; no lookup before the end; a website that asks to wait gives its own seconds; no ring for Offline, App error, Not Found and old data (WL-C33) | every commit |
| Rating messages | the five cases of the locked board word for word; the two questions for each agency; First rating on day 90 after the start and First known on day 91, without a day and without a start date; two agencies in one red box; only the word "Downgrade"; the early warning only for a negative watch; the three newest agencies with month and year, with 3, 4, 6 and 12 agencies, and a fourth row for an old lowest rating; a raise of 2015 in green; Withdrawn, and rated again after it; four boxes in their order, and the box Extra support (CE) after them, only when the rating in the box ends with (CE), and never at D(CE); the window Rating history with 40 changes; 200 percent letters on a 320 dp phone; the 81 cases of the rating evidence, bought and not bought, again in another order; nothing of it is stored (WL-C26, WL-C29, WL-C31, WL-C35, WL-C36, WL-C37, DBC-29) | every commit |
| What stands behind a bond | every row of the box Security with its exact remark; the saved answers of India Bond Info give percentage, what it covers and text; wrong or missing values read "not known", never a guess; the asset cover at 74.99, 75, 99.99 and 100 percent has the right colour, the number in tag and line is the same and never contradicts it; below 75 percent the risk sign Low asset cover is counted, for every bond in the same way (WL-C24); More opens without a call, also with a long text at 200 percent letters (WL-C10) | every commit |
| The cover columns of database version 3 | every row and value kept, also of unsecured bonds; the six columns are empty until the next Fetch (WL-C10) | every commit |
| Watched and bought | every field can be changed and emptied while the bond is watched, and is refused after the Move (DBC-24, DBC-35, WL-F2) | every commit |
| One broker, three names | old entries at "Zerodha" and "Kite" keep their names; the same ISIN at another writing is refused (DBC-01) | every commit |
| The day a bond ends | Save on the day before, on the day and on the day after the maturity date, by the day in India (WL-C14) | every commit |
| Upgrade to database version 3 | every row and value kept; the safety copy still exists after a Remove and a restart (DBC-22) | every commit |
| One rule for every bond | the same facts with an ISIN that starts with IN0, IN1 and INE give the same signs, messages, tag, wait and refusal (WL-C24, WL-C25, WL-C38, DBC-01, DBC-50) | every commit |
| Wait before Save | 26 grades, Unrated and not known: none, 15 or 30 seconds; the worse of website and own rating; the window, Go back, another ISIN, a worse and a better own rating, app left, phone turned, Try again; the engine refuses without the confirmation (WL-C38, DBC-50) | every commit |
| Save, ledger, Details, Remove and Sync | the cases of `docs/planning/watchlist-*.md`: refusals in their order, a double tap, a clean-up between Fetch and Save, 0, 1, 100 and 101 cards, dismissed alerts, the last and not the last entry removed, 2 seconds of holding, no internet | every commit |
| The final Watchlist page | the cases of `docs/planning/watchlist-final-page.md`: one look and Copy for every ISIN; the share with 0, 1 and 2 brokers and never an amount, a note or liquidity; each empty box named, in the app and in the engine; months at the end of a month, on 29 February and on the last day; Undo at 4.9 seconds (WL-B3, WL-C39, WL-C40, WL-C41, WL-C43, WL-F5, WL-F6, DBC-51) | every commit |
| Trading days and liquidity | saved files and a false clock: 0, 12 and 30 stored days, half a file, a renamed column, a holiday, 403 and 429, a full phone, a clock set back, Fetch and Sync together, three ISINs, no internet; the borders 15/14 and 5/4; nothing is read before a tap (WL-C42, DBC-52, DS-04, DS-05) | every commit; the real NSE: at most one check by hand |
| Time to store a Fetch | 500 bonds on the phone: at most 300 ms at p95 (DS-12) | by hand: before each release |

These tests come with the code of FEAT-009 (countdown), FEAT-237, FEAT-240, FEAT-242, FEAT-021 and FEAT-035. "Rating messages", "What stands behind a bond" and "The cover columns" come with FEAT-240, every test of an own value with FEAT-242, "Wait before Save" with FEAT-243, "The final Watchlist page" and "Trading days and liquidity" with FEAT-244 to FEAT-250 and FEAT-007.

### 9.2 The top bar of every page (FEAT-001, added 2026-12-25)

| Test | How | When |
|---|---|---|
| Name, order, signs of sync, taps, danger | widget tests with the numbers of the spec (`glass_title_test.dart`, `app_frame_test.dart`, `app_router_test.dart`, `feat001_top_bar_rules_test.dart`) | every commit |
| Safety | the bar uses no database, file or network and never syncs without a tap | every commit |
| Processor use | the real app on the phone, one minute without a touch: at most 3 % of one core | by hand: before each release and after each change of the movement |

Test cases: TC-1 to TC-31 in `docs/specs/FEAT-001.md` §8. Retired by the Developer, 2026-12-28: the walk with TalkBack (TC-28, issue #504).

### 9.3 Storing, deleting and the safety copy (FEAT-237, added 2026-12-26)

| Test | How | When |
|---|---|---|
| Only What the Owner Keeps (DBC-32) | `test_feat237_clean_up.py`: 24 hours to the millisecond, two brokers, a fault at every delete, two writers at once, the bytes of the file, the old app's bonds and a version 2 file 10 years later | every commit |
| The database refuses | `test_p2_rules.py`, `test_feat237_evidence_table.py`: a bond in use, its company, ratings and history cannot be deleted | every commit |
| A new table that names a bond | the list of the clean-up against the links of the schema | every commit |
| The safety copy lives 30 days (DBC-49) | `test_feat237_safety_copy.py`: 29 and 30 days, unknown time, clock back, two copies, damaged database, locked file, similar names and `legacy-bonds.db` | every commit |
| The phone | an update of a real database, then the clean-up; the time to store a Fetch | by hand: at the walk of FEAT-237 |

Test cases: `docs/specs/FEAT-237.md` §8.

## 10. What runs when

| When | What | Time limit |
|---|---|---|
| every pull request | L1, L2, the fast part of L3, static checks, contract lint | 10 minutes |
| every merge to `feat` | all automated tests, 100 generated requests per operation | 15 minutes |
| once a week | dependency scan, 1,000 generated requests per operation, mutmut | 2 hours |
| before every release | everything, plus L5 on the phone, L6, exploratory sessions | no limit |

- **Regression set:** all automated tests. The whole set runs before every release.
- **A test that fails and passes on the same build** is set aside with an owner and a fix date within 10 working days. It is never deleted to get green.
- **Testing stops** when the build on `feat` is red, the check after install fails, the phone or CI is not available, or more than 3 critical faults are open. It starts again when the cause is gone.
- **Coming-soon switches** have no "on" state in version 1: tests check that they stay off and cannot be turned on. The build flag `DRIVE_BACKUP` is off until the proofs of SEC-P7 pass and is tested "off" until then; `DEBUG_TOOLS` must be off in the release build. The owner's switches (`emailAlert`, `disconnectGmail`) are tested on and off. When a switch gets a real "on", both states are tested.
- **Same result every time:** tests use a fixed clock, fixed random numbers and no network.
- **Store tracks:** not applicable; Google Play is not used in version 1 (the APK is a GitHub Release asset, installed by hand). The staging app (`.staging`) on the reference phone takes the place of the internal and closed tracks.
- **After a release:** the owner uses the new version for 7 days; the local metrics and the log are read once at the end.

## 11. Test data and environments

### 11.1 Test data

| Data | Where | Use |
|---|---|---|
| Reference data (the 17 sources) | `db/on-device`, `design/db/seed-data-plan.md` | every test with a database |
| Rows made by each test | the test itself | L1, L3 |
| Saved pages of the sources | `design/integration/fixtures/` | gateways, lookup, sync |
| The 10-year heavy set (400 bonds, 30,000 monthly payments) | measured in `design/db/physical/P8_measured_baseline.md`, made by `tools/db-physical/p8_measure.py` | database speed |
| The full data set of NFR-CAP-001 (500 bonds, 10,000 payments, 1,000 alerts, 5,000 cached facts) | `apps/backend/tests/speed_engine.py`, made new for each run (400 bonds watched, 100 bought with 100 payments each) | speed and volume (9.1, 9.16) |
| Boundary values | per field: empty, longest, Indian and other characters, zero, the highest allowed value; negative amounts must be refused (the contract bounds, `minimum: 0` in `contracts/openapi.yaml`); amounts in whole paise with at most 2 decimals (DBC-17) | L1, L3 |

All test data is made up. The owner's real data is never copied into a test (§2.3). The deployment design would allow a masked copy on the staging app with the owner's written approval (prod_copy); this plan does not use that. Using it would need a change request to §2.3 first. The data lives in git and is loaded again before every automated run.

### 11.2 Environments

| Environment | What runs there | Owner |
|---|---|---|
| Developer computer | L1, L3, L4 with the engine started locally | the Developer |
| CI (GitHub Actions, Ubuntu) | L1 to L4. Today the workflows in `.github/workflows/` run the Python tests, the layer guard, contract lint, database migration and the version and structure checks. The Flutter tests, Schemathesis, the ZAP scan and the emulator definition are **added as workflow files with the first code** (R-01), so every environment can be rebuilt from git | the Developer |
| Staging app on the reference phone | L5, L6. It is the same release-signed APK with made-up data at full volume; only the app id (`.staging`) and the label differ (deployment design, parity). **Not built yet** (HO-DEP-01) | the Developer |
| Emulators | the oldest supported Android (HO-NFR-01) | the Developer |

- The reference phone must be chosen before the first L5 run (HO-NFR-04). There is no queue: one person.
- The Google test account and the test mailbox are used only by the debug and staging builds: debug and release have separate Google sign-in clients, and staging uses its own test account (deployment design, isolation). The sign-in is done by hand on the phone; its key then stays in that build's Keystore, never in git or CI. GitHub Actions secrets hold only the release signing key (not created yet, HO-DEP-03). **Open:** the test account and test mailbox are not set up yet; they are confirmed at the first Google sign-in build, with a recorded test date before version 1 (`contracts/third_party_contract.json` 1_7 sandbox policy; TP3-P8, HO-CT-08). How the desktop sign-in client keeps its secret is still open (R-03).
- What is not available for testing is replaced: the sources by their saved pages, Gmail by a fake in CI and the test mailbox on the phone, GitHub by saved answers, the engine (for app tests) by the Dart fake built from the contract examples. The separate mock server is still open (HO-CT-16).
- The speed environment is the real reference phone, so no scaling of results is needed.

## 12. Entry, roles and faults

### 12.1 Before a feature is tested

The feature has approved requirements with numbered criteria, its screens are decided (no open point in the front-end report), and a build is installed. A feature without all three goes back; it is not "tested anyway".

### 12.2 Roles

| Role | Who |
|---|---|
| Writes tests | the builder (Claude), from the criteria |
| Runs tests | CI; on the phone, the Developer |
| Reviews high-risk tests | AGY first, Kimi last |
| Approves the release gate | the Developer, with date |

One person holds several roles; each role is named and nobody approves their own gate silently. Skills needed: pytest, Flutter tests and Schemathesis. No hiring; the builder learns what is missing.

### 12.3 Faults

| Severity | Meaning | Release | Deadline |
|---|---|---|---|
| Critical | money data wrong or lost, app unusable, data visible to others | blocks | work starts within 1 working day |
| Major | a function fails without a way around | blocks | fixed before the release |
| Minor | a function fails, a way around exists | may ship with a ticket and a date | next release |
| Cosmetic | look or wording | may ship with a ticket | when convenient |

- The severity is set when the fault is opened and not argued about at release time. The priority (P1 to P3, order of fixing) is set apart from it.
- Faults are GitHub issues with: steps, expected and actual result, build, phone, severity, priority and a picture or log line.
- A fixed fault is tested again on the build that contains the fix before it is closed.

## 13. Results and reports

| What | When | Who reads it |
|---|---|---|
| Results of every run | on every pull request | the Developer |
| Updated traceability rows (test, run, build) | when a feature is closed | the Developer, the auditors |
| Fault records | when found | the Developer |
| One-page test report: what was tested, coverage against the list, faults by severity, known gaps, signature | with every release | the Developer |

- **Status:** the results of every pull request go to the Developer at once; a short status (progress, blockers, new risks) is written into the planning pages after every closed feature and with every release.
- **Numbers kept per release:** share of passed tests, share of criteria with a passed test, open faults by severity, faults found after release, share of tests that fail now and then.
- **When a number misses the plan**, the action is written down: more tests, less scope or a later date.
- **Test code, data and this plan** are in git and tagged with the build they tested.
- **After each release:** old results are kept with the release, the phone is set back to test data, and lessons go into the next plan review.
- **Tests written by AI** (all of them, here) are marked in the commit, and each assertion is checked against its requirement by the reviewer.

## 14. Release gate

Nothing reaches the owner's phone before all of these are true:

1. 100 % of the acceptance criteria of version 1 executed, all passed.
2. All automated tests green on the release build.
3. Every database migration tested on the staging app with data.
4. 0 open critical or major faults.
5. Every quality target met, or its gap accepted by the Developer in writing.
6. 0 failures of WCAG 2.2 A or AA on the five main journeys.
7. 0 open critical or high security findings, unless a time-limited waiver with a reason and an end date exists (deployment design, security gates; `design/backend/runtime-config/runtime-detail.json` S10-L4-8.1). Every security finding has an owner and a fix deadline: critical 7 days, high 30 days, medium 90 days, low by the next release (security design, patch_sla).
8. Tests that fail now and then: not more than 2 % of all tests.
9. The way back is tested before the release: the new APK is installed as an update over the previous release on the staging app with data and the migration passes (the roll-forward path; for the first release there is no previous release, so a fresh install with made-up data and the first migration are tested, and an update over an earlier build of the same version on staging), and the local restore drill passes within 5 minutes with no data lost (deployment design, restore_drill; Drive restore waits for SEC-P7). Going back to an older APK is impossible on Android, so a bad release that has shipped is fixed by a new version (ARCH-R-09). Until the first release has run both on staging, this item is an open condition (deployment design, rollback_proven; HO-DEP-01).
10. The Developer signs the test report with the date. A release without this signature is not a release.
11. Every criterion of the deployment design's release acceptance is ticked with its evidence link in the release pull request (HO-DEP-06).

## 15. Estimates, schedule and approval

### 15.1 Effort

Testing takes about 40 % of the building time of each feature; high-risk features 60 %. The number is checked after the first three features and adjusted.

### 15.2 Schedule

| Milestone | Tests |
|---|---|
| Iteration 0 (empty app, engine start) | tool check with planted faults (§7.4), start time on the reference phone (HO-NFR-03) |
| Every feature | its criteria at L1 to L4, its pages at L2 |
| Every release candidate | L5 on the phone, exploratory sessions, the release gate |
| Version 1 | L6 owner acceptance, then the release |

### 15.3 Budget

The budget is zero: no paid service (quality design). Costs: the reference phone, if a new one is needed. Free: all test tools, GitHub Actions and Releases, the Google test account and test mailbox. No paid outside security check (Developer 2026-12-20, OQ-10; R-05, SEC-P4): our own check, the two auditors, and anyone who looks at the open source project.

### 15.4 Approval and changes

- The plan is approved by the QA lead, product owner and tech lead; here one person, the Developer (PROVISIONAL until step 6.2).
- The approved plan becomes part of the requirements baseline at the handoff (step 4.3).
- The plan is reviewed before every release, and when scope, risks or quality targets change. Expected changes: FE-S-18, the reference phone (HO-NFR-04), OD-OBS-1 and SEC-P7 (backup tests).
