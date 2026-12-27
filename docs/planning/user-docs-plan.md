# User docs plan — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.1-dev.2+rating-ce · 2026-12-26 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer (owns the user-docs set, as for the glossary); written by Claude |
| Describes | app version 1 (the first release). Every article names the app version it describes |
| Standards | ISO/IEC/IEEE 26514 (user docs), 26515 (docs in agile work), Diátaxis (four doc types), ISO 24495-1 (plain language), WCAG 2.2 AA |
| Check | `python3 -B docs/reviews/requirements/check_user_docs.py` (runs before every merge) |

The user docs are written **per release, as features ship**. Before implementation this plan fixes who reads them, which articles exist, how they are written, checked and published. No article is written ahead of the build, because every numbered step must be run on the release build first (rule Q4).

## 1. Audience

| Who | Tasks | Skill | Language and access |
|---|---|---|---|
| The owner: the one and only user (`docs/planning/stakeholders.md`) | add bonds to watch, move a bought bond to Portfolio, record payouts and TDS, follow goals, read alerts, keep the data safe (app lock, Google Drive backup) | knows Indian bonds (ISIN, coupon, TDS, rating); uses an Android phone daily; not a developer | English (en-IN formats: ₹ 1,00,000, 15 Nov 2024); large text and TalkBack must work (NFR accessibility) |

