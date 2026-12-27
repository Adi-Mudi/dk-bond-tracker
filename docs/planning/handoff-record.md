# Handoff record — DK Bond Tracker

| | |
|---|---|
| Version | 0.11.2-dev.3+feat-241-registered · 2026-12-26 |
| State | **planned, not run.** The outputs below exist as drafts (built 2026-12-02 from the locked boards); the formal handoff runs after the Design Gate (step 6.1) |
| Owner | the Developer signs; Claude keeps this record current |
| Checklist | `tools/checklists/04_requirements/02_documentation.json` › Handoff |

## 1. When the handoff runs

The handoff turns the locked design into the inventories, the map and the traceability rows. Its entry conditions are not met yet:

| Entry | State |
|---|---|
| All pages and components designed and approved | front-end lock (step 3.1, batch 13) and design overview (step 3.2) still open |
| Design Gate record says go, names the design baseline tag | not yet (step 6.1) |
| Foundations carry the requirements baseline tag | not yet: `requirements-v1.0.0` is set at step 4.3 |
| Stitch screens and the token set exported for the tagged design version | the locked boards are in `design/frontend/stitch/confirmed/`; the token file is still `docs/reviews/fe-design/tokens.proposed.json`; the design baseline tag comes with the Design Gate |

The drafts were built early, from the boards that the Developer had already locked, so that the database, back-end and contract designs could trace every feature. They are re-checked page by page in the formal handoff (§4); nothing in them counts as handed off before that.

## 2. Order

1. Feature Inventory → 2. Component Inventory → 3. Feature–Component Map → 4. traceability rows → then, per feature, in build order: Feature Spec → Handoff Checklist → issue.

One page at a time: each page goes through all four steps (purpose line, features, components, map and traceability rows) and is marked complete before the next page starts.

## 3. Output files (one file each, never copied per sprint or per page)

| Output | File | Made by |
|---|---|---|
| Feature Inventory | `docs/planning/feature-inventory.csv` (the one living file, all columns; §8) and `feature-inventory.html` (a view of the screen features) | the CSV is edited by hand except its derived columns; the HTML table is generated from the CSV |
| Component Inventory | `docs/planning/component-inventory.csv` (the one living file, all columns; §9) and `component-inventory.html` (a view) | the CSV is edited by hand except its derived columns; the HTML table is generated from it |
| Feature–Component Map | `docs/planning/feature-component-map.csv` | the contract operations and tables are filled from the locked back-end coverage (`design/backend/inputs/coverage.csv`) |
| Traceability rows | `docs/planning/traceability-matrix.csv` | status Draft until the feature is built and tested |

Generator: `python3 -B docs/reviews/requirements/gen_handoff_files.py` (`--check` fails when a CSV is stale).

**Versions and baselines of the outputs:** the two HTML inventories carry no version number, only their build date (2026-12-02); the map and the matrix have none. At the formal handoff, each output gets the design baseline tag and the requirements baseline tag it was built from (in the HTML header line, and for the CSV files in this table); none exists yet.

**AI marking:** every inventory row was drafted with AI help (Claude) and checked by AGY against the boards. The `Drafted by` column says so. The Developer's line-by-line check is still to come; it is part of the handoff walkthrough (§6).

## 4. Pages

One role only: **the owner** (one person, one phone, no other users; `problem.md`). The owner may open every page and take every action on it. There is no sign-in and no second role.

Sensitive = shows or sends the owner's money, holdings or personal data. Protection planned for every sensitive page: no preview in the app switcher (setRecentsScreenshotEnabled(false) on Android 13 and newer, SEC-12); screenshots are allowed (FE-S-23), the eye button hides every amount fully (front-end decision FE-S-02, 2026-12-17), no export or share of anything (ST-X2, decision FE-D-02), no Android backup of app data (allowBackup=false, SEC-13).

**Still open (step 3.1, open-questions OQ-03):** FE-S-23 — screenshots blocked on the money pages only or everywhere (this sets the scope of SEC-12); the locked Search and Goals boards still show amounts in the old way and wait for the full-masking fix of FE-S-02 / FE-S-03 (`docs/reviews/fe-design/decisions-2026-12-17.md`).

Motion on every page: the timing scale of `design/frontend/stitch/confirmed/essentials/app_essentials.html` §8 (small elements such as buttons, chips and toggles 150 ms; sheets and dialogs 300 ms; page push and pop 400 ms; ease-in-out; every animation has a purpose). Reduced motion: animations follow the Android "remove animations" setting (HO-NFR-07 (2), to be built in Flutter).

