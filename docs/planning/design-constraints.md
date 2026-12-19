# Design constraints — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.0-dev.1+constraint-registry · 2026-12-19 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer (owns and accepts every constraint); written by Claude |
| Sources | `docs/planning/problem.md` (law screen, budget, team) · `design/architecture/architecture-design.json` (inputs.constraints, constraints) · `design/backend/inputs/inputs.json` (milestones, decisions) · `design/nfr/nfr-design.json` · `design/security/security-design.json` · `contracts/third_party_contract.json` · `design/deployment/deployment-design.json` · the Developer's rulings |
| Check | `python3 -B docs/reviews/requirements/check_design_constraints.py` (runs before every merge) |
| Assumptions | `docs/planning/assumptions.md` (believed true, not yet proven — kept apart from this registry) |

A design constraint is a limit the design must obey with no free choice: law, the platform, contracts we rely on, the owner's rulings, budget, schedule and legacy. A choice that had options is a decision (an ADR), not a constraint; an unproven belief is an assumption.

## 1. Entry: inputs in hand

- **Regulation screen:** each law is marked applies or not, with its reason, in `docs/planning/problem.md` (GDPR no, applied as good practice; India DPDP Act 2023 no — personal or domestic use, Sec. 3(c)(i); European Accessibility Act no — not on the EU market; EU Cyber Resilience Act no — not a commercial product on the EU market; payments: none). No law in the screen applies, so no row below has category legal (§4).
- **Sponsor limits:** budget 0 money per month (no paid service); schedule: back-end working code by 2027-01-31 (D-BE0-3; the app release date follows the build); team: one developer (the owner) with Claude writing and AGY and OpenCode auditing.
- **Existing systems, data and accounts that must be kept:** the legacy Android package and the owner's data in it (the new app updates it in place and keeps every row, NFR-CMP-002); the release signing keystore and its GitHub secrets (`docs/release/RELEASING.md`); the GitHub repository and its Releases; the owner's Google account (Gmail; Drive held) and the app's OAuth client; the 11 public bond data sites.

## 2. Order of work

Collect the sources → classify each limit (constraint, decision or assumption) → write each row → impact and verification → resolve conflicts → approve and baseline.

## 3. Registry

Categories: legal · platform · contractual · technical · organisational · convention · budget · schedule · legacy. Negotiable is "no" for every row (otherwise it is a decision). Status: active (in force), open (in force, a detail still to be confirmed), lifted (kept, never deleted).