There is no administrator, no second role and no public API (the engine listens only on the phone's loopback), so there is no admin guide and no developer guide; the former `admin/` folder is removed.

## 2. Docs as code

- Articles live in this repository under `docs/user/`, one Markdown file each, and change through the same pull request and review as the code. A feature pull request that changes what the user sees changes its article in the same pull request (`.github/pull_request_template.md`: "docs updated in the same change").
- `check_user_docs.py` checks every article (section 9).
- The release workflow publishes the articles of the release with the GitHub Release (section 5).

## 3. Four doc types and where they live

One type per article (Diátaxis). The navigation follows the types and the main tasks:

| Folder | Type | Answers |
|---|---|---|
| `tutorials/` | getting started | "Show me the first steps" — 3 to 5 guides, first value in under 10 minutes |
| `how-to/` | how-to | "How do I …?" — one task per article, title starts with "How to" |
| `reference/` | reference | "What does this setting / limit / message mean?" — tables for lookup |
| `explanation/` | explanation | "Why does the app work this way?" — one idea per article |

`docs/user/index.md` (written with the first article) lists every article by type and task. Search: GitHub's repository search over `docs/user/`; the app itself sends nothing and has no search analytics (ADR-OBS-0001).

## 4. Writing rules (one style guide for docs and screens)

- The screens' writing guide is the style guide for docs too: `design/frontend/stitch/confirmed/essentials/app_essentials.html` section 9 (voice, buttons, errors, forms, formats), the word list in `docs/reviews/fe-design/screen-texts.proposed.json` and the user-facing terms of `docs/planning/glossary.md`. One word for one thing: Sync for your bonds, Fetch for one ISIN, Remove for a watched bond, Save payment, Move to Portfolio.
- Plain language (ISO 24495-1): short sentences, active voice, one idea per paragraph; numbered steps, each with what the owner sees after it.
- Amounts and dates as on the screens: ₹ followed by a space and Indian grouping (₹ 1,00,000); dates 15 Nov 2024.
- The only share to describe is the one of a watched bond (FE-D-35); say that amounts, quantity and note are never in it. Never describe another share, export or send action; the only copy of the data that leaves the phone is the owner's Google Drive backup (FE-S-06).
- COMING SOON features are named as such and never described as working.

## 5. Docs ship with the release

- The articles of a feature are merged in the same pull request as the feature, so they reach `feat` together.
- Every release has one user-facing summary built from the release notes template (`docs/release_note_template.json`): New, Improved, Fixed, Removed, in the owner's words, never commit messages. It is published in the GitHub Release body with the APK and its SHA-256 (`design/deployment/deployment-design.json`).
- Removed or changed behaviour gets a note with the date and what to do (template section `changes_to_know`).
- Each article states `App version: X.Y.Z`. Older articles stay in git history under the release tag of their version, so the owner of an older app can read the matching docs from that tag.
- There is no Play store listing: the APK is published on GitHub Releases only, so store screenshots and "What's new" do not apply. If the app ever goes to the Play store, the listing must match the release notes.

## 6. Planned articles (from the feature list)

### Getting started (tutorials) — 5 guides
| # | Guide | Ends with |
|---|---|---|
| T1 | First start: set the app lock and look around | the Dashboard is open; the app asks for the lock after the chosen timeout |
| T2 | Watch your first bond: Fetch an ISIN and save it | the bond is on the Watchlist with its facts and source date |
| T3 | You bought it: Move to Portfolio | the bond is a holding (On-going) with its payout months |
| T4 | Record your first payout | the month shows Paid with the amount, TDS and total reconciled |
| T5 | Keep your data safe: connect the Google Drive backup | Settings › Data and backup shows the last backup time (when backup ships, SEC-P7) |

### How-to — one per core task
How to add a bond to the Watchlist · How to Fetch the facts of one ISIN · How to set a target and a broker for a watched bond · How to correct a fetched fact with an own value · How to read the messages under Rating (lowered, below the first rating, the early warning, agencies differ, raised, the window Rating history; a part of the Fetch page, written when FEAT-240 is built) · How to read what stands behind a bond (the box Security and More; a part of the Fetch page, written when FEAT-240 is built) · How to change a watched bond after saving · How to Remove a watched bond · How to Move a bond to Portfolio · How to record a payout (Save payment) · How to record an early exit · How to read the payout matrix · How to Sync your bonds · How to see a bond's history · How to create a goal and link bonds · How to archive a goal · How to read and clear alerts · How to search for a bond, ISIN or goal · How to hide amounts · How to set the app lock and biometric lock · How to turn on email alerts (Gmail) · How to back up to Google Drive · How to check for a new app version · How to send feedback.

### Troubleshooting — from the real messages
One article per message of `docs/reviews/fe-design/screen-texts.proposed.json` › error_messages (20), starting from the exact text the owner sees, then numbered recovery steps. First: "This company already has an active bond", "This month is already recorded", "This is above your limit for one company", "You synced a moment ago", "Bond websites down. Tap Fetch again in 45 seconds." (with what the ring in the Fetch button means), "The source did not answer", "You are offline", "Something in the app failed". The questions the owner sends through Feedback most often become articles first.

### Reference — for lookup, in tables
- Settings: every row of Settings (`ST-*` requirements) with its default (ST-X4) and what it changes; COMING SOON rows marked.
- Limits and rules: one bought bond per company; before that the same ISIN once per broker on the Watchlist (DBC-01); a Move keeps only the bought entry (DBC-10), the company limit ₹ 1,00,000 plus ₹ 5,000 (DBC-05..08), whole units (DBC-33), everything on the Watchlist can be changed and deleted, but saved payments, moves and purchases are never changed (DBC-24), Expected Yield 0 to 100, quantity 1 to 1,00,00,000, broker at most 60 characters, alert history kept 90 days by default (an owner setting, 1 to 365 days), no automatic deletion in version 1 (DBC-11).
- Roles: one owner; no accounts, no other users.
- Data kept and deleted (DBC-32, DBC-49): a bond in the Portfolio is kept for good; a bond on the Watchlist until its last entry is removed; a bond only looked up for 24 hours; the safety copy the app makes before an update of its database for 30 days. The text stands in `docs/specs/FEAT-237.md` §11; no new words on any screen.
- Messages: the 20 messages with their meaning.
- Accessibility: what the app supports (TalkBack, large text, 48 px touch targets, no colour-only meaning).

### Explanation — one per core idea (glossary user-facing terms)
Watchlist and Portfolio · Ratings: why agencies differ, what Lowered, Raised, First rating, First known, Withdrawn, Rating watch and Extra support (CE) mean, and which two questions decide between red and green before buying · Secured and Unsecured: Pledged assets, Asset cover (what the green, orange and red tag, Cover not known and Low asset cover mean) and Principal, and why a secured bond can still lose money · Holding states (Danger with its reason, Maturing, On-going, Matured) · Payouts and their states (Due, Scheduled, Current, Paid) · TDS and the reconciled total · Sync and Fetch, and where the facts come from (sources and as-of dates) · Why a saved payment cannot be changed · Move to Portfolio is one-way · Goals and Saved so far · COMING SOON · Why nothing is ever shared, and what the backup is.

## 7. Legal and security information

- Privacy statement: in the app (Settings › Privacy statement, ST-O3) and as `reference/privacy.md`. It gets a line about the report of a failed Fetch when that feature is built — later, FEAT-241: only on a tap, content shown first, no amounts and no holdings (proposal, to be discussed).
- Licence (About › License) and source code link (About › Source code).
- Support contact: the in-app Feedback page (About › Feedback); security reports: `SECURITY.md` (private advisory).
- Accessibility statement: `reference/accessibility.md` (WCAG 2.2 AA adopted voluntarily; European Accessibility Act does not apply, `docs/planning/problem.md`).
- Support period and secure use: the latest release is supported (`SECURITY.md`); secure-use settings (app lock, biometric lock, hide amounts, backup) in the Settings reference. The EU Cyber Resilience Act does not apply (`problem.md`); the same facts are written anyway.

## 8. Quality rules

| # | Rule |
|---|---|
| Q1 | Plain language and glossary words (section 4); checked by `check_user_docs.py` (deprecated and retired words refused) |
| Q2 | Accessible docs: Markdown headings in order, every image has alt text, no PDF; the reference page describes the app's accessibility features |
| Q3 | One language: English. The app is English only (`design/nfr/nfr-design.json` i18n), so no translation and no second-linguist review |
| Q4 | Every numbered procedure is run on the release build before the article is merged; the article records `Steps tested on: X.Y.Z` |
| Q5 | In-app help links: the locked screens have no help entry; a help link per screen needs a front-end decision (post-v1 list) |
| Q6 | No videos in version 1; any later video has captions and a transcript |
| Q7 | Feedback: each article ends with "Did this help? Tell us in the app: About › Feedback" (the app's only channel; nothing is collected from the docs) |
| Q8 | Known issues: `reference/known-issues.md` lists every known problem with its workaround and error text (the owner is also support) |

## 9. Article format (checked)

Every article starts with this table:

```
| | |
|---|---|
| Type | tutorial · how-to · reference · explanation (the folder's type) |
| App version | 1.0.0 |
| Steps tested on | 1.0.0 (tutorials and how-to only) |
| Owner | the Developer |
| Last checked | 2027-01-31 |
```

Screenshots live next to the article and carry the app version in the file name (`move-to-portfolio-v1.0.0.png`); a release that changes a screen replaces its screenshots in the same pull request.

## 10. Keeping the docs true

- Owner: the Developer, named here and in the glossary.
- Feedback loop: a Feedback message without a matching article becomes a GitHub issue labelled `type:docs` (and `area:docs`) and gets an article within the next release.
- Every 90 days, with the glossary sweep, articles that no longer match the app are fixed or retired (`Last checked` updated).
- Docs search gaps are not tracked: the docs have no search analytics and the app sends nothing (ADR-OBS-0001).
- Watched mistakes: articles that describe screens instead of tasks; a new screen without its article; images without alt text; a store listing that shows an older app (not used now).

## 11. Gate

- Entry: the feature list is approved (`docs/planning/feature-inventory.csv`, PROVISIONAL until step 6.2).
- Exit, per release: the articles of the release are merged, the release notes are published in the GitHub Release and link to `docs/user/index.md`.