Gestures (`app_essentials.html` §13, the gesture map): tap for every core flow, vertical scroll, a sheet is dismissed by dragging it down and keeps what was typed, and **remove** a bond = Details → ⋮ → Remove → type the full ISIN → hold 2 s. Banned: swipe-to-delete, pull-to-refresh (the sync button only), double-tap, pinch, drag to reorder; the system owns the edge swipe. TalkBack: swipe to move, double-tap to activate.

**Still open (step 3.1):** the feedback while holding 2 s (progress ring) is not designed yet (§13 part 5), and the tap fallback of the help tool is not written (FE-B-11).

| # | Page | Purpose (what it shows, what the owner can do) | Features | Sensitive | Handed off |
|---|---|---|---|---|---|
| 1 | App frame | The same top bar and bottom bar on every page: app name, search, sync, eye, bell; five items to move between pages. | 9 (App shell 5, App frame 4) | yes: the eye hides amounts | — |
| 2 | Dashboard | Shows the total of the portfolio, the payouts received and coming, and the cashflow by month; the owner opens a holding or the returns history. | 31 | yes | — |
| 3 | Portfolio | Lists the bonds the owner holds with their payouts; the owner opens a bond, edits a payment, searches, filters and sorts. | 36 | yes | — |
| 4 | Watchlist | Lists bonds the owner is watching; the owner adds a bond, reads the advisory, moves a bond to the portfolio or removes it. | 42 | yes | — |
| 5 | Goals | Shows the owner's money goals and how far each has come; the owner adds, edits or archives a goal and sees the bonds linked to it. | 36 | yes | — |
| 6 | Alerts | Lists alerts by severity (rating danger, rating mismatch, payout reminders); the owner filters them, opens the advisory or the bond, or dismisses an alert. | 16 | yes | — |
| 7 | Search | Finds holdings, watched bonds and goals by name or ISIN; the owner opens a result, or fetches an unknown ISIN from the depository and adds it to the watchlist. | 19 | yes | — |
| 8 | Settings | Shows the owner's preferences (hide amounts, app lock, alert switches, e-mail alerts through Gmail, Google Drive backup, auto-fetch coming soon); the owner changes them. | 19 | yes: the Gmail address | — |
| 9 | About | Shows the app version, where its data comes from and update notices; the owner checks for updates or sends feedback. | 13 | yes: the feedback message (confidential, `design/db/inputs/inputs_baseline.md` §9) | — |
| 10 | Essentials | The shared design system (elements E1–E22, the 40 component types); no screen of its own. | 5 | no | — |

Screen features total 226 (FEAT-001 to FEAT-226). The 9 engine features without a screen (FEAT-231 to FEAT-239, §8) are not handed off per page. FEAT-227 to FEAT-230 are proposals inside the Feature Inventory text, not features; their IDs are held and wait for the Developer.

**Still to do per page before it is marked complete:**
- **Copy deck:** every text string final and given a localisation key. The rule is set (all text through Flutter localisation resources, HO-FE-04); the key list itself does not exist yet.
- **Analytics events:** not applicable. The app sends no analytics; logs and metrics stay on the phone (ADR-OBS-0001, `design/architecture/architecture-design.json`).
- **Marked complete:** the date and the design baseline tag, written in the table above.

## 5. Feature Spec status

draft → in-review → approved → verified; a retired version is deprecated or superseded. A change after approval raises the version and needs approval again. The spec template is fixed with the Feature Spec checklist (`tools/checklists/04_requirements/08_feature-spec.json`); the first example is `design/frontend/stitch/confirmed/goals/goals_feature_spec.html`.

## 6. Walkthrough, time-box, sign-off

- **Who:** the Developer (product owner, designer, tech lead and QA lead: one person), with AGY and Kimi as reviewers (AGY first, Kimi last; OpenCode until 2026-12-22). No other person to book.
- **When:** after the Design Gate go, at step 6.2, together with the final signature.
- **Time-box:** at most 1 working day per page: 10 pages, so the handoff ends at most 10 working days after the Design Gate go. A question still open then goes to `open-questions.md` with an owner and a date.
- **Open questions:** `docs/planning/open-questions.md` (owner and decide-by date on each).
- **Sign-off:** not signed.

| Date | Pages | Design baseline | Requirements baseline | Attendees | Signed |
|---|---|---|---|---|---|
| — | — | — | — | — | — |

## 7. Change control and risks during the handoff

