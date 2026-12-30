# Design constraints — DK Bond Tracker

| | |
|---|---|
| Version | 0.3.1-dev.1+company-name-colour · 2026-12-29 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer (owns and accepts every constraint); written by Claude |
| Sources | `docs/planning/problem.md` (law screen, budget, team) · `design/architecture/architecture-design.json` (inputs.constraints, constraints) · `design/backend/inputs/inputs.json` (milestones, decisions) · `design/nfr/nfr-design.json` · `design/security/security-design.json` · `contracts/third_party_contract.json` · `design/deployment/deployment-design.json` · the Developer's rulings |
| Check | `python3 -B docs/reviews/requirements/check_design_constraints.py` (runs before every merge) |
| Assumptions | `docs/planning/assumptions.md` (believed true, not yet proven — kept apart from this registry) |

A design constraint is a limit the design must obey with no free choice: law, the platform, contracts we rely on, the owner's rulings, budget, schedule and legacy. A choice that had options is a decision (an ADR), not a constraint; an unproven belief is an assumption.

## 1. Entry: inputs in hand

- **Regulation screen:** each law is marked applies or not, with its reason, in `docs/planning/problem.md` (GDPR no, applied as good practice; India DPDP Act 2023 no — personal or domestic use, Sec. 3(c)(i); European Accessibility Act no — not on the EU market; EU Cyber Resilience Act no — not a commercial product on the EU market; payments: none). No law in the screen applies, so no row below has category legal (§4).
- **Sponsor limits:** budget 0 money per month (no paid service); schedule: back-end working code by 2027-01-31 (D-BE0-3; version 1 is released on 2027-02-01, OQ-01); team: one developer (the owner) with Claude writing and two auditors (AGY first, Kimi last).
- **Existing systems, data and accounts that must be kept:** the legacy Android package and the owner's data in it (the new app updates it in place and keeps every row, NFR-CMP-002); the release signing keystore and its GitHub secrets (`docs/release/RELEASING.json`); the GitHub repository and its Releases; the owner's Google account (Gmail; Drive backup) and the app's OAuth client; the 11 public bond data sites.

## 2. Order of work

Collect the sources → classify each limit (constraint, decision or assumption) → write each row → impact and verification → resolve conflicts → approve and baseline.

## 3. Registry

Categories: legal · platform · contractual · technical · organisational · convention · budget · schedule · legacy. Negotiable is "no" for every row (otherwise it is a decision). Status: active (in force), open (in force, a detail still to be confirmed), lifted (kept, never deleted).

