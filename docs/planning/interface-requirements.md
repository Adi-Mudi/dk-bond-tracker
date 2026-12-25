# Interface requirements — DK Bond Tracker

| | |
|---|---|
| Version | 0.3.0-dev.2+network-state-permission · 2026-12-20 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer (owns every interface on our side); written by Claude |
| Sources | `design/architecture/architecture-design.json` › context (actors, external systems, data flows, classes) · `design/integration/catalog.json` (IF-EXT seams) · `contracts/openapi.yaml` and `contracts/third_party_contract.json` · `design/security/security-design.json` (data classes) · locked front-end boards `design/frontend/stitch/confirmed/` |
| Check | `python3 -B docs/reviews/requirements/check_interface_requirements.py` (runs before every merge) |

This document names every boundary the app crosses, once, with its direction, criticality, data class and status, and says where its detail is designed. It states **what** crosses; timeouts, retries, fixtures and wire formats live in the designs it points to (§7).

## 1. Entry: inputs in hand

- **Problem and feature list:** `docs/planning/problem.md`, `docs/planning/feature-inventory.csv` (235 features).
- **Outside parties, each with an owner:** the owner (the only user, the Developer), the Developer as builder, 17 public bond data sources (NSDL India Bond Info, Bond Central, India Bonds, NSDL, CDSL, BSE, NSE, CRISIL, ICRA, CARE, Acuite, India Ratings, Grip, EZBond, GoldenPi, RBI, SEBI — each site's publishing body, public terms, no support contact), Google LLC (OAuth sign-in, Gmail API, Drive), GitHub, Inc. (Releases), the phone's Android OS (Google / AOSP and the phone maker). Source: architecture context, actors and externals.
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
  APP -- IR-006 encrypted backup --> DRIVE
  APP -- IR-007 daily update check --> GITHUB
  APP -- IR-008 platform services --> OS
  APP -- IR-009 biometric app lock --> OS
  APP -- IR-010 log pull over USB --> DEV
  AT -- IR-011 names, roles, states --> APP
```

## 4. Interface inventory

| ID | Name | Type | Direction | Counterpart and contact | Our owner | Criticality (journey that stops) | Highest data class (fields) | Status | Detail designed in | Design ID |
|---|---|---|---|---|---|---|---|---|---|---|
| IR-001 | Owner ↔ app screens | user interface | both | the owner (the only user; the Developer in the owner role) | the Developer | must-work (every journey) | confidential (the e-mail address typed in Settings); otherwise internal records and public market facts | agreed — locked boards | Design · Front End: `design/frontend/stitch/confirmed/`, `design/frontend/` | — |
| IR-002 | App shell ↔ engine | internal API | both | the engine (same app, same build) | the Developer | must-work (every journey) | confidential (prefs.emailAddress, feedback text); restricted values never cross (they stay in the Keystore) | agreed — contract 0.4.3, 58 operations | Design · Contract: `contracts/openapi.yaml` | — |
| IR-003 | Engine → public bond data sources | third-party API (collection) | out request, in response | 11 publishing bodies; public terms only, no support contact | the Developer | nice-to-have (Fetch one ISIN and Sync degrade to last known facts; a new ISIN cannot be identified without NSDL / CDSL) | public (ISIN out; public bond facts in) | agreed — designed | Design · Integration: `design/integration/`, `contracts/third_party_contract.json` | IF-EXT-001 |
| IR-004 | Engine ↔ Google sign-in and Gmail API | third-party API + inbound callback | both | Google LLC; Google APIs Terms; public support and status pages | the Developer | nice-to-have (e-mail alert copy and feedback send wait in the outbox) | restricted (OAuth tokens, PKCE verifier — Keystore only); confidential (e-mail address, alert and feedback text) | agreed — designed | Design · Integration; `design/backend/auth-security/` | IF-EXT-004 |
| IR-005 | E-mail from the owner's Gmail | communication channel | out | the owner's own mailbox (alert copies) and the developer mailbox (feedback); always sent from the owner's own Gmail | the Developer | nice-to-have (alerts still show in the app) | confidential (alert title and text, feedback text) | agreed — designed | Design · Integration (Gmail guards) | IF-EXT-004 |
| IR-006 | Engine ↔ Google Drive backup | third-party file transfer | both | Google LLC; the owner's own Drive (appDataFolder) | the Developer | must-work once released (restore on a new phone); switched off until its proofs pass | restricted (the drive.appdata grant) + confidential (email_address and feedback_outbox rows, encrypted inside the backup) + internal (the encrypted bonds.db ledger) | planned — operations in contract 0.5.0 (CR-API-13), switched off until the proofs of SEC-P7 pass | Design · Integration; `design/security/crypto-policy.json` | IF-EXT-002 |
| IR-007 | Engine → GitHub Releases | third-party API | out request, in response | GitHub, Inc.; GitHub Terms; support via GitHub | the Developer | nice-to-have (the update check only informs; it retries the next day) | public (version strings) | agreed — designed | Design · Integration; `design/deployment/` | IF-EXT-003 |
| IR-008 | App ↔ Android platform services | platform services | both | Android OS (Google / AOSP and the phone maker) | the Developer | must-work (Keystore for the app lock and tokens); Custom Tabs nice-to-have (only for Google sign-in) | restricted (Keystore key use) | agreed — designed | Design · Architecture (containers), Design · Security | — |
| IR-009 | App ↔ biometric sensor | device hardware | both | Android BiometricPrompt and the device credential | the Developer | must-work (the app lock); falls back to the device credential | internal (success or failure only; no biometric data reaches the app) | agreed — designed | Design · Security (identity and access) | — |
| IR-010 | Phone → Developer: log pull over USB | operations interface | out (the Developer pulls the files with adb) | the Developer with the phone on USB | the Developer | nice-to-have (diagnosis only) | confidential (an incident copy of bonds.db carries app_settings.email_address and feedback_outbox); the logs themselves are internal, no personal data (never_logged) | agreed — designed | Design · Observability (`observability/`), runtime health in `design/backend/runtime-config/` | — |
| IR-011 | Assistive technology ↔ app | assistive technology | both | TalkBack, switch access, hardware keyboard (Android) | the Developer | must-work (WCAG 2.2 AA target) | internal (what the screen shows) | agreed — designed | Design · Front End; NFR-UX-006 | — |

Not boundaries (inside the app, no row): the scheduled jobs (they run inside the engine), the database file and the log folder (inside the app sandbox, reached only through the engine).

## 5. N² matrix

Each cell names what flows from the row system to the column system; "—" = nothing.

| From \ To | Owner | Assistive technology | App (shell + engine) | Android OS | Public sources | Google | GitHub | Developer |
|---|---|---|---|---|---|---|---|---|
| **Owner** | — | gestures through TalkBack / switch access | IR-001 touch: holdings, payments, goals, settings | — | — | — | APK download from the release page (sideload) | — |
| **Assistive technology** | spoken names, roles, states | — | IR-011 actions on controls | — | — | — | — | — |
| **App** | IR-001 screens, in-app alerts | IR-011 name, role, state of every control | IR-002 contract calls (incl. the health check) | IR-008 Keystore, Custom Tabs, exit info; IR-009 biometric prompt | IR-003 GET requests (ISIN, no personal data) | IR-004 OAuth, Gmail send; IR-006 backup (off until its proofs pass) | IR-007 latest-release request | IR-010 log files over USB |
| **Android OS** | — | — | IR-008 key results, exit reasons; IR-009 success / failure | — | — | — | — | — |
| **Public sources** | — | — | IR-003 public bond facts | — | — | — | — | — |
| **Google** | IR-005 alert copies in the owner's mailbox | — | IR-004 tokens, send results; IR-006 backup files (off until its proofs pass) | — | — | — | — | IR-005 feedback mail in the developer mailbox |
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

<!-- generated:counterparts:begin -->
## 9. Counterpart facts per interface

GENERATED by `docs/reviews/requirements/gen_interface_sections.py` from `contracts/third_party_contract.json`, the integration design and the architecture context. Change the source, never this block. These are facts about the counterparts and quoted design context (fallbacks, breakers, quotas); the requirements themselves are §10 and §12.

- **Sandbox and test accounts (all external interfaces):** Sandbox before production (L2 2.2): FEEDS — 28 offline fixtures probed 2026-11-25/26 serve as sandbox (no live calls in unit/CI, TPL.5). GitHub — public API is its own sandbox. OAuth / Gmail API (Gmail, Drive) — sandbox test credentials required BEFORE production keys; TEST DATE: PENDING (recorded as TP3-P6; must be recorded before GA). The Drive wrapper is built with the backup feature (TP3-P1; design/security/backup-encryption.md).
- **Cost (all external interfaces):** No vendor costs money (monthly cost cap = 0). Quotas: per-source token bucket from data_source.minute_request_limit; Gmail daily send quota far above use, with a local warning above 50 sends a day (integration-detail S8-L6-14.6).
- **Data location:** all owner data lives on the owner's phone in India; Gmail mail is stored by Google in the owner's own account (Google's regions); public-source requests carry no personal data; GitHub holds only the public release.
- **Vendor errors:** Vendor failures become our typed errors and the shared RFC 9457 Problem: 502 fetchFailed / UpstreamFailed with last-known data retained (openapi components.responses.UpstreamFailed); raw vendor text never reaches the user (integration-detail S8-L2-3.11 classification).
- **Unknown outcome of a write:** Only Gmail send writes. A timeout on it is an unknown outcome: alert e-mail copies have no sent marker yet and are never retried (at-most-once until DB-HO-02 adds alert.emailed_at); feedback attempts are committed before the send and a retry after an unknown outcome is accepted within the CX-S4-4 duplicate window (the developer may get the same feedback twice, never lose it).
- **Volume:** 1 person, 1 phone; ≈ 300 engine requests a day (observability/telemetry-plan.json volume_estimate); peak ≈ 10 requests / s for under 1 s when a screen opens, average < 1 request / min, concurrency 1 (design/backend/inputs/inputs.json capacity)
- **Terms of use:** recorded so far: CDSL robots.txt allows (vendor row version_pin); retirement trigger "terms forbid automated access" (outline S8-L1-1.11); public facts are used for the owner's own records only, not redistributed, with the source shown on every fact (DS-06 provenance). Not yet recorded for the other 10 sources: allowed use, caching and attribution from each site's terms / robots.txt — HO-INT-03. Open: HO-INT-03 — Record for each of the 17 sources: allowed use, caching and attribution from its terms of use and robots.txt (CDSL already recorded); a source whose terms forbid automated access is retired (outline S8-L1-1.11). Also read each source's machine-readable text-and-data-mining opt-out (EU DSM Art. 4) and record it. (open)

### IR-003

| Fact | NSDL | CDSL | BSE | NSE | CRISIL | ICRA | CARE | Acuite | India Ratings | RBI | SEBI |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Operations used | https://nsdl.com/web/api/v1/participant/search?search_type=DetailedSearch&name=&isin={isin}&page=1&per_page=100 (GET, json) | https://www.cdslindia.com/investors/popup-isin.aspx?isin_code={isin} (GET, html); https://www.cdslindia.com/CorporateBond/CorpBondDatabase.aspx?ISIN={isin} (GET, html) | https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w?Group=&Scripcode=&industry=&segment=Debentures and Bonds&status=Active (GET, json) | https://www.nseindia.in/api/daily-reports?key=WDM (GET, json); https://nsearchives.nseindia.in/{file_path} (GET, file) | https://www.crisilratings.com/bin/crisil/listing/rating_sme_listing_service.json?cmd=RR&start=0&limit=100&filters={filters} (GET, json); https://www.crisilratings.com/mnt/winshare/Ratings/RatingList/RatingDocs/{file} (GET, html) | https://www.icra.in/Rating/GetRatingCompanys?Term={company} (GET, json); https://www.icra.in/Rating/RatingDetails?CompanyId={id}&CompanyName={company} (GET, html) | https://www.careratings.com/api/content/rating-list?search={company}&page=1&limit=50 (GET, json) | https://connect.acuite.in/company-search?query={company} (GET, json); https://connect.acuite.in/latest-intrument?company_code={code}&rcm_master_id= (GET, html) | https://www.indiaratings.co.in/home/GetSearch?searchKey={company} (GET, json); https://www.indiaratings.co.in/home/GetIssuerPressReleases?issuerId={issuer} (GET, json); https://www.indiaratings.co.in/pressReleases/GetPressreleaseData?pressReleaseId={release} (GET, json) | https://rbi.org.in/pressreleases_rss.xml (GET, xml); https://rbi.org.in/notifications_rss.xml (GET, xml) | https://www.sebi.gov.in/sebirss.xml (GET, xml) |
| Authentication | None — public GET + browser User-Agent (SEC-05/transport) | None — public GET + User-Agent | None — public GET + User-Agent | None — public GET + User-Agent | None — public GET + User-Agent | None — public GET + User-Agent | None — public GET + User-Agent (live-verified CARE form params) | None — public GET + User-Agent | None — public GET + User-Agent | None — public RSS GET + User-Agent | None — public RSS GET + User-Agent |
| Pinned version | Unversioned pages -> saved answers in apps/backend/tests/fixtures/nsdl/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=nsdl) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/cdsl/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=cdsl) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/bse/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=bse) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/nse/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=nse) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/crisil/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=crisil) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/icra/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=icra) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/care/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=care) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/acuite/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=acuite) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/indiaratings/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=indiaratings) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/rbi/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=rbi) | Unversioned pages -> saved answers in apps/backend/tests/fixtures/sebi/ pin the layout; upgrade owner PM; re-verify on layout_changed (make source-check SOURCE=sebi) |
| Data sent | ISIN query parameter + standard User-Agent. Nothing else leaves the system (SEC-05: ISIN query only). | ISIN/lookup params + User-Agent only. | None (bulk catalog GET) or notice list GET; User-Agent only. | None (report listing + CSV GET); User-Agent only. | ISIN/issuer query params + User-Agent only. | Company/ISIN query + User-Agent; PDF iframe never fetched. | ISIN/company query form params + User-Agent. | Company page GET + User-Agent only. | Search/issuer query + User-Agent only. | None (GET feed); User-Agent only. Informational — no user data. | None (GET feed); User-Agent only. |
| Criticality | critical (Tier 2, core identity / update integrity) | critical (Tier 2, core identity / update integrity) | not critical (Tier 3) | not critical (Tier 3) | not critical (Tier 3) | not critical (Tier 3) | not critical (Tier 3) | not critical (Tier 3) | not critical (Tier 3) | not critical (Tier 3) | not critical (Tier 3) |
| Fallback | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host | degrade: last-known data kept, the other sources still merge, 502 fetchFailed with Retry in the app; breaker per host |
| Legal basis | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data | no personal data sent (public ISIN / issuer query + browser headers only); no DPA needed; no storage at the vendor; no cross-border transfer of personal data |
| Availability, status page, support | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) | no SLA, no status page, no support desk for API users; contact = the site's published contact / grievance page, used only for persistent blocking; escalation: Developer; mitigation = 17 merged sources + last-known data (integration-outline S8-L1-1.3, 1.4) |
| Quota and cost | cost 0; no published limit — our own limit 30 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 20 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 30 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 30 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 30 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 30 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 30 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 30 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 30 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 10 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host | cost 0; no published limit — our own limit 10 calls per minute (source.json requests_per_minute, DS-05) and one call in flight per host |
| Docs | https://nsdl.com — live-verified 2026-12-23 | https://www.cdslindia.com — live-verified 2026-12-23 | https://api.bseindia.com — live-verified 2026-12-23 | https://nsearchives.nseindia.in — live-verified 2026-12-23 | https://www.crisilratings.com — live-verified 2026-12-23 | https://www.icra.in — live-verified 2026-12-23 | https://www.careratings.com — live-verified 2026-12-23 | https://connect.acuite.in — live-verified 2026-12-23 | https://www.indiaratings.co.in — live-verified 2026-12-23 | https://rbi.org.in — live-verified 2026-12-23 | https://www.sebi.gov.in — live-verified 2026-12-23 |
| Supplier assessment | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) | not applicable — receives no data beyond a public query and browser headers (integration-outline S8-L1-1.8) |
| Exit plan | Local CC0 snapshot seed (india_isin-data 46,715 rows) + last-known bond_master cache; swap to alternate ISIN dataset if endpoint dies. | NSDL-primary + snapshot seed remains; CDSL channel can be disabled without data loss. | Snapshot seed covers ISIN facts; BSE notices feed optional-drop. | Optional feed — drop without loss; snapshot + NSDL/BSE remain. | Cross-agency fallback (ICRA/CARE/Acuite/India Ratings) + last-known cache; advisory downgrades still fire from cache. | Cross-agency fallback + last-known cache. | Cross-agency fallback + last-known cache. | Cross-agency fallback + last-known cache. | Cross-agency fallback + last-known cache. | Drop-able without product loss (advisory context only). | Drop-able without product loss. |

### IR-004

| Fact | Google Sign-In / Gmail API |
|---|---|
| Operations used | https://oauth2.googleapis.com/token (POST: code exchange, refresh); https://oauth2.googleapis.com/revoke (POST); https://gmail.googleapis.com/gmail/v1/users/me/messages/send (POST); consent page accounts.google.com/o/oauth2/v2/auth opens in the phone browser, never called by the engine |
| Authentication | OAuth2 PKCE (access <=60min, rotating refresh, Keystore — SEC-15); Gmail API send with the same OAuth grant (send-only scope); no SMTP and no bundled mail secret (ADR-BE-0007, D6-2) |
| Pinned version | OAuth2 standard (no API version); Gmail API v1; owner Developer |
| Data sent | OAuth code/state/PKCE verifier; email subject/body through the Gmail API (feedback/alert text); user email address. |
| Criticality | critical (Tier 1, confidential data) |
| Fallback | degrade + queue: alert e-mail copies skipped (the alert stays in the app), feedback waits in the outbox and is retried, connect / test e-mail answer 502; breaker per host |
| Legal basis | the owner's own Google account under the owner's Google terms (user-consented OAuth, user-owned — Security Plan processors_art28); not an Art. 28 contract of ours, so no DPA; Google stores sent mail in the owner's mailbox per its own regions; feedback mail reaches the developer, who is then controller of that message (OI-S6-01, ROPA) |
| Availability, status page, support | no SLA for consumer Gmail / Drive APIs; status https://www.google.com/appsstatus/dashboard/; support = Google Cloud console support for the OAuth client owner; escalation: Developer (on-call) → Google support case |
| Quota and cost | cost 0; Gmail API per-user quota units and the account's daily sending limit (far above use); local warning above 50 sends a day |
| Docs | https://developers.google.com/identity + https://developers.google.com/gmail/api — code-path verified; first pinned 2026-12-03 (contract creation) |
| Supplier assessment | Google: ISO/IEC 27001 certificate + SOC 2 Type II report (Google Cloud compliance reports manager); review at the first release of each year — first review due at the first release (TP3-P9), next review one year later |
| Exit plan | Disconnect flow (revoke + Keystore wipe, SEC-15); product works fully with email OFF (default). |

### IR-005

| Fact | Google Sign-In / Gmail API |
|---|---|
| Operations used | https://oauth2.googleapis.com/token (POST: code exchange, refresh); https://oauth2.googleapis.com/revoke (POST); https://gmail.googleapis.com/gmail/v1/users/me/messages/send (POST); consent page accounts.google.com/o/oauth2/v2/auth opens in the phone browser, never called by the engine |
| Authentication | OAuth2 PKCE (access <=60min, rotating refresh, Keystore — SEC-15); Gmail API send with the same OAuth grant (send-only scope); no SMTP and no bundled mail secret (ADR-BE-0007, D6-2) |
| Pinned version | OAuth2 standard (no API version); Gmail API v1; owner Developer |
| Data sent | OAuth code/state/PKCE verifier; email subject/body through the Gmail API (feedback/alert text); user email address. |
| Criticality | critical (Tier 1, confidential data) |
| Fallback | degrade + queue: alert e-mail copies skipped (the alert stays in the app), feedback waits in the outbox and is retried, connect / test e-mail answer 502; breaker per host |
| Legal basis | the owner's own Google account under the owner's Google terms (user-consented OAuth, user-owned — Security Plan processors_art28); not an Art. 28 contract of ours, so no DPA; Google stores sent mail in the owner's mailbox per its own regions; feedback mail reaches the developer, who is then controller of that message (OI-S6-01, ROPA) |
| Availability, status page, support | no SLA for consumer Gmail / Drive APIs; status https://www.google.com/appsstatus/dashboard/; support = Google Cloud console support for the OAuth client owner; escalation: Developer (on-call) → Google support case |
| Quota and cost | cost 0; Gmail API per-user quota units and the account's daily sending limit (far above use); local warning above 50 sends a day |
| Docs | https://developers.google.com/identity + https://developers.google.com/gmail/api — code-path verified; first pinned 2026-12-03 (contract creation) |
| Supplier assessment | Google: ISO/IEC 27001 certificate + SOC 2 Type II report (Google Cloud compliance reports manager); review at the first release of each year — first review due at the first release (TP3-P9), next review one year later |
| Exit plan | Disconnect flow (revoke + Keystore wipe, SEC-15); product works fully with email OFF (default). |

### IR-006

| Fact | Google Drive (appDataFolder) |
|---|---|
| Operations used | startDriveConnect, disconnectDrive, listBackups, createBackup, restoreBackup, setExtraLock, removeExtraLock, checkExtraLock (contract 0.5.0, CR-API-13) |
| Authentication | OAuth2 + PKCE + rotating refresh; scopes = app-data only (SEC-15) |
| Pinned version | Drive REST (versioned by Google; pinned at wrapper build time) — owner Developer |
| Data sent | Backup blob (encrypted on the phone, design/security/backup-encryption.md) + app-data folder ops; OAuth code/state on redirect only. |
| Criticality | critical (Tier 1, confidential data) — behind the flag DRIVE_BACKUP |
| Fallback | the backup fails with a message, the data on the phone stays as it is (BK-7) |
| Legal basis | same basis as Gmail (owner's own account, app-data folder); backup blob encrypted before upload (SEC-P7) |
| Availability, status page, support | no SLA for consumer Gmail / Drive APIs; status https://www.google.com/appsstatus/dashboard/; support = Google Cloud console support for the OAuth client owner; escalation: Developer (on-call) → Google support case |
| Quota and cost | cost 0; Drive per-user quota; up to four backup files and one key file in appDataFolder (off until the proofs of SEC-P7 pass) |
| Docs | https://developers.google.com/drive — n/a wrapper built with the backup feature; contract pinned 2026-12-03 |
| Supplier assessment | Google: ISO/IEC 27001 certificate + SOC 2 Type II report (Google Cloud compliance reports manager); review at the first release of each year — first review due at the first release (TP3-P9), next review one year later |
| Exit plan | Disable backup feature; local-first app fully functional without it (no-export ruling). |

### IR-007

| Fact | GitHub Releases |
|---|---|
| Operations used | https://api.github.com/repos/{owner}/{repo}/releases/latest (GET, X-GitHub-Api-Version: 2022-11-28) |
| Authentication | None — public unauthenticated GET only. No GitHub token: the former "optional token later" is rejected, it would be a bundled secret (integration-outline S8-L1-1.12, auth-detail 6.4) |
| Pinned version | Pin X-GitHub-Api-Version: 2022-11-28 on every call; upgrade owner Developer (F-TP3-05) |
| Data sent | None (GET releases); Accept header only. |
| Criticality | critical (Tier 2, core identity / update integrity) |
| Fallback | degrade: check skipped until the next day, About keeps the last result; breaker per host |
| Legal basis | no personal data sent (anonymous GET, Accept / version headers only); no DPA needed |
| Availability, status page, support | no SLA for the public REST API; status https://www.githubstatus.com; support = GitHub community / support form; escalation: Developer |
| Quota and cost | cost 0; unauthenticated REST limit 60 requests per hour per IP; the app calls once a day |
| Docs | https://api.github.com/repos/.../releases — code-path verified; first pinned 2026-12-03 (X-GitHub-Api-Version) |
| Supplier assessment | GitHub: ISO/IEC 27001 certificate + SOC 2 Type II report (GitHub trust center); review at the first release of each year — first review due at the first release (TP3-P9) |
| Exit plan | Point About page to manual download URL; update-check feature off. |

### Internal interfaces

IR-001, IR-002, IR-008, IR-009, IR-010, IR-011 have no outside counterpart: no published availability, quota, terms, cost, sandbox, maintenance window or data location other than the owner's phone. Their volume is the one owner's use (above); their timing is in §10.

<!-- generated:counterparts:end -->

## 10. Interface statements

Pass 2, written after the pass 1 lock (`docs/planning/locks/interface-requirements-pass1-v0.2.0.json`). One sentence a tester can verify per column; timeouts, retry mechanics and fixtures are designed in the homes of §6.

| ID | Protocol, data and direction | Timing | Failure expectation | Security (authentication · class) | Proof |
|---|---|---|---|---|---|
| IR-001 | The owner touches the screens; the app shows the owner's records, market facts and in-app alerts (locked boards). | the screen answers at once; a screen opens ≤ 2.0 s p95 (NFR-PERF-001) | when the engine is not ready the start-up screen shows Retry; a failed save writes nothing and keeps the typed text | device lock + app lock (biometric or device credential) · confidential at most (the typed e-mail address) | widget and golden tests per screen, the owner walk-through (Test Plan L2, L6) |
| IR-002 | The shell sends HTTP/1.1 JSON requests to the engine on 127.0.0.1 (58 operations of contract 0.4.3); the engine answers JSON or an RFC 9457 problem. | synchronous; reads p95 ≤ 200 ms, writes p95 ≤ 300 ms; a Fetch or Sync answers within 30 s (the shell's timeouts are designed in the backend inputs, D-BE0-1) | a refused or failed write changes nothing; a repeat with the same Idempotency-Key has one effect; the shell shows a plain message from the problem's code | per-start nonce in X-DKBT-Nonce on every call (LoopbackNonce) · confidential at most (emailAddress, feedback text) | Spectral and oasdiff check openapi.yaml in CI today (contract-lint.yml); Schemathesis runs the engine against openapi.yaml once the engine code exists (not wired yet) |
| IR-003 | The engine sends HTTPS GET requests carrying only public lookup values (an ISIN or a public issuer / company name; the bulk and RSS feeds carry none) to the 11 public sources; they answer public bond facts as HTML, CSV, RSS or JSON. | synchronous for a user Fetch (an answer or a clear failure within 30 s), background for Sync; the app stays polite to every source (its rate limits are in §12) | a slow or failing source never blocks the others or bond entry; the last known facts stay with their age; a user Fetch with no answer gets a clear failure with Retry; nothing is written from a bad page | none (public GET) · public | parser tests on the 28 saved provider samples in design/integration/fixtures/ (no network), resilience tests on a local stub server |
| IR-004 | The engine exchanges the OAuth code (PKCE) for tokens and calls the Gmail API send operation over HTTPS; the OAuth redirect arrives at the engine's loopback callback. | synchronous for connect and test mail; a queued mail is sent in the background | a lost grant shows as not connected in Settings; a failed send leaves the alert in the app and the feedback in the outbox until it is sent or shown to the owner as failed (the attempt policy is designed in the async design) | OAuth 2.0 with PKCE, send-only scope, tokens only in the Keystore · restricted (tokens) and confidential (address, text) | wrapper tests against a local stub server; the Gmail test mailbox before release (TP3-P6) |
| IR-005 | The engine sends one e-mail per alert copy (to the owner's own address) or per feedback message (to the developer mailbox) from the owner's Gmail. | asynchronous: the alert copy job and the outbox relay send in the background (their schedule is designed in the async design) | an alert copy is sent at most once (never retried after an unknown outcome); feedback is never lost and may arrive twice | the same OAuth grant as IR-004 · confidential (alert and feedback text) | outbox job tests (attempts, duplicate window); test mailbox (TP3-P6) |
| IR-006 | The engine uploads and downloads encrypted backup files in the owner's Drive app-data folder over HTTPS. | asynchronous backup, synchronous restore (≤ 5 min for ≤ 10,000 ledger rows, NFR-REL-007) | a restore recovers everything or refuses cleanly, never partly (NFR-REL-002); a failed backup leaves the local data untouched | OAuth 2.0 with PKCE, app-data scope only · restricted (grant) + confidential (encrypted rows) | `design/security/backup-encryption.md` section 8; today the local-file restore test (test_p5_storage.py) |
| IR-007 | The engine sends one HTTPS GET for the latest release (X-GitHub-Api-Version pinned) and reads the version strings. | daily, in the background (schedule and timeout designed in the async design) | a failed check is silent, About keeps the last result, the check retries the next day | none (public GET) · public | parser test on a saved latest-release JSON sample (added with the gateway code; no GitHub sample is saved in design/integration/fixtures/ yet); the update-check job test |
| IR-008 | The shell calls Android platform APIs through platform channels: Keystore key use, Custom Tabs for the Google consent page, exit reasons at start. | synchronous local calls | no Keystore → the app does not open its secrets and asks the device credential; no Custom Tabs → Google sign-in cannot start, everything else works | the app sandbox identity · restricted (key use; keys never leave the Keystore) | device passes on the reference phone (Test Plan L3) |
| IR-009 | The shell asks BiometricPrompt (or the device credential) to unlock the app; it gets success or failure only. | at app start and after the lock timeout | no biometric, or the owner declines it → the device credential; the app stays locked until one succeeds | USE_BIOMETRIC (no runtime prompt) · internal (success or failure only) | device passes with biometrics on and off (Test Plan L3) |
| IR-010 | The Developer pulls the log files (and, in an incident, a copy of bonds.db) from a debuggable build over USB with adb. | on demand during an incident | nothing in the app depends on it | physical access to the unlocked phone · confidential (the incident database copy); logs internal | log inspection in the release check (no sensitive value in any log line, NFR-OBS-003) |
| IR-011 | Assistive technology reads every control's name, role and state from the app's semantics and acts on it. | as the owner moves through the screen | no control is reachable only by sight or gesture | none · internal (what the screen shows) | the release accessibility check: automated guideline tests, TalkBack and 200 % text passes (NFR-UX-001…006) |

<!-- generated:data:begin -->
## 11. Data that crosses

GENERATED by `docs/reviews/requirements/gen_interface_sections.py` from `contracts/shared-conventions.json` (x-conventions) and `contracts/openapi.yaml`. These rules hold for IR-002 (the internal API); the external interfaces exchange the vendors' own formats, which the engine's wrappers turn into these shapes (§9 vendor errors).

- **jsonProperties:** camelCase
- **timestamps:** RFC 3339 UTC (date-time); dates as YYYY-MM-DD
- **money:** integer minor units + ISO 4217 currency — never floating point
- **ids:** opaque prefixed strings; never database row internals
- **error_shape:** one problem shape for the whole API (RFC 9457 style: type/title/status/detail/instance) — machine code + human message; no stack traces, SQL, paths, ISINs or amounts in error bodies (SEC-09 one-source); problem responses use media type application/problem+json; correlationId is optional on Problem bodies only (style 1.6 — success paths carry no correlation header by decision, accepted audit note)
- **pagination:** cursor + limit query params on list endpoints; default limit 100 (search included); alert feed max 200; response envelope {items, nextCursor} with items an ARRAY; cursor null = end
- **idempotency_key:** Idempotency-Key header (UUID v4) REQUIRED on every POST/PATCH write — prevents duplicate submits (FEAT-118 class); same key + same body = idempotent replay; same key + DIFFERENT body = unprocessable (422-class) per the IETF Idempotency-Key draft — per-op 422 surfaces land with the JSON API wave (logged 2026-12-08).
- **data_classes:** Every field has a data class (checklist Overview 5.6). Unmarked fields are 'app' (official bond facts, app state, counts: no personal data). Marked with x-data-class: 'personal' (e-mail address), 'personal-financial' (every Money value, quantity, broker and broker reference: the owner's holdings), 'user-text' (free text the owner types: notes, remarks, feedback). personal and user-text never appear in logs or error bodies (SEC-09); personal-financial is hidden on screen when hideAmounts is on.
- **null_vs_absent:** Success responses: every property is present (listed in required); an unknown value is null, never a missing key. Requests: an absent key means no change (PATCH, RFC 7396-style); null clears a field whose schema allows null. Problem bodies: optional members are omitted, never null (api-detail 5.6, 5.11).
- **unknown_fields:** Requests are closed (additionalProperties: false): an unknown field answers 400 validationError. Clients ignore unknown response fields and unknown enum values (tolerant reader, api-detail 5.13).
- **extensible_enums:** Response enums that may grow carry x-extensible-enum (same values as enum): clients must accept an unknown value with a neutral fallback; adding a value is MINOR with a changelog line (api-detail 5.13). In a request the same enum is closed: the engine accepts only the listed values (400 otherwise); the marker governs only what a client must tolerate in responses. Marked: ErrorCode, BondStatus, AlertSeverity, WatchState, SyncState, GoalHealth, GoalStatus, PayoutType, PayoutCycle, IssuerType, ListingStatus, RatingAgency, RemarksChip, ExitReasonChip.
- **versioning:** contract semver in openapi info.version — additive changes bump MINOR, breaking changes bump MAJOR + deprecation window (IR.7 / NFR.9). Exception before 1.0.0 (SemVer 2.0.0 §4, major version zero): while info.version is 0.y.z a breaking change is allowed with a changelog line and a catalog record, because no released code consumes the contract yet (CR-API-05); 1.0.0 is cut with the first release that ships implemented code, and from then on the MAJOR rule applies.
- **Largest integer:** Money.amountMinor maximum = 9007199254740991 (2^53 − 1, contracts/shared-conventions.json $defs.Money), so every integer stays exact in JSON; no field carries a larger integer.

<!-- generated:data:end -->

## 12. Data rules per interface

| Rule | IR-002 (internal API) | External interfaces (IR-003…007) |
|---|---|---|
| Data elements defined | every field has name, type, bounds and required / optional in `contracts/openapi.yaml` and `contracts/schemas/`; field homes in `design/db/coverage/field_register.csv` | provider response schemas in `contracts/third_party_contract.json` › 3_provider_response_schemas; parsed into the engine's own types |
| Delivery guarantee for async | no async messages on IR-002 | IR-005: alert copy at most once (no sent marker until DB-HO-02); feedback at least once with a duplicate window, order not promised; IR-004 OAuth redirect: one per sign-in, state-checked |
| Repeat-safe writes | Idempotency-Key on every POST / PATCH, replay window 24 h | only the Gmail send writes outward (rule above); every other external call is a read |
| Limits | request body 64 KiB; page size 1–1,000 (default 100; alerts ≤ 200; search ≤ 100); 429 with Retry-After on 20 rate-grouped operations | outbound response ≤ 2 MB per page / 25 MB bulk catalog; ≤ 5 pages per query; ≤ 30 requests per minute per source (the sources' fair-use limit as the app sets it, DS-05); Gmail: a local warning above 50 sends a day; retry, redirect and timeout caps are designed in the integration detail (S8-L2-3.2, 3.12) |
| Minimum data | only the fields each screen needs (the dashboard ledger carries no company names, contract 0.4.0) | IR-003 sends only public lookup values — an ISIN or a public issuer / company name, none for the bulk and RSS feeds, never personal data (SEC-05); IR-007 sends nothing; IR-004 / IR-005 send only the address and the message text; nothing personal goes to a market source |
| Trace context | every request carries the engine's requestId, echoed as correlationId in problems and logs (ADR-OBS-0001); no W3C traceparent — a recorded deviation from the checklist | the requestId is written in the engine log for each outbound call; vendors receive no trace header |
| Bulk transfers | 8 list operations are cursor-paged with nextCursor | the ISIN catalogue bulk files ≤ 25 MB; a backup is one file |
| Vendor errors mapped | — | every vendor failure becomes 502 fetchFailed / UpstreamFailed with last known data and a plain message (§9) |

## 13. Imports, channels, platform, change and screens

### 13.1 Imports and exports
There is no file or CSV import and no export of any kind: nothing is ever exported or shared from the app (Developer ruling FE-S-06; PRD AF-A11, ST-X2). Import validation reports, re-import safety, upload checks, export cell escaping and export encoding therefore do not apply. The only copy of the data that will ever leave the phone is the encrypted Drive backup (IR-006, off until the proofs of SEC-P7 pass); its restore refuses a bad file whole, never partly (NFR-REL-002).

### 13.2 Communication channels
- **E-mail (IR-005):** sent from the owner's own Gmail, in English, as plain text built from fixed templates (vendor text is rendered as plain text, integration S8-L2-3.16); no marketing mail exists, so there is no unsubscribe link — the owner turns e-mail alerts off in Settings or disconnects Gmail. A rejected send is an error result from the Gmail API: the alert stays in the app and the feedback stays in the outbox (§10). Not yet written: a bounce reply that arrives later in the owner's mailbox is not read by the app.
- **SMS:** none.
- **Push:** none; phone pop-up notifications are COMING SOON (OD-AR-1) and will need their own design (Android 13+ permission at a moment of value, channels).

### 13.3 Device and platform rules
- **Least device access:** no camera, photos, location or microphone; the only permissions are INTERNET, USE_BIOMETRIC and ACCESS_NETWORK_STATE (whether the phone is connected), none asked at launch (security design, HO-SEC-04).
- **Background work:** no foreground service, no WorkManager job and no wake lock in version 1; jobs run only while the app is alive (ADR-BE-0008).
- **Sign-in:** the app has no account and no password; the app lock uses BiometricPrompt or the device credential; Google sign-in uses Custom Tabs (no password typed in the app).
- **Web platform:** none (Android only).
- **Stable links:** the app offers no deep link or app link. The one URL that is part of an interface is the OAuth redirect to the engine's loopback callback (IR-004); it stays the same, and a change to it is a contract change.

### 13.4 Scope and change
- **Internal or external:** marked on every row (§4 Type and Design ID; §6). Internal = our contract file (IR-002) and our own app parts; external = someone else's server (IR-003, IR-004, IR-005, IR-006, IR-007).
- **A provider change re-opens the requirement:** the change watch (third-party contract 4_11_change_watch) and the runbook case "a vendor deprecation notice" (integration S8-L6-14.3) re-check the interface and its proof; deprecation headers are counted in the daily metrics (S8-L6-14.1).
- **Compatibility rule:** the engine ships inside the same APK as the shell, so the shell and the engine are always the same version — there is no older client to keep working (NFR design, interop.old_versions); the contract still follows SemVer with breaking changes only in a MAJOR and a 12-month deprecation window (contract versioning).
- **Exit plan per vendor:** the exit_plan row of each vendor in §9 (for example the CC0 ISIN snapshot for NSDL; e-mail OFF for Google; a manual download link for GitHub).
- **Public API catalog:** not applicable — the engine's API is not public (loopback only, per-start nonce); the internal contract is still catalogued in `contracts/catalog.json`.
- **Interface change log:** IR-002 in `contracts/CHANGELOG.md` and `contracts/changelog.json`; the external seams in the third-party contract and the integration design changelogs; this document's own changes in git and the lock records.

### 13.5 User interface requirements (IR-001, IR-011)
- **Platform conventions:** Material components and the Android back behaviour — back, cancel and the scrim always close without change, never trapped (app_essentials M8; NFR design usability).
- **Input methods:** touch first; TalkBack, switch access and a hardware keyboard reach every main journey through Flutter focus traversal and semantics (NFR-UX-006).
- **States per screen:** every component and screen states idle, loading, empty, error and offline (component audit states; NFR-PERF-002); no screen needs a runtime permission, so there is no permission-denied state; the biometric-unavailable path falls back to the device credential (IR-009).
- **Locales and layout direction:** English only (en-IN formats); right-to-left not applicable.

### 13.6 Verification
| ID | Method | Environment |
|---|---|---|
| IR-001 | test (widget and golden tests) + demonstration (owner walk-through) | CI (L2) and the reference phone (L6) |
| IR-002 | test (contract lint in CI today; Schemathesis on the engine) | CI |
| IR-003 | test (parser tests on saved samples, resilience on a stub server) + a weekly flag-gated live check | CI (no network) and the live check |
| IR-004, IR-005 | test (stub server, outbox tests) + demonstration (Gmail test mailbox, TP3-P6) | CI and the staging phone |
| IR-006 | test (restore test; Drive part with the proofs of SEC-P7) | CI |
| IR-007 | test (parser and job tests) | CI |
| IR-008, IR-009 | demonstration (device passes) | the reference phone (L3) |
| IR-010 | inspection (log check) | the staging phone |
| IR-011 | test + inspection (accessibility guideline tests, TalkBack and 200 % passes) | CI and the reference phone |

**Monitoring:** each external interface is measured per vendor per day on the phone (calls, timeouts, errors, blocks, breaker state, fallbacks, latency — integration S8-L6-14.1), and a source silent for 24 h raises an in-app gap alert (S8-L6-14.2); there is no remote monitoring by design (ADR-OBS-0001). IR-006 gets its measure when SEC-P7 opens.

**Traceability:** every IR row has its row in `docs/planning/traceability-matrix.csv` (Kind interface), next to the four integration seams it is realised by.

## 14. Lifecycle

- **New interface = registry row first:** a new outside call starts as a row in §4 (with criticality and data class) and an arrow in §3, then its design (integration catalog and third-party contract), then code. `check_interface_requirements.py` fails when a catalog seam or an architecture data flow has no row, so a silent integration cannot pass the checks.
- **Removal or breaking change = contract version bump:** dropping or renaming an operation of IR-002 is a MAJOR contract version with a 12-month deprecation window (contract versioning; before 1.0.0 the recorded exception of contracts/catalog.json applies); an outside interface that is dropped is retired in §4 (status retired, never deleted) and its seam retired in the catalog.
- **Change notice:** the owner is subscribed to the GitHub status page and REST changelog, the Google Workspace status dashboard, Google developer release notes and the OAuth client-owner e-mails; the public sources publish no changelog, so a parse failure or the weekly live check is the signal (third-party contract 4_11_change_watch). Not recorded yet: each counterpart's notice period for changes (Google's and GitHub's published deprecation periods).

## 15. Approval and baseline

| Role | Who | Decision | Date |
|---|---|---|---|
| Product owner | the Developer | approved — PROVISIONAL, recorded by Claude under the Developer's delegation; final signature at step 6.2 | 2026-12-19 |
| Architect | the Developer | approved — PROVISIONAL, as above | 2026-12-19 |
| Security lead | the Developer (AGY reviews as security reviewer) | approved — PROVISIONAL, as above | 2026-12-19 |

- **Counterparts:** the public sources, Google and GitHub publish their terms, limits and change channels but sign nothing with a single user; their published terms are what the app relies on (§9). No counterpart has confirmed the data, limits or change notice in writing.
- **Locks:** pass 1 `docs/planning/locks/interface-requirements-pass1-v0.2.0.json`; whole document `docs/planning/locks/interface-requirements-v0.3.0.json`.
- **Baseline:** with the requirements at step 4.3; the baseline tag is the release tag of the landing that carries it (tags are made only by release.yml). Design may then detail each interface in its home (§6).