- **No design change in the handoff.** A design gap found in the handoff is written as a front-end point in `docs/planning/front-end-gaps-report.html` and `docs/reviews/fe-design/developer-list.json` (a change request for the Developer); the locked screens in `design/frontend/stitch/confirmed/` and `design/frontend/` are never edited. Gaps in the back-end, contract or database design get a change request against their lock (for example CR-BE-L-05, CR-API-07).
- **Risks.** A risk found in the handoff goes into `design/architecture/risk-register.json` (ARCH-R-01 to ARCH-R-14 today, each with owner and treatment). The pre-check of 2026-12-18 found one defect (D1-F-01, the feature map named old tables and missed contract operations), fixed at once; it is not a risk.
- **Build order.** The build order is the `Build Order` column of `feature-component-map.csv` (1 to 11; FEAT-181 and FEAT-182 moved to 10 and 11 on 2026-12-18 so that every feature comes after what it depends on, database CR-014). The map check refuses a dependency cycle or a feature built before what it needs. The longest dependency chain has 11 features: FEAT-152 → 153 → 155 → 160 → 161 → 172 → 174 → 178 → 180 → 181 → 182 (Settings rows, then the Alerts page); it is not scheduled first yet. Priorities per feature are not set yet (the Feature Inventory shows "—"); the Developer approves the order after the MoSCoW decision (open-questions OQ-02).

## 8. Feature Inventory columns and rules

`docs/planning/feature-inventory.csv` has one row per feature and these columns: Feature ID, Feature Name, One-sentence description, Page, Depends On, Priority, Status, Release slice, Owner, Roles allowed, Platforms, Offline, Risk class, Size, Feature flag, Success measure, Requirement links, Source, Approved by, Drafted by, Checked.

- **Derived on every run** of `gen_handoff_files.py` (never typed): Source, Approved by, Drafted by (from the page), Offline (from the outside systems the locked back end calls for the feature: works offline / online only for the outside call / a background job that needs the network, with its own retry rule (FEAT-233 alert e-mail copy is sent at most once); FEAT-163 Drive backup is online although the coverage names no gateway for it), Risk class (rule below), Requirement links (the contract operations: the interface requirements of the feature).
- **Status:** Draft, Approved, Built, Verified, Deferred, Retired. Every row is Draft until the Developer approves it line by line; FEAT-238, FEAT-239 and FEAT-241 are Deferred (not in version 1).
- **Priority:** Must, Should or Could, or "—" until the Developer's MoSCoW decision (OQ-02). Today every row shows "—".
- **Release slice:** v1; two v1 rows are shown as COMING SOON (FEAT-016 and FEAT-164); FEAT-163 Drive backup is in version 1 and switched on after its proofs pass; FEAT-238, FEAT-239 and FEAT-241 (to be discussed first, issue 534) come later.
- **Owner** the Developer, **Roles allowed** owner (engine features: none, they run inside the engine), **Platforms** Android.
- **Feature flag:** yes for the five held or later features, no for the rest.
- **Risk class:** all data is the owner's own financial data on the owner's phone, so the class sorts features by what a defect could do. High = could leak data, lose data or misuse a credential (Google sign-in and Gmail, feedback sent out, removal or move of a bond, the privacy and lock controls, backup, the data-clearing jobs); Normal = could write a wrong value or start a wrong outside call (every other feature that creates, changes or deletes stored data — a C, U or D letter in the locked coverage tables — or calls an outside system, and the other engine jobs); Low = could only show a wrong or missing value or a layout fault.
- **Size** and **Success measure:** "—", not set yet (open-questions OQ-12 and OQ-13).
- **Retirement:** a retired feature keeps its row and its ID for ever; its Status becomes Retired and the column Checked gets the date and the reason (`2026-12-31 retired, reason: …`). No feature is retired today.
- **Validation:** `gen_handoff_files.py --check` fails on a duplicate or malformed ID, a held ID (FEAT-227 to FEAT-230), a status or priority outside the lists, a blank required cell, a Depends On that names no feature, or a Retired row without a date and reason.
- **Engine features** (no screen; from the jobs of `design/backend/async-jobs/async-catalog.json`, and FEAT-237 from `design/backend/service-layer-plan.json` SyncService.trigger_sync with `design/db/coverage/crud-matrix.csv` SYS-FETCH-MERGE; each names the features it depends on): FEAT-231 midnight job, FEAT-232 alert rules, FEAT-233 alert e-mail copy, FEAT-234 daily update check, FEAT-235 feedback resend, FEAT-236 first start, FEAT-237 fetch merge, FEAT-238 auto-fetch (later, DBC-H3), FEAT-239 watchlist auto-expiry (later, DBC-H2). They are not in the feature map or the traceability matrix yet: the database CRUD matrix is generated from the map, so adding them there needs a database change request (Feature-Comp Map part of this checklist).