| ID | Constraint | Category | Source | Impact | Owner | Verification | Negotiable | Review date | Status |
|---|---|---|---|---|---|---|---|---|---|
| DC-001 | The app runs on Android phones only: no iOS, no web app, no server. | organisational | `docs/planning/problem.md` (platform scope); architecture inputs.constraints | every design; ADR-0007 hosting on the owner's phone | the Developer | design review; no web or server artefact exists (structure check) | no | 2027-03-19 | active |
| DC-002 | The design must support the minimum Android level; today the floor is API 24 (Android 7.0). | platform | NFR-CMP-001 (legacy build.gradle baseline); Android area document (Android 9+) | build configuration (minSdk), APIs the app may call, test matrix | the Developer | install and smoke test on the oldest supported Android version (Test Plan L3) | no | first build | open — the level is confirmed at the first build (NFR-P1, NFR-P2, HO-NFR-01) |
| DC-003 | Native libraries must be 64-bit (arm64-v8a) and aligned for 16 KB memory pages, as Android 15+ devices with 16 KB pages require. | platform | Android developer guidance (16 KB page size); NFR design store_policy | the embedded Python engine (serious_python CPython) and SQLite | the Developer | check of the release APK's native libraries (HO-NFR-08) | no | first release build | open — confirmed at the first release build (HO-NFR-08) |
| DC-004 | Android refuses to install an older version over a newer one, so a bad release is fixed only by rolling forward. | platform | Android package manager (no downgrade); deployment design recovery_2026_12 | deployment (roll forward), migrations (forward only), backups (a newer backup is refused by an older app) | the Developer | release checklist; the roll-forward runbook | no | 2027-03-19 | active |
| DC-005 | Android may stop the app at any time when it is in the background, so every save is committed at once and no work runs while the app is closed. | platform | Android app lifecycle; runtime design (process death); ADR-BE-0008 | engine writes (one transaction per action), jobs (catch-up at the next start), state restoration (HO-NFR-06) | the Developer | kill-during-write and restart tests (NFR-REL-001, REL-005, REL-006) | no | 2027-03-19 | active |
| DC-006 | Every update must be signed with the same release key, or Android rejects it. | platform | Android app signing; `docs/release/RELEASING.md` | release keystore kept and backed up; CI signing secrets | the Developer | release signature check (scripts/check-release-signature.sh) | no | 2027-03-19 | active |
| DC-007 | Even the loopback socket needs the INTERNET permission, and plain HTTP is allowed only to the loopback address. | platform | Android network security; security design (HO-SEC-04) | the release manifest; the engine binds 127.0.0.1 only | the Developer | manifest review before the first release (HO-SEC-04) | no | first release | open — the release manifest still lacks the permissions (HO-SEC-04) |
| DC-008 | Google's terms bind the Gmail and sign-in use: the Google APIs Terms and the API Services User Data Policy, the send-only scope, OAuth with PKCE, Gmail's per-user sending limits. | contractual | `contracts/third_party_contract.json` › Google Sign-In / Gmail API | IR-004, IR-005; the OAuth client; e-mail alerts and feedback | the Developer | Gmail test mailbox before release (TP3-P6); yearly supplier review (TP3-P9) | no | first release | active |
| DC-009 | GitHub's REST API allows 60 unauthenticated requests per hour per IP address, and the app pins the API version it reads. | contractual | `contracts/third_party_contract.json` › GitHub Releases | IR-007 (one check a day) | the Developer | the update-check job test | no | 2027-03-19 | active |
| DC-010 | Each public data site's terms of use and robots.txt decide whether and how its pages may be read automatically; a site that forbids it is retired. | contractual | integration design per_integration.contract.terms_of_use; DS-05 | IR-003; the 11 source gateways | the Developer | the terms check per source (HO-INT-03) | no | before each release | open — recorded for CDSL only (HO-INT-03) |
| DC-011 | Nothing is ever exported or shared from the app: no share, export or send action anywhere. | organisational | Developer ruling FE-S-06 (2026-12-18); PRD AF-A11, WL-F2, ST-X2 | every screen, the contract (no export operation), the user docs | the Developer | design and code review; requirement checks (no share wording) | no | 2027-03-19 | active |
| DC-012 | Personal data stays on the phone; the only copies that leave it go to the owner's own Google account (Gmail sends now, the Drive backup when SEC-P7 opens). | organisational | Developer rulings ST-D1, OD-3; architecture context residency | IR-004, IR-005, IR-006; no other outside service gets personal data | the Developer | interface review (data class per interface); log check (NFR-OBS-003) | no | 2027-03-19 | active |
| DC-013 | No automatic deletion in version 1; a record can be deleted only by the owner while its bond is on the watchlist. | organisational | DBC-11, DBC-22; Developer ruling FE-S-06 | the watchlist expiry job (off), the remove flow, the database rules | the Developer | database tests of the delete rules; job configuration review | no | 2027-03-19 | active |
| DC-014 | The locked front-end design is not changed; requirements and other documents follow it. | organisational | Developer rulings 2026-12-08 and 2026-12-17 (`frontend/confirmed/`) | requirements wording, components, the feature list | the Developer | review: no change under `frontend/confirmed/` or `design/frontend/` | no | 2027-03-19 | active |
| DC-015 | The legacy code is reference only: it is never edited, built or tested. | legacy | AGENTS.md; `.github/workflows/ci.yml` (legacy/ excluded) | all new code is written in `frontend/` and `backend/` | the Developer | CI and the structure check exclude legacy/ | no | 2027-03-19 | active |
| DC-016 | The budget is 0 money per month: no paid service, API or hosting. | budget | `docs/planning/problem.md`; architecture inputs.constraints | every vendor choice (free tiers only), tools (free), CI (GitHub free tier) | the Developer | vendor table cost column (monthly cap 0) | no | 2027-03-19 | active |
| DC-017 | Working back-end code is due by 2027-01-31. | schedule | Developer decision D-BE0-3 (2026-12-13) | the order of the build (design first, then code) | the Developer | milestone review | no | 2027-01-31 | active |
| DC-018 | The first release updates the legacy app in place and keeps every row of the owner's data. | legacy | NFR-CMP-002; owner data on the phone | signing (DC-006), migrations from the legacy schema, the release test | the Developer | install-over and migration test on the reference phone | no | first release | active |
| DC-019 | A bond is identified by its ISIN in the ISO 6166 form (12 characters with a check digit), as the depositories publish it. | convention | ISO 6166; the depositories (NSDL, CDSL) | IR-003 lookups, the database key, input validation | the Developer | input validation tests on the Isin pattern | no | 2027-03-19 | active |
| DC-020 | One developer builds and runs everything; there is no operations or support team. | organisational | `docs/planning/problem.md` (team) | one repository, one deployable, no on-call; support through the in-app Feedback | the Developer | — (a fact of the project) | no | 2027-03-19 | active |
| DC-021 | Versions and tags follow VERSION+suffix, and tags are made only by release.yml when a change lands on feat. | convention | AGENTS.md versioning rule; `.github/workflows/release.yml` | every versioned document, release notes, the APK version | the Developer | `tools/versioning/check_versions.py` in CI | no | 2027-03-19 | active |

