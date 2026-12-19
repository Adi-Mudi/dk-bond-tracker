# Interface requirements — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.0-dev.1+inventory-and-classification · 2026-12-19 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer (owns every interface on our side); written by Claude |
| Sources | `design/architecture/architecture-design.json` › context (actors, external systems, data flows, classes) · `design/integration/catalog.json` (IF-EXT seams) · `contracts/openapi.yaml` and `contracts/third_party_contract.json` · `design/security/security-design.json` (data classes) · locked front-end boards `frontend/confirmed/` |
| Check | `python3 -B docs/reviews/requirements/check_interface_requirements.py` (runs before every merge) |

This document names every boundary the app crosses, once, with its direction, criticality, data class and status, and says where its detail is designed. It states **what** crosses; timeouts, retries, fixtures and wire formats live in the designs it points to (§7).

## 1. Entry: inputs in hand

- **Problem and feature list:** `docs/planning/problem.md`, `docs/planning/feature-inventory.csv` (235 features).
- **Outside parties, each with an owner:** the owner (the only user, the Developer), the Developer as builder, 11 public bond data sources (NSDL, CDSL, BSE, NSE, CRISIL, ICRA, CARE, Acuite, India Ratings, RBI, SEBI — each site's publishing body, public terms, no support contact), Google LLC (OAuth sign-in, Gmail API, Drive), GitHub, Inc. (Releases), the phone's Android OS (Google / AOSP and the phone maker). Source: architecture context, actors and externals.
- **Data classes:** public · internal · confidential · restricted (security design, data_transport_2026_12.classification; per column in `design/db/governance/classification.csv`; per field as x-data-class in the contract). Personal data: the optional e-mail address and feedback text (confidential); Google tokens and the app-lock secret (restricted, Keystore only); the owner's records (internal); market facts (public).

## 2. Order of work

Context diagram → interface inventory → classification by type → requirements per interface → verification → approval. Pass 1 (this outline: §1–§7) is locked before the detail per interface is written.

## 3. Context diagram

Every arrow carries its interface ID; every ID is one row of §4.

```mermaid
flowchart LR
  OWNER([Owner — the only user])
  DEV([Developer])
  AT([Assistive technology: TalkBack, switch access])
  subgraph PHONE[The owner's Android phone]
    APP[DK Bond Tracker app: Flutter shell + embedded engine]
    OS[Android OS: Keystore, biometric prompt, Custom Tabs, exit info]
  end
  SRC[(11 public bond data sources)]
  GOOGLE[(Google: OAuth sign-in, Gmail API)]
  DRIVE[(Google Drive appDataFolder)]
  GITHUB[(GitHub Releases)]
  MAIL[(Mailboxes: the owner's own, the developer's for feedback)]
  OWNER -- IR-001 screens and touch --> APP
  APP -- IR-002 shell to engine, loopback contract --> APP
  APP -- IR-003 bond fact lookups and sync --> SRC
  APP -- IR-004 sign-in and Gmail send --> GOOGLE
  GOOGLE -- IR-005 alert copy to the owner, feedback to the developer --> MAIL
  APP -- IR-006 encrypted backup, held --> DRIVE
  APP -- IR-007 daily update check --> GITHUB
  APP -- IR-008 platform services --> OS
  APP -- IR-009 biometric app lock --> OS
  APP -- IR-010 log pull over USB --> DEV
  AT -- IR-011 names, roles, states --> APP
```

## 4. Interface inventory

| ID | Name | Type | Direction | Counterpart and contact | Our owner | Criticality (journey that stops) | Highest data class (fields) | Status | Detail designed in | Design ID |
|---|---|---|---|---|---|---|---|---|---|---|
| IR-001 | Owner ↔ app screens | user interface | both | the owner (the only user; the Developer in the owner role) | the Developer | must-work (every journey) | confidential (the e-mail address typed in Settings); otherwise internal records and public market facts | agreed — locked boards | Design · Front End: `frontend/confirmed/`, `design/frontend/` | — |
| IR-002 | App shell ↔ engine | internal API | both | the engine (same app, same build) | the Developer | must-work (every journey) | confidential (prefs.emailAddress, feedback text); restricted values never cross (they stay in the Keystore) | agreed — contract 0.4.3, 50 operations | Design · Contract: `contracts/openapi.yaml` | — |
| IR-003 | Engine → public bond data sources | third-party API (collection) | out request, in response | 11 publishing bodies; public terms only, no support contact | the Developer | nice-to-have (Fetch one ISIN and Sync degrade to last known facts; a new ISIN cannot be identified without NSDL / CDSL) | public (ISIN out; public bond facts in) | agreed — designed | Design · Integration: `design/integration/`, `contracts/third_party_contract.json` | IF-EXT-001 |
| IR-004 | Engine ↔ Google sign-in and Gmail API | third-party API + inbound callback | both | Google LLC; Google APIs Terms; public support and status pages | the Developer | nice-to-have (e-mail alert copy and feedback send wait in the outbox) | restricted (OAuth tokens, PKCE verifier — Keystore only); confidential (e-mail address, alert and feedback text) | agreed — designed | Design · Integration; `design/backend/auth/` | IF-EXT-004 |
| IR-005 | E-mail from the owner's Gmail | communication channel | out | the owner's own mailbox (alert copies) and the developer mailbox (feedback); always sent from the owner's own Gmail | the Developer | nice-to-have (alerts still show in the app) | confidential (alert title and text, feedback text) | agreed — designed | Design · Integration (Gmail guards) | IF-EXT-004 |
| IR-006 | Engine ↔ Google Drive backup | third-party file transfer | both | Google LLC; the owner's own Drive (appDataFolder) | the Developer | must-work once released (restore on a new phone); held | restricted (the drive.appdata grant) + confidential (email_address and feedback_outbox rows, encrypted inside the backup) + internal (the encrypted bonds.db ledger) | planned — held behind SEC-P7 (no engine operation) | Design · Integration; `design/security/crypto-policy.json` | IF-EXT-002 |
| IR-007 | Engine → GitHub Releases | third-party API | out request, in response | GitHub, Inc.; GitHub Terms; support via GitHub | the Developer | nice-to-have (the update check only informs; it retries the next day) | public (version strings) | agreed — designed | Design · Integration; `design/deployment/` | IF-EXT-003 |
| IR-008 | App ↔ Android platform services | platform services | both | Android OS (Google / AOSP and the phone maker) | the Developer | must-work (Keystore for the app lock and tokens); Custom Tabs nice-to-have (only for Google sign-in) | restricted (Keystore key use) | agreed — designed | Design · Architecture (containers), Design · Security | — |
| IR-009 | App ↔ biometric sensor | device hardware | both | Android BiometricPrompt and the device credential | the Developer | must-work (the app lock); falls back to the device credential | internal (success or failure only; no biometric data reaches the app) | agreed — designed | Design · Security (identity and access) | — |
| IR-010 | Phone → Developer: log pull over USB | operations interface | out (the Developer pulls the files with adb) | the Developer with the phone on USB | the Developer | nice-to-have (diagnosis only) | confidential (an incident copy of bonds.db carries app_settings.email_address and feedback_outbox); the logs themselves are internal, no personal data (never_logged) | agreed — designed | Design · Observability (`observability/`), runtime health in `design/backend/runtime/` | — |
| IR-011 | Assistive technology ↔ app | assistive technology | both | TalkBack, switch access, hardware keyboard (Android) | the Developer | must-work (WCAG 2.2 AA target) | internal (what the screen shows) | agreed — designed | Design · Front End; NFR-UX-006 | — |

Not boundaries (inside the app, no row): the scheduled jobs (they run inside the engine), the database file and the log folder (inside the app sandbox, reached only through the engine).

## 5. N² matrix

Each cell names what flows from the row system to the column system; "—" = nothing.

| From \ To | Owner | Assistive technology | App (shell + engine) | Android OS | Public sources | Google | GitHub | Developer |
|---|---|---|---|---|---|---|---|---|
| **Owner** | — | gestures through TalkBack / switch access | IR-001 touch: holdings, payments, goals, settings | — | — | — | APK download from the release page (sideload) | — |
| **Assistive technology** | spoken names, roles, states | — | IR-011 actions on controls | — | — | — | — | — |
| **App** | IR-001 screens, in-app alerts | IR-011 name, role, state of every control | IR-002 contract calls (incl. the health check) | IR-008 Keystore, Custom Tabs, exit info; IR-009 biometric prompt | IR-003 GET requests (ISIN, no personal data) | IR-004 OAuth, Gmail send; IR-006 backup (held) | IR-007 latest-release request | IR-010 log files over USB |
| **Android OS** | — | — | IR-008 key results, exit reasons; IR-009 success / failure | — | — | — | — | — |
| **Public sources** | — | — | IR-003 public bond facts | — | — | — | — | — |
| **Google** | IR-005 alert copies in the owner's mailbox | — | IR-004 tokens, send results; IR-006 backup file (held) | — | — | — | — | IR-005 feedback mail in the developer mailbox |
| **GitHub** | release page and APK | — | IR-007 latest version | — | — | — | — | — |
| **Developer** | — | — | — | — | — | — | releases (CI) | — |

## 6. Classification by type (one home each)

| Type | Interfaces | What the requirement states here | Detail designed in |
|---|---|---|---|
| User interface | IR-001 | what the owner sees and does (screens, states) | Design · Front End (locked boards) |
| Internal API | IR-002 | which operations exist (50, contract 0.4.3) | Design · Contract (`contracts/openapi.yaml`) |
| Third-party APIs | IR-003, IR-004, IR-006, IR-007 | purpose, criticality, data crossing | Design · Integration (`design/integration/`) |
| Async (webhooks, queues, events) | IR-004 (the OAuth redirect arrives at the engine's loopback callback) | direction, payload class, trigger | Design · Integration; no queues or outbound events exist (the alert feed and the outbox are inside the engine) |
| File and data imports | IR-003 (collection of public pages) | format, validation, volume | Design · Integration + Database; there is no file or CSV import (nothing is imported, and nothing is ever exported or shared — FE-S-06) |
| Device hardware | IR-009 | purpose, permission, behaviour when denied: USE_BIOMETRIC (no runtime prompt); no biometric → the device credential | Design · Security |
| Platform services | IR-008 | purpose and fallback: no Keystore → the app does not open its secrets (the app lock asks the device credential); no Custom Tabs → Google sign-in cannot start (Google is optional); no push, no share, no store services (sideloaded); pop-up notifications are COMING SOON (OD-AR-1) | Design · Architecture, Security |
| Communication channels | IR-005 | trigger (an alert raised while e-mail alerts are on → the owner's mailbox; a feedback send → the developer mailbox), content class (confidential), sender (the owner's own Gmail), opt-out (Settings › e-mail alert off, or disconnect Gmail); no SMS, no push | Design · Integration |
| Operations interfaces | IR-010 | who (the Developer) and from where (the phone on USB, a debuggable build); the engine's health endpoint is not an operations door: it is one of the IR-002 operations and answers only the shell on loopback with the per-start nonce | Design · Observability, runtime |
| Assistive technology | IR-011 | every control exposes name, role and state (NFR-UX-006); 200 % text (NFR-UX-003) | Design · Front End |

## 7. One home and what is written where

- Each interface is identified once, in §4, with its direction and criticality. Must-work interfaces get the deeper retry and alert design; nice-to-have ones degrade (integration design tiers).
- This document and the feature specs state the data, direction and failure expectation. Timeouts, retries, breakers, fixtures and wire formats are designed in the homes named in §6 and are not repeated here.

## 8. Difference from the checklist

- IDs: interfaces here use IR-NNN as the checklist asks. The integration design keeps its own seam IDs (IF-EXT-001…004), shown in the Design ID column; one IR row can carry one IF-EXT seam (IR-004 and IR-005 share IF-EXT-004, the Google seam, because the e-mail channel is its own requirement). No ID is ever reused.