| ID | Constraint | Category | Source | Impact | Owner | Verification | Negotiable | Review date | Status | Cost of compliance | Linked decisions and requirements |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DC-001 | The app runs on Android phones only: no iOS, no web app, no server. | organisational | `docs/planning/problem.md` (platform scope); architecture inputs.constraints | every design; ADR-0007 hosting on the owner's phone | the Developer | design review; no web or server artefact exists (structure check) | no | 2027-03-19 | active | low — one platform to build and test | ADR-0007; PRD platform scope; NFR-CMP-001 |
| DC-002 | The design must support the minimum Android level; the floor is Android 9 (API 28), decided by the Developer 2026-12-20. | platform | NFR-CMP-001 (legacy build.gradle baseline); Android area document (Android 9+) | build configuration (minSdk), APIs the app may call, test matrix | the Developer | install and smoke test on the oldest supported Android version (Test Plan L3) | no | first build or 2027-12-19, whichever is first | active — decided 2026-12-20; pinned in the build at the first build (HO-NFR-01) | low — decided once; a higher floor drops older phones | NFR-CMP-001, NFR-P1, NFR-P2, HO-NFR-01 |
| DC-003 | Native libraries must be 64-bit (arm64-v8a) and aligned for 16 KB memory pages, as Android 15+ devices with 16 KB pages require. | platform | Android developer guidance (16 KB page size); NFR design store_policy | the embedded Python engine (serious_python CPython) and SQLite | the Developer | check of the release APK's native libraries (HO-NFR-08) | no | first release build or 2027-12-19, whichever is first | open — confirmed at the first release build (HO-NFR-08) | medium — the native libraries must be rebuilt or checked | HO-NFR-08; ADR-BE-0008 |
| DC-004 | Android refuses to install an older version over a newer one, so a bad release is fixed only by rolling forward. | platform | Android package manager (no downgrade); deployment design recovery_2026_12 | deployment (roll forward), migrations (forward only), backups (a newer backup is refused by an older app) | the Developer | release checklist; the roll-forward runbook | no | 2027-03-19 | active | medium — forward-only migrations and the roll-forward runbook | ADR-BE-0008; NFR-FLX-001, NFR-FLX-002; deployment recovery |
| DC-005 | Android may stop the app at any time when it is in the background, so every save is committed at once and no work runs while the app is closed. | platform | Android app lifecycle; runtime design (process death); ADR-BE-0008 | engine writes (one transaction per action), jobs (catch-up at the next start), state restoration (HO-NFR-06) | the Developer | kill-during-write and restart tests (NFR-REL-001, REL-005, REL-006) | no | 2027-03-19 | active | medium — commit-per-action writes and catch-up jobs | NFR-REL-001, REL-005, REL-006; HO-NFR-06; ADR-BE-0008 |
| DC-006 | Every update must be signed with the same release key, or Android rejects it. | platform | Android app signing; `docs/release/RELEASING.json` | release keystore kept and backed up; CI signing secrets | the Developer | release signature check (config/scripts/check-release-signature.sh) | no | 2027-03-19 | active | low — keep and back up one keystore | NFR-FLX-002; RELEASING.json |
| DC-007 | Even the loopback socket needs the INTERNET permission, and plain HTTP is allowed only to the loopback address. | platform | Android network security; security design (HO-SEC-04) | the release manifest; the engine binds 127.0.0.1 only | the Developer | manifest review before the first release (HO-SEC-04) | no | first release or 2027-12-19, whichever is first | open — the release manifest still lacks the permissions (HO-SEC-04) | low — two manifest lines and a network config | HO-SEC-04; security design (transport) |
| DC-008 | Google's terms bind the Gmail and sign-in use: the Google APIs Terms and the API Services User Data Policy, the send-only scope, OAuth with PKCE, Gmail's per-user sending limits. | contractual | `contracts/third_party_contract.json` › Google Sign-In / Gmail API | IR-004, IR-005; the OAuth client; e-mail alerts and feedback | the Developer | Gmail test mailbox before release (TP3-P6); yearly supplier review (TP3-P9) | no | first release or 2027-12-19, whichever is first | active | low — the OAuth client and its verification | IR-004, IR-005; ADR-BE-0007; SEC-15 |
| DC-009 | GitHub's REST API allows 60 unauthenticated requests per hour per IP address, and the app pins the API version it reads. | contractual | `contracts/third_party_contract.json` › GitHub Releases | IR-007 (one check a day) | the Developer | the update-check job test | no | 2027-03-19 | active | low — one call a day | IR-007 |
| DC-010 | Each public data site's terms of use and robots.txt decide whether and how its pages may be read automatically; a site that forbids it is retired. Exception for NSE only, by order of the Developer (FE-D-36, FE-D-37, 2026-12-27), who knows its terms: they forbid automatic reading and passing the data on. Its daily trading files are downloaded without permission, slowly, only after a tap; liquidity and volume are not shared, but a coupon, date or rating that NSE gave can be in a shared bond, without naming NSE. | contractual | integration design per_integration.contract.terms_of_use; DS-05 | IR-003; the 17 source gateways | the Developer | the terms check per source (HO-INT-03) | no | before each release or 2027-12-19, whichever is first | open — recorded for CDSL and, as an exception, NSE (HO-INT-03) | medium — a terms check per source; a source may be retired; NSE may block the reading, then the liquidity keeps its last value | IR-003; DS-05; HO-INT-03; FE-D-36; FE-D-37 |
| DC-011 | Nothing is ever exported from the app, and nothing is shared but a watched bond: only its card and its Details on the Watchlist have a share sign, and amounts, quantity, note, liquidity and volume are never in it. No other share, export or send action anywhere. | organisational | Developer rulings FE-S-06 (2026-12-18) and FE-D-35 (2026-12-27); PRD AF-A11, WL-F2, WL-F5, ST-X2 | every screen, the contract (no export operation), the user docs | the Developer | design and code review; requirement checks (no share wording) | no | 2027-03-19 | active | low — one share, no export | FE-S-06; FE-D-35; AF-A11, WL-F2, WL-F5, ST-X2, ST-D1 |
| DC-012 | Personal data stays on the phone; the only copies that leave it go to the owner's own Google account (Gmail sends now, the Drive backup once its proofs pass). A report of a failed Fetch — later, FEAT-241: only on a tap, content shown first, no amounts and no holdings (proposal, to be discussed). | organisational | Developer rulings ST-D1, OD-3; architecture context residency | IR-004, IR-005, IR-006; no other outside service gets personal data | the Developer | interface review (data class per interface); log check (NFR-OBS-003) | no | 2027-03-19 | active | low — no outside service except Google gets personal data | ST-D1, OD-3; IR-004…006; SEC-P7 |
| DC-013 | No automatic deletion of the owner's records in version 1; a record can be deleted only by the owner while its bond is on the watchlist. Not a record of the owner: raw answers (one day), a bond that was only looked up (24 hours) and the safety copy of a database update (30 days). | organisational | DBC-11, DBC-22, DBC-32, DBC-49; Developer ruling FE-S-06 | the watchlist expiry job (off), the remove flow, the database rules | the Developer | database tests of the delete rules; job configuration review | no | 2027-03-19 | active | low — the expiry job stays off; guarded remove only | DBC-11, DBC-22, DBC-32, DBC-49, DBC-H2; WL-F3 |
| DC-014 | The locked front-end design is not changed; requirements and other documents follow it. Every outer card of every page, also of a page that is still to come (Portfolio, Goals, Dashboard, Settings), is the one shared card `AppCard`; no page draws its own (FE-D-39, the Developer, 2026-12-27). Every company name of every page has the look of the shared `CompanyName`, or `CompanyText` inside a sentence; no page gives it another one (FE-D-52, the Developer, 2026-12-29). | organisational | Developer rulings 2026-12-08 and 2026-12-17 (`design/frontend/stitch/confirmed/`) | requirements wording, components, the feature list | the Developer | review: no change under `design/frontend/stitch/confirmed/` or `design/frontend/`; the test FEAT-242.TC-62 finds a page that draws its own card; the tests FEAT-242.TC-104 and TC-105 find a company name without its look | no | 2027-03-19 | active | medium — documents and code follow the boards | FE-S-* answers; requirement screen check |
| DC-015 | The legacy code is reference only: it is never edited, built or tested. | legacy | AGENTS.md; `.github/workflows/ci.yml` (legacy/ excluded) | all new code is written in `apps/frontend/` and `apps/backend/` | the Developer | CI and the structure check exclude legacy/ | no | 2027-03-19 | active | low — nothing to maintain in legacy/ | AGENTS.md; ci.yml |
| DC-016 | The budget is 0 money per month: no paid service, API or hosting. | budget | `docs/planning/problem.md`; architecture inputs.constraints | every vendor choice (free tiers only), tools (free), CI (GitHub free tier) | the Developer | vendor table cost column (monthly cap 0) | no | 2027-03-19 | active | none in money; free tiers limit some choices | third-party contract cost column; ADR-0007 |
| DC-017 | Version 1 is released on 2027-02-01; working back-end code is due by 2027-01-31. | schedule | Developer decisions D-BE0-3 (2026-12-13) and OQ-01 (2026-12-20) | the order of the build (design first, then code) | the Developer | milestone review | no | 2027-01-31 | active | high — the order and size of the first build | D-BE0-3; the build order of the feature map |
| DC-018 | The first release updates the legacy app in place and keeps every row of the owner's data. | legacy | NFR-CMP-002; owner data on the phone | signing (DC-006), migrations from the legacy schema, the release test | the Developer | install-over and migration test on the reference phone | no | first release or 2027-12-19, whichever is first | active | medium — a migration path from the legacy data and the same signing key | NFR-CMP-002; DC-006 |
| DC-019 | A bond is identified by its ISIN in the ISO 6166 form (12 characters with a check digit), as the depositories publish it. | convention | ISO 6166; the depositories (NSDL, CDSL) | IR-003 lookups, the database key, input validation | the Developer | input validation tests on the Isin pattern | no | 2027-03-19 | active | low — one validation pattern | contract Isin schema; DBC-01 |
| DC-020 | One developer builds and runs everything; there is no operations or support team. | organisational | `docs/planning/problem.md` (team) | one repository, one deployable, no on-call; support through the in-app Feedback | the Developer | — (a fact of the project) | no | 2027-03-19 | active | high — every role on one person; automation and auditors carry the load | stakeholders.md; AGENTS.md audit rule |
| DC-021 | Versions and tags follow VERSION+suffix, and tags are made only by release.yml when a change lands on feat. | convention | AGENTS.md versioning rule; `.github/workflows/release.yml` | every versioned document, release notes, the APK version | the Developer | `tools/versioning/check_versions.py` in CI | no | 2027-03-19 | active | low — tooling already in CI | AGENTS.md versioning rule; check_versions.py |
| DC-022 | The project's fixed tools are used and not swapped: Flutter (front end), Stitch (screen design), DrawDB (database diagram), Liquibase-format SQL (migrations). | organisational | AGENTS.md (Stitch design cycle, DrawDB MCP-only rule); `design/db/conventions.json` (migrations) | front-end build, design changes, database changes | the Developer | review; a tool change needs the Developer's approval | no | 2027-03-19 | active | low — the tools are in place | ADR-BE-0008; DB ADRs; front-end lock |
| DC-023 | The stack is a Flutter shell with an embedded Python 3.13 engine over loopback HTTP and SQLite on the phone; no second back-end language or runtime is added. | technical | AGENTS.md (Flutter ↔ Python bridge); architecture ADR-0002 (technology stack); ADR-BE-0006 (loopback), ADR-BE-0008 (engine embedding); architecture inputs.constraints | every feature's code; the contract; the database access | the Developer | layer guard and design review | no | 2027-03-19 | active | medium — start-up time to prove (HO-NFR-03) | architecture ADR-0002; ADR-BE-0006, ADR-BE-0008; contracts/api_style_selection.json |
| DC-024 | Security is verified at OWASP ASVS 5.0 Level 2 and MASVS 2.1 Level 2 (without RESILIENCE, waiver W-01). | organisational | `design/security/security-design.json` (baseline level); `design/security/risks.json` W-01 | every feature with data, auth or network; security tests | the Developer | security tests and review (Test Plan §9) | no | 2027-03-19 | active | medium — the L2 controls and their tests | SEC-01…SEC-20; NFR-SEC-001; W-01 |
| DC-025 | Only packages under an allowed licence ship: MIT, BSD-2/3-Clause, Apache-2.0, ISC, PSF-2.0, Python-2.0, Zlib and MPL-2.0 (unmodified); GPL, AGPL, LGPL, SSPL or unknown fail until the Developer decides. | organisational | `design/backend/runtime-config/runtime-detail.json` S10-L4-8.3; security design dependency rule | every dependency of the app and the engine | the Developer | the SBOM licence step in CI (designed, not wired — TP3-P10) | no | 2027-03-19 | open — the CI step is not wired yet (TP3-P10) | low — a licence check per new package | security adoption rule; TP3-P10 |
| DC-026 | Mandated conventions: documents in plain English; kebab-case folder names; file names and code follow each language's standard (PEP 8 via ruff for Python, the Flutter lints for Dart); Conventional Commits; no comments in shipped code (explanations live in the documents). | convention | AGENTS.md; NFR-MNT-002; `tools/structure/structure.json` (folderNameCase); NFR design code_quality.standard | every document, folder, file, commit and code change | the Developer | structure check (folder names), CI commit check (`.github/workflows/version-check.yml`, release.py --check-commit), ruff and flutter analyze once wired (R-01), code review | no | 2027-03-19 | active | low — habits and checks in place | AGENTS.md; NFR-MNT-002 |
| DC-027 | Every change is checked before merge by two independent auditors, AGY first and Kimi last, in a new session each time, and the builder never approves its own work. | organisational | AGENTS.md (audit rule); Developer rulings on the audit loop | every batch, design change and release | the Developer | the batch records with both auditors' tags | no | 2027-03-19 | active | medium — audit rounds on every change | AGENTS.md; NFR-MNT-003 (two-auditor reword, HO-NFR-09) |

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