## 4. Source checklist (external forces)

Every category of the checklist is visited and marked with its constraints, or none with the reason.

| # | Category | Result |
|---|---|---|
| 4.1 | Legal and regulatory | none — the law screen in `problem.md` marks every law as not applying (DPDP personal-use exemption, no EU market, no payments); GDPR principles are followed by choice |
| 4.2 | Platform minimums | DC-002, DC-003, DC-004, DC-005, DC-006, DC-007 |
| 4.3 | Third-party contracts | DC-008, DC-009, DC-010 |
| 4.4 | Accessibility mandates | none — no law or contract requires a level; WCAG 2.2 AA is adopted by choice (NFR-UX-002, a decision) |
| 4.5 | Store policy floors | none — the app is not on Google Play (ADR-0007, sideloaded from GitHub Releases); Play's target-API rule is followed as good practice (NFR design) |
| 4.6 | Product security law | none — the EU Cyber Resilience Act does not apply (not a commercial product on the EU market, `problem.md`); re-check if the APK is ever distributed commercially |
| 4.7 | AI law | none — the app contains no AI component |
| 4.8 | Data location | DC-012 (by the owner's ruling, not by law) |
| 4.9 | Client certifications | none — there are no clients |
| 4.10 | Hosting and network limits | DC-001 (no server; the owner's phone hosts everything), DC-007 (loopback) |
| 4.11 | Device floor | DC-002 (Android level); no minimum memory, storage or screen size is set by any outside rule (the reference phone is still to be named, HO-NFR-04); Google Play services are not required (sign-in uses Custom Tabs) |
| 4.12 | Distribution channels | none — nothing outside forces a channel; GitHub Releases with sideloading is a decision (ADR-0007) |
| 4.13 | Content rating and age | none — not on a store; the one user is the adult owner |
| 4.14 | Mandated languages | none — no law or contract requires a language; English is chosen |
| 4.15 | Consent and cookies | none — no tracking and no cookies; e-mail alerts start only when the owner turns them on |
| 4.16 | Retention required by law | none — no law requires the app to keep records; keeping holdings and payments for good (DBC-23) is the owner's choice |
| 4.17 | Partner data formats | DC-019 (ISIN, ISO 6166) |
| 4.18 | Country and sanctions limits | none — one owner in India; no country limit applies |

## 5. Source copies

For each outside source, the clause as the design that read it recorded it, with that design's date. Verbatim copies of the outside documents themselves are not stored yet.

| Source | Clause (as recorded) | Recorded in | Date read |
|---|---|---|---|
| India DPDP Act 2023, Sec. 3(c)(i) | personal or domestic use is exempt | security design regulation_check; `problem.md` | 2026-12-17 |
| Android 16 KB page size | native libraries must be built with 16 KB page alignment for Android 15+ devices with 16 KB pages | NFR design store_policy, support_matrix.page_size | 2026-12-17 |
| Android app signing and downgrade | an update signed with a different key is rejected; an older APK cannot be installed over a newer one | deployment design (verify, transition constraints) | 2026-12-17 |
| Google APIs Terms, Gmail API | send-only scope, OAuth 2.0 with PKCE, per-user sending limits; no SLA for consumer APIs | third-party contract (Google vendor row) | 2026-12-17 |
| GitHub REST API | unauthenticated limit 60 requests per hour per IP; X-GitHub-Api-Version 2022-11-28 | third-party contract (GitHub vendor row) | 2026-12-17 |
| CDSL robots.txt | automated access allowed | integration design terms_of_use | 2026-12-17 |
| ISO 6166 | ISIN: 12 characters (2-letter country, 9 characters, 1 check digit) | contract Isin pattern | 2026-12-17 |

## 6. Difference from the checklist

- 3.4 asks for the clause text, document version and date read of each outside source; §5 keeps the clause as the reading design recorded it, not a verbatim copy of the outside document.
