# Test Plan — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.0 · **pass 1, outline**: chapters 1 to 6, locked 2026-12-18 (`docs/planning/locks/test-plan-pass1-v0.1.0.json`). Pass 2 (details) follows from chapter 7 on |
| Status | outline locked, provisional; details not written yet |
| Date | 2026-12-18 |
| Owner (QA lead) | the Developer |
| Approval | open: QA lead, product owner and tech lead are the same person; recorded PROVISIONAL, final signature at step 6.2 |
| Standard | ISO/IEC/IEEE 29119-3 test plan, 29119-2 process, ISTQB levels |

This is the one test plan of the product. There is no separate company test policy, so this plan also sets the test policy and the test strategy. The older plan in `legacy/` belongs to the retired app and is reference only.

## 1. Inputs

| Input | Where | State |
|---|---|---|
| Requirements and acceptance criteria | `docs/requirements/` PRD 1.2.1 (260 requirements, 281 criteria), core data rules DBC (48 rules, 53 criteria) | draft, audited in step 4.2 |
| Traceability | RTM 1.3.1: 308 rows, one test case each. **291 belong to version 1** (287 fully, 4 in part), 10 to a later version, 4 are on hold, 3 are replaced by newer rules | in use |
| Features | `docs/planning/feature-inventory.html` (226, and 4 proposed) | in use |
| Quality targets | `design/nfr/nfr-design.json` (34 records with check and level) | locked, provisional |
| Security requirements | `design/security/security-design.json` (SEC-01 to SEC-20), `threat-model.json`, `risks.json` | locked, provisional |
| Contract | `contracts/openapi.yaml` 0.4.1 (41 paths, 50 operations) | locked, provisional |
| Screens | `frontend/confirmed/`; open points in `docs/planning/front-end-gaps-report.html` | locked by the Developer; 25 answers open |

## 2. Context

### 2.1 In scope

| Test item | Baseline | What is tested |
|---|---|---|
| Android app (Flutter shell) | screens in `frontend/confirmed/`, map in `app-navigation.yaml` | every page, sheet and dialog of version 1, app lock, hidden amounts, offline use |
| Engine (Python, inside the app) | `design/backend/`, contract 0.4.1 | all 50 operations, business rules, jobs, errors; the two automatic-fetch operations only as "coming soon" (they answer, but nothing is fetched) |
| Database (SQLite `bonds.db`) | physical model v0.9.0, migrations in `db/changelog/` | rules, triggers, migrations, recovery after a crash |
| Outside connections | `design/integration/` (11 bond sources, Gmail, GitHub releases) | reading saved sample pages, timeouts, failures, blocked sources |
| Release package (APK) | `design/deployment/` | fresh install, update over an older version, signature, permissions |

### 2.2 Out of scope, with reason

| Not tested | Why |
|---|---|
| Web app, iOS, tablets, foldables | not part of version 1 (phone only) |
| Google Play tracks and store checks | the app is installed directly, not through Play |
| Later versions: WL-B1, WL-B2 (rating card), WL-C9 (default history), WL-D6, WL-D7 (broker comparison), WL-D8 (NSDL list), WL-E2, WL-E3 (link to goal), ST-X7 (text size option), ST-X8 (themes), phone notifications (OD-AR-1) | not in version 1. **WL-E2 and WL-E3 move into scope if the Developer says yes to FE-S-18** |
| Later parts of WL-C13, WL-C14, DBC-04, DBC-07 (broker names to tap, source note, editable limit, limit exception) | only their version 1 part is tested |
| On hold: DBC-H1 to DBC-H4 (with real automatic fetch) | no design yet |
| Replaced: WL-C4, WL-X7, ST-X5 | the newer rules DBC-01 and DBC-11 are tested instead |
| Google Drive backup and restore | part of version 1, but its encryption is not designed yet (SEC-P7); its tests are added before it ships |
| Other languages and right-to-left text | English (India) only |
| Sessions with several users | one owner, one phone |
| Files in `legacy/` | reference only |

### 2.3 Assumptions and constraints

- One developer. Builder, tester and approver are the same person; the auditors AGY and OpenCode check the high-risk results independently.
- One reference phone, a mid-range Android phone. The model is not chosen yet (HO-NFR-04). Without it, no speed target can be proven.
- No test calls a live website. Saved sample pages stand in for the sources; Gmail uses a test mailbox.
- The owner's real data is never copied into a test.
- The release version cannot be read over USB. Which build is measured is open (OD-OBS-1).
- No test budget except the phone; tools are free.

### 2.4 Who is told what

| Who | What | When |
|---|---|---|
| Developer | result of every automated run | on every pull request |
| Developer | one-page test report | before every release |
| AGY, OpenCode | results of high-risk areas | before every release that changes them |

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
| Interaction capability | NFR-UX, AF-A9, AF-A12, AF-A13 | accessibility, owner walk-through | L2, L5, L6 |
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
| TR-08 | A missed payment or a lower rating is not shown | 2 | 4 | 8 medium | DBC-29, DBC-30, ARCH-R-10 | alerts, status |
| TR-09 | Another app or a web page on the phone uses the engine | 1 | 4 | 4 low, **treated as medium** | T-02, T-03, HO-SEC-01, SEC-15 | engine access |
| TR-10 | Pages become slow with 500 bonds and 10,000 payments | 2 | 3 | 6 low | NFR-CAP-001, NFR-CAP-003 | lists, totals |
| TR-11 | The app cannot be used with a screen reader or with large text | 3 | 3 | 9 medium | AF-A12, AF-A13 | all pages |
| TR-12 | A package from outside brings harmful code | 3 | 4 | 12 medium | ARCH-R-03, SEC-07 | build |
| TR-13 | The app lock can be passed, or the owner is locked out | 2 | 4 | 8 medium | SEC-02, T-01 | app lock, return to the app |
| TR-14 | The Google connection leaks its key, or stays broken without notice | 2 | 4 | 8 medium | SEC-11, SEC-14, SEC-15, HO-SEC-02 | email alerts, feedback, connect and disconnect |
| TR-15 | The phone is lost and no second copy exists | 2 | 5 | 10 medium | ARCH-R-01, SEC-P7 | backup: cannot be tested before it is designed; open until then |

TR-02 and TR-03 are treated as high although their score is lower: their result cannot be undone. Where a risk also stands in `design/architecture/risk-register.json`, the score is the same; a different score is explained in the row.

### 4.3 Project risks (what may stop testing)

| ID | Risk | L | I | Score | What is done |
|---|---|---|---|---|---|
| TP-01 | One person builds, tests and approves (ARCH-R-08) | 2 | 4 | 8 medium, **treated as high** | AGY and OpenCode check high-risk results; the Developer signs |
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
| L5 Device | whole app on the phone: main journeys, speed, update, crash, accessibility | integration_test; a written hand check where no tool can do it (TalkBack, 200 % text, update of the installed app, reading the log) | acceptance criteria, quality targets | criteria and numbers of the targets |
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

Understand the context (2) → find and score the risks (4) → choose how deep to test (4.4) → choose levels and tools (5) → staffing and schedule (pass 2) → write the plan → check by AGY and OpenCode → approval by the Developer → publish on `feat`.

Pass 2 adds: coverage targets, test types, data, environments, defects, reports, release gate, estimates and schedule.