## 4b. Source checklist (internal forces)

| # | Category | Result |
|---|---|---|
| 5.1 | Team skills and stack | DC-023 (Flutter + embedded Python 3.13 + SQLite; no second back-end language), DC-020 (one developer) |
| 5.2 | Budget and timeline | DC-016 (0 money), DC-017 (back-end code by 2027-01-31); going beyond either is a scope decision (a new feature request), never a silent overrun |
| 5.3 | Legacy systems that cannot change | DC-015 (legacy code is reference only), DC-018 (the in-place update keeps the owner's data) |
| 5.4 | Mandated tools | DC-022 (Flutter, Stitch, DrawDB, Liquibase-format SQL) |
| 5.5 | Organisation policies | DC-027 (two auditors before every merge), DC-014 (front end locked), DC-011 (nothing shared but a watched bond) |
| 5.6 | Conventions | DC-021 (versions and tags), DC-026 (plain English, kebab-case, Conventional Commits, no comments in code) |
| 5.7 | Open-source licence policy | DC-025 (licence allow-list) |
| 5.8 | Operations limits | DC-020 (no operations team, no on-call), DC-001 (no hosting) |
| 5.9 | Fixed schedule events | DC-017 (2027-01-31); no launch event or change freeze is fixed |
| 5.10 | Team location and hours | none — one person in India with no fixed hours; the owner installs releases when ready, so no release window is limited |
| 5.11 | Brand and trademark rules | none — no brand guideline binds the app yet (the app name and icon are decided before implementation, FE-D-08); source names (NSDL, CRISIL, …) appear only as data provenance |
| 5.12 | Mandated security level | DC-024 (ASVS 5.0 L2, MASVS 2.1 L2) |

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

## 6. Boundary rule: constraint, decision or assumption

- **A constraint has no options — obey it.** Every row of §3 is "we have no choice"; it is listed, owned and never re-argued per feature.
- **A decision has options — choose and record an ADR.** Choices that look like limits but were picked among options are ADRs, not rows here: the hosting on the owner's phone and GitHub Releases (architecture ADR-0007), the technology stack (ADR-0002, which DC-023 now obeys), WCAG 2.2 AA (NFR-UX-002), no telemetry (ADR-OBS-0001), the loopback nonce (ADR-BE-0006), the engine embedding (ADR-BE-0008).
- **An assumption is unproven — log and confirm it.** Beliefs live in `docs/planning/assumptions.md` (A1–A6) with an owner and a date; a confirmed assumption becomes a constraint or a requirement.

## 7. Governance

- **Accepted by and owner:** the Developer accepted every constraint (PROVISIONAL until the final signature at step 6.2) and answers questions about it; for the contractual and organisational rows, the Developer is also the person who confirmed there is no choice.
- **Review date:** every row carries a re-check date within 12 months — 2027-03-19, or an event with the cap "or 2027-12-19, whichever is first" (the release date is still open, OQ-01); the checker refuses a date later than 12 months after this version.
- **Conflicts:** two sources disagreed on the Android floor (API 24 in NFR-CMP-001, Android 9+ in the Android area document); the Developer decided Android 9 (API 28) on 2026-12-20 (OQ-08). The front-end lock (DC-014) against the no-share ruling (DC-011) was settled by the Developer's answer FE-S-06 (the Share prospectus action is not built). The zero budget (DC-016) against the outside security spot check before 1.0.0 that the security level asks for (DC-024; SEC-P4, R-05) was decided by the Developer on 2026-12-20 (OQ-10, `docs/planning/open-questions.md`): no paid check; own free checks, the two auditors and the open source contributors. No other conflict is known.
- **Waivers:** a legal constraint cannot be waived; a contractual one only with the counterparty's written agreement; an organisational one only by the Developer, in writing, with an expiry (the security waiver path, `design/security/risks.json`).
- **Renewal check:** no paid contract exists; the vendor terms behind DC-008 and DC-009 are re-checked at the yearly supplier review at the first release of each year (TP3-P9), and the sites' terms (DC-010) before each release.

## 7b. Flow and lifecycle

- **Feature specs:** each feature spec carries a constraints line naming the registry rows it must obey, checked at spec approval (feature-spec checklist 08); until then the feature-component map shows the operations and vendors that constraints DC-008…012 and DC-016 touch.
- **Other documents consume the registry:** the stack, security and test documents are locked and still state their limits in their own words; each points to this registry at its next change request and at the requirements baseline (step 4.3).
- **A violation blocks review:** the pull-request template's "Feature done" list includes "no row of design-constraints.md is broken"; a broken constraint fails the review like a failing test.
- **Automated where checkable:** version scheme and commit format (DC-021, DC-026: `check_versions.py`, version-check.yml) and folder names and no legacy code in the build (DC-026, DC-015: the structure check, ci.yml) run in CI today; this registry's own check (`check_design_constraints.py`) runs in the local check run before every merge and is not yet a GitHub workflow step (adding it changes a workflow, which needs the Developer's approval); the licence allow-list (DC-025, TP3-P10), the platform floor and native-library alignment (DC-002, DC-003: the release build checks, HO-NFR-01, HO-NFR-08) and the release signature (DC-006: config/scripts/check-release-signature.sh in the release job) run once the app build exists.
- **Traceability:** every DC row has its row in `docs/planning/traceability-matrix.csv` (Kind constraint); its evidence columns hold the compliance evidence (check run, review record, test) as it is produced.
- **New force = new row first:** when a new law, platform rule or contract appears, a row with source, impact, owner and review date is added before the next feature that touches it.
- **Lifted constraints:** when a constraint ends (a law repealed, legacy retired), its status becomes lifted and the change is an ADR with the reason and the date; no row is ever deleted.
- **Regulatory watch:** the Developer checks every 90 days, with the glossary and NFR sweeps, for new laws, Android platform deadlines and vendor terms; the next check is due 2027-03-19.
- **Assumptions on time:** each assumption in `docs/planning/assumptions.md` past its confirm date is confirmed, turned into a constraint or a requirement, or raised as a risk.