## 9. Component Inventory columns and rules

`docs/planning/component-inventory.csv` has one row per component: Component ID, Component, Size, Shared or page-specific, Variants, States, New or reused, Status, Replaced by, Flutter widget, Design link, Used by features, Owner, Drafted by.

- **Component ID:** the code the locked boards and the feature map already use (E1–E22 essentials, KIT nn kit types, page codes such as W4, G5, D6, F13, Q-IDX, SET-AF). They are stable and never reused. The checklist's example form CMP-NNN is not used: renaming would break every reference in the boards and the map.
- **Derived on every run** (never typed): Design link (E and shared → `app_essentials.html`, KIT → `app_components.html`, page-specific → the page's board folder), Used by features (from the Components Used column of the feature map), Drafted by.
- **Status:** proposed (new, still to build: 79), stable (reused from the design system or kit: 28), deprecated (1: E7 check-in form, no longer used; it names its replacement). The check fails on any other value and on a deprecated row without Replaced by.
- **Flutter widget:** the planned class name, `Dk` + the component name (a proposal drafted by Claude; the Developer confirms it with the code). The check fails on a duplicate or malformed name.
- **Owner:** the Developer.
- **Assets:** `docs/planning/asset-inventory.csv` lists the fonts and icons with source and licence (Inter and JetBrains Mono: SIL Open Font License 1.1; Material Symbols Outlined: Apache License 2.0; the app icon is open, OQ-04). The check fails on a blank cell.

## 10. Rules for every component

These rules are written once for all components; a row of the Component Inventory states only where a component differs. Today no row differs.

- **Text size and direction:** text grows to 200 % system size on every page with nothing overlapping, cut off or overflowing (`design/frontend/stitch/confirmed/essentials/app_essentials.html`, text scaling; Test Plan 9.5, NFR-UX-003). English only, so no right-to-left layout (HO-FE-04); the widget tests use a pseudo-locale with every text 40 % longer.
- **Theme:** one theme, Nordic Mist Light, for every component (decision FE-D-03 "one theme now; more themes coming soon", ST-X8). No dark mode in version 1.
- **Reduced motion:** every animated component follows the Android "remove animations" setting (HO-NFR-07 (2), to be built in Flutter); timings in `app_essentials.html` §8.
- **Platform:** Android only (`problem.md`); there is no web version, so no component has a web difference.
- **Touch and spoken name:** every tap target is at least 48 × 48 dp (a small visual keeps an invisible 48 dp hit area); every icon button has a spoken label that says its action, decorative icons have none (`app_essentials.html`, accessibility). The role, label source and focus order of each component are not written per row yet.
- **Tests:** every component is tested with widget tests and golden files at level L2, with touch area, spoken name and contrast checked in every widget test (Test Plan, `docs/adr/0003-test-tools.md`). The test names per shared component are not written yet.
- **Long lists:** the capacity limits are 500 bonds, 10,000 ledger rows, 1,000 alerts and 5,000 cached bond rows, with scrolling at p99 100 ms or less (`design/nfr/nfr-design.json`); lists show all rows with a scroll-to-top button at today's sizes (14 to 50 bonds) and switch to a Load More button beyond 100 rows (`app_essentials.html` §16, scroll and lists; for the ledger the requirement WL-H4 says Load More beyond 100 rows, never infinite scroll). No page uses infinite scroll. The behaviour of each list component is not written per row yet.

## 11. Traceability rules

`docs/planning/traceability-matrix.csv` is the one matrix for the whole app: a row for every feature (236) and every requirement — product and data rules (337), non-functional (34), security (20), interfaces (15: the 11 interface requirements IR-001…011 of `docs/planning/interface-requirements.md` and the 4 integration seams IF-EXT-001…004 that realise them) and design constraints (27: DC-001…027 of `docs/planning/design-constraints.md`). `docs/reviews/requirements/gen_traceability.py` rebuilds the descriptive columns from their sources on every run and keeps the evidence columns (Test file, GitHub Issue, Defect, Build/Commit, Test result date) by ID.

- **Status:** Draft, Implemented, Partial, Verified, Deferred, Retired; the check refuses any other value.
- **Who sets Verified:** the Developer as QA lead, in the same pull request that closes the feature's issue, only with the test file and the build or commit it passed on; the check refuses Verified without both. A test that covers the happy path but not every edge case sets Partial with a note, never Verified and never blank.
- **Defects:** a failed test that becomes a bug puts the bug link in Defect and the row moves to Partial; when the bug is closed and the test passes on a named build, the row moves to Verified.
- **Suspect links:** every row's Requirement version is a short fingerprint of its own text (plus the date it changed, where the source has one). When a row is set to Verified, Verified against version records that fingerprint; if the text changes later, the check flags the row as suspect until it is tested again and moved back to Partial or re-verified.
- **Orphan tests:** every test file in the app's test folders (`tests/`, `apps/frontend/test/`, `apps/frontend/integration_test/`, `apps/backend/tests/`) names the matrix row it verifies in its file name or a `traces:` line; the check refuses an orphan. The Flutter template `apps/frontend/test/widget_test.dart` is exempt until the first real widget test replaces it.
- **Where the checks run:** `python3 -B docs/reviews/requirements/gen_traceability.py --check` is run by hand before every merge (it is part of the author's run of every check, which is kept outside the repository); no script or workflow in the repository calls it yet. Adding it to the GitHub workflow needs the Developer's approval (workflows are not changed without it).
- **High risk:** High-risk features, every security requirement and the tier 1 interfaces (IF-EXT-002, IF-EXT-004) are verified by test and by review. Product, data-rule and NFR requirements carry no risk class yet.
- **Releases:** before every release the matrix is reviewed for rows still Draft or Implemented that are meant to ship; the release record states the share of in-scope rows that are Verified and keeps a copy of the matrix at that release.
- **Change requests** list the matrix rows they affect.
- **Regulations:** no legal clause applies (`design/security/security-design.json` regulation check: DPDP Act personal-use exemption, GDPR, PCI DSS, NIS2, CRA, SEBI / RBI rules not applicable), so there are no compliance rows.

## 12. Issues and gate rules

The tracker is GitHub Issues (`docs/adr/0004-requirements-tool.md`). One approved feature spec becomes one issue, from the template `.github/ISSUE_TEMPLATE/feature_request.md`; a defect uses `.github/ISSUE_TEMPLATE/bug_report.md`.

- **Before any issue:** every feature has its FEAT-NNN row, its components, contract operations and tables in the feature map, and its new components flagged.
- **Fields:** type and priority use the repository labels: `type:feature`, `type:bug`; priority Must / Should / Could → `priority:P1` / `priority:P2` / `priority:P3` (P4–P6 are not used for features). The existing `area:*` labels name platforms and kinds of work (android, web, design, docs, tests, config, store), plus two older page labels (watchlist, portfolio); labels for the other pages, risk class, release and owner do not exist — those are fields in the issue body until the Developer creates labels (a change to the GitHub repository).
- **Workflow states:** Ready (definition of ready ticked; spec approved) → In progress (a branch references the issue; matrix row Implemented when the code is merged) → In review (pull request open, second review) → Verified (every acceptance criterion ticked and CI green; the closing pull request sets the matrix row to Verified with the build). A row is Partial while a defect is open.
- **Security:** a vulnerability is reported only through a private GitHub security advisory (`SECURITY.md`), never in a public issue; the feature template asks the security impact question.
- **One issue per feature:** title `[FEAT-NNN] plain description`; the body has the template's sections (user story, numbered acceptance criteria as checkboxes, links, optional implementation notes); work of more than one day is split into checkboxes inside the issue, and a separate issue only when a step can be released on its own. An issue enters Ready only when its definition of ready is ticked.
- **Links:** the issue links its blocking issues as blocked-by, matching the map's Depends On; it names its release or milestone and the NFR, security and interface IDs of its traceability row.
- **Commits and pull requests** name the issue (`#NNN`) and the feature ID; the pull request template asks for both.
- **Closing:** a feature issue is closed only by the pull request whose Feature done list (`.github/pull_request_template.md`) is fully ticked and whose CI is green; that pull request sets the traceability row to Verified with the build. An issue is never closed by a merge that skips the list.
- **Regressions:** a regression reopens the feature issue, or opens a defect that links to it; the traceability row goes back to Partial.
- **Triage:** every 14 days the owner gives each open issue without owner or priority one of both, and closes or updates issues with no change for 90 days. Issues opened before the redesign (for example #338–#340, which still plan a web version and removing data sources the current design keeps) wait for the Developer's decision — closing them changes the GitHub repository.