## 8. Approval and baseline

| Role | Who | Decision | Date |
|---|---|---|---|
| Product owner | the Developer | approved — PROVISIONAL, recorded by Claude under the Developer's delegation; final signature at step 6.2 | 2026-12-19 |
| Architect | the Developer | approved — PROVISIONAL, as above | 2026-12-19 |
| Security lead | the Developer (AGY reviews as security reviewer) | approved — PROVISIONAL, as above | 2026-12-19 |
| Legal and privacy contact | the Developer (self-assessed, `docs/planning/stakeholders.md`) | approved — PROVISIONAL, as above | 2026-12-19 |

- **Open before the baseline:** DC-002 (Android floor, NFR-P1 / NFR-P2), DC-003 (16 KB pages, HO-NFR-08), DC-007 (release manifest, HO-SEC-04), DC-010 (terms of 15 sources, HO-INT-03), DC-025 (licence step in CI, TP3-P10); the conflicts of §7 waiting for the Developer (the Android floor; OQ-10).
- **Lock:** `docs/planning/locks/design-constraints-v0.2.0.json` (the whole registry, PROVISIONAL).
- **Baseline:** with the requirements at step 4.3; the baseline tag is the release tag of the landing that carries it. Design works within these limits.

## 9. Difference from the checklist

- 3.4 asks for the clause text, document version and date read of each outside source; §5 keeps the clause as the reading design recorded it, not a verbatim copy of the outside document.
