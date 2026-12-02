# Glossary (GL) — one plain meaning per term

One Markdown file for the whole app · alphabetical · **located at `docs/planning/glossary.md` per GL.8** · living document, updated in place.

- **Owner (GL.7):** PM — a new term is added the first time it appears in any living doc.
- **Status (GL.6):** every definition starts `draft`; the stakeholder approval pass flips rows to `approved` (none approved yet).
- **Rename rule (GL.9):** any change that renames a term in code, specs, or contracts updates this file **in the same commit** — a merge that renames without touching the glossary fails review.
- **Sweep (GL.10):** quarterly against code, tickets and docs. Last sweep: 2026-11-29 (pre-rebuild). Next due: **2027-02-28**. Additions/removals land in one pass with the date noted.
- **Authority:** if two documents disagree about a term, this file wins; fix the other document (one source — ADR-001).

| Term | Meaning | Aliases | Status | Source |
|---|---|---|---|---|
| About | The app-information page: identity block, version, provenance rows, offline footer and update modal. | about screen | draft | locked about board |
| Accepted (ADR status) | An ADR that is in force; once accepted it is never rewritten — a change makes a new ADR that supersedes it. | — | draft | ADR-001 DOC.3 |
| ADR (Architecture Decision Record) | A numbered, four-section decision record (status · context · decision · consequences). File name NNN-title, number never changes. | Architecture decision record | draft | ADR-001 DOC.3 |
| Alert | A notification row with severity Danger \| Mismatch \| Reminder; dismissed or opened from the alerts feed; 90-day local retention. | — | draft | domain-model v1.1.0 |
| AlertPrefs | User-chosen notification switches stored as key-value pairs; gates which alerts are raised. | — | draft | domain-model v1.1.0 |
| All-sections board | The review deliverable: one row of 412dp phone frames showing a page's full flow side by side (48px gaps). | review board | draft | AGENTS.md design review format (2026-11-25) |
| App Release | A published version of the application distributed through the release channel; the app checks it for updates. | — | draft | domain-model v1.1.0 |
| AppPrefs | User-chosen application settings stored as key-value pairs (hide amounts, biometric, lock timeout). | — | draft | domain-model v1.1.0 |
| Approved (component status) | Stable — use this. Component status vocabulary: approved · experimental · deprecated · removed. | — | draft | app_essentials Essential 16/17 |
| Atom / molecule / organism | Size tiers: smallest unit / small combination / full region — a communication aid for the component inventory. | size class | draft | CI checkpoint (CI-2) |
| Biometric | Face/fingerprint unlock option for the app lock (settings toggle; fallback message when hardware missing). | fingerprint unlock | draft | FEAT-157; settings board |
| Bond | A fixed-income instrument the user holds (watch_state=holding) or watches (watch_state=watching); one row in bonds; identity = id, business key = ISIN. | — | draft | domain-model v1.1.0 |
| BondMaster | Depository reference facts for an ISIN (coupon, rating, issuer type, payout cycle); fetched from NSDL/CDSL, never user-entered. | — | draft | domain-model v1.1.0 |
| Born-JSON | New truth documents are authored as JSON at birth; markdown survives only as loader docs (AGENTS.md, SKILL.md) and legacy migration sources. | — | draft | Global Rule 17 |
| Broker | The platform name attached to a bond position (e.g. Grip, Zerodha); a value on Bond, not an entity of its own. | — | draft | domain-model v1.1.0 |
| Checkpoint (CP1–CP4) | The four per-page verification gates in fixed order: CP1 Feature Inventory · CP2 Component Inventory · CP3 Page Seven Questions · CP4 Component Designs. Each gate = AGY audit → fix REAL → re-audit → PASS (Q11). | CP, gate | draft | AGENTS.md Q11 |
| Component (design system) | A built piece with properties and states; variants are props of ONE component, never copies. | UI component | draft | app_essentials Essential 17 |
| Component Inventory (CI) | Level-2 living document (component-inventory.html): every component with size tier, shared/page-specific, variants, states, new/reused. | CI | draft | CI checkpoint; ADR-003 |
| Contract (L1–L4) | Per-feature interface levels: L1 Front End to Controller · L2 Controller to Service · L3 Service to Repository · L4 Repository to Database; lives in docs/contracts/. | — | draft | ADR-003 |
| Convention | A widely shared expectation that many components follow (distinct from a pattern or a built component). | — | draft | app_essentials Essential 17 |
| Coupon | The interest rate the issuer pays on a bond, shown as a percentage (bond-master fact, fetched not typed). | coupon rate | draft | bond_master; PRD |
| Credit day | Interest credit day of month, integer 1..31. | — | draft | domain-model v1.1.0 |
| Danger | The worst status tier / alert severity: missed payment or rating downgrade; always rendered with colour AND text. | critical, severe | draft | 4-tier status; severity order |
| Dashboard | The home destination: KPI pair, status chips, holding cards, with Returns History and Cashflow as its windows. | home screen | draft | locked dashboard board |
| Depository | NSDL and CDSL — the external registries the app fetches instrument facts from; data is cached, never user-entered. | NSDL, CDSL | draft | domain-model; FEAT-009/103 |
| Deprecated (component status) | Do not use — see the migration note; removal follows a published migration path and a deprecation period. | — | draft | app_essentials Essential 16 |
| design bucket (Q13) | Everything the product looks like (screens, boards, themes, visuals) — changes ONLY via Stitch, never hand-edited. | visual design | draft | Q13 edit-channel rule |
| Design system (Stitch) | A named token/style asset in the Stitch project; screens regenerate against it. | token system | draft | Stitch design-systems; android-application-design skill |
| DOC.1–DOC.17 | The documentation standard's numbered rules (entry point, grouping, ADR format, gates, ownership, growth watch…). | — | draft | docs/INDEX.json; ADR-001 |
| Empty-state-first | Every page design starts from the empty/first-open state (zeroed stats, form hidden until trigger); content is added on top. | zero-state-first | draft | AGENTS.md (developer 2026-11-25) |
| Essentials (E0–E17) | The app-wide standards documents (layout language, components, tokens, patterns, governance). | design system docs | draft | app_essentials |
| FAB | The floating action button (56px, accent #28595B, right:16 bottom:104) that opens the page's create flow. | floating button | draft | app_frame contract; AF-A7 |
| FCM (Feature-Component Map) | Level-3A living document (feature-component-map.csv): one row per feature with components, API endpoint, DB tables, depends-on, why, build order and status. | feature-component map | draft | FCM.1 checkpoint; ADR-003 |
| FEAT-NNN | The global feature ID (e.g. FEAT-015), allocated only in the feature inventory and referenced identically by FCM, RTM, PRD and tests. Historical legacy page IDs (watchlist A1–H7, goals G01–G36) were retired from living columns on 2026-12-02. | feature ID | draft | ADR-003; feature-inventory.html |
| Feature | A distinct capability a user can exercise that ships independently and delivers value; small and testable; includes hidden states (loading/empty/error). | — | draft | FI checkpoint |
| Feature Inventory (FI) | Level-1 living document (feature-inventory.html): the ONE place FEAT-NNN IDs are allocated; every other doc references IDs that exist here. | FI | draft | FI.1 checkpoint; ADR-003 |
| Feature spec | Per-feature specification artifact; IDs (FEAT-NNN) live in the feature inventory and global PRD (docs/features/ corpus retired 2026-12-02, git history kept). | spec | draft | ADR-003 |
| First-open state | A page's initial state with zero data: default tab, zeroed stats, empty placeholder, primary form hidden until its trigger. | empty-first, initial state | draft | watchlist/goals locked boards |
| Flow | A sequence of screens the user moves through to complete a job. | user journey | draft | app_essentials Essential 17 |
| Global RTM | The requirements-axis traceability (dk_bond_tracker_global_rtm JSON): requirement to test-case bindings with zero-uncovered coverage. | requirement RTM | draft | global PRD/RTM suite |
| Goal | A savings target with monthly amount and date range; target and months are derived read-only; invested/returns derive from portfolio. | — | draft | domain-model v1.1.0 |
| Goal lifecycle | Active → Achieved (automatic at target) or Archived (user); no delete path in the domain; portfolio and linked bonds never affected. | — | draft | domain-model v1.1.0 |
| Google Drive Backup | An encrypted snapshot of the ledger pushed to the user's Google Drive; owned by Google Drive, never stored locally as a file surface. | — | draft | domain-model v1.1.0 |
| Grandfather | An existing document keeps its current home until the developer orders migration (DOC.15: move + update links in one commit + log). | — | draft | ADR-001/002 |
| Hide amounts | Privacy toggle masking all Money values (masked display only); does not change stored values. | — | draft | domain-model v1.1.0 |
| Hold | Legacy workflow verb for taking a position — superseded by Move to Portfolio in current flows. | take position | draft | FI history |
| Holding | A Bond with watch_state='holding'; appears in portfolio with invested/returns derivations. | — | draft | domain-model v1.1.0 |
| ISIN | 12-character uppercase alphanumeric instrument code; unique per bond; normalized to uppercase before validation. | — | draft | domain-model v1.1.0 |
| Kit (shared component kit) | The 40-type reusable component registry used across at least 2 pages (app_components.html); promoted only after use in a second place. | component registry | draft | app_essentials Essential 16 |
| KITnn | Kit registry number (e.g. KIT33 = segmented control) cited in component inventories and maps. | kit ID | draft | app_components kit registry |
| Legacy ID | A historical page-local feature ID (watchlist A1–H7, goals G01–G36); retired from living-doc columns 2026-12-02 — retained only in git history and this definition. | page-local ID | draft | ADR-003; FI history |
| Living document | A document updated in place (never versioned copies); the four planning docs are living. | — | draft | ADR-003 |
| Local-first | All domain data lives in on-device SQLite; no export/CSV surfaces; no factory reset; backup via Google Drive only. | — | draft | domain-model v1.1.0 |
| Locked design | The developer has approved a design; locked screens are read-only references, edited only through the Stitch pipeline (LOCKED also names the Stitch edit-policy tag). | LOCKED, lock | draft | STITCH_LOCK_REGISTRY |
| Match (search) | A search hit across the local ledger, depository cache or goals; shown as N matches found with an INDEXED chip. | search hit | draft | locked search board; FEAT-192 |
| Matured | Status tier: past the maturity date; final tier before archived or sold handling. | matured | draft | 4-tier status |
| Maturing | Status tier: approaching the maturity date; amber-coded in the 4-tier pill set. | approaching maturity | draft | 4-tier status |
| Maturity | The date a bond ends; drives Matured status and the countdown display. | maturity date | draft | bonds.maturity_date; PRD |
| MINOR | Audit finding severity: noted, accepted as-is — does not block PASS. | finding severity | draft | Q11 addendum |
| Mirror | A derived view (docs page, registry view) that reflects a source; when they disagree, fix the mirror, never the source. | — | draft | ADR-001; app_essentials governance |
| Mismatch | Alert severity for a rating disagreement (e.g. Rating Mismatch); ordered between Danger and reminders. | rating mismatch | draft | severity order; FEAT-184 |
| Monthly amount | The rupee amount the user commits per month to a Goal; the only money input on the goal form (target derives from it). | goal contribution | draft | domain-model; FEAT-060/062 |
| Months signal | Exactly one per goal card: green X/Y on-track or red N months missed; negative wins until resolved. | — | draft | domain-model v1.1.0 |
| NCD | Non-Convertible Debenture — a debt instrument type the app tracks (issuer_type = ncd). | non-convertible debenture | draft | bond_master issuer_type |
| Nordic Mist | The PRIMARY theme (light family star): bg #EFF2F5 · accent #28595B · ink #18212C · border #CFD7E2; the single focused base until the developer confirms it complete (Q12). | Nordic Mist Light, primary theme | draft | foundations/themes.md; Q12 NAMED BASE |
| On-going | Status tier: active and paying; the default tier for a new bond. | active, running | draft | 4-tier status |
| One-source rule | One source of truth per design decision; no reconciliation copies. | SSOT | draft | app_essentials Essential 17 |
| Page-specific component | Built with its page (not reused); flagged NEW when not yet in the design system. | local component | draft | CI checkpoint (CI-3) |
| Pattern | A reusable recipe for a recurring problem (when to use, a11y, resize) — not a component until it recurs in more than one place with the same requirements. | — | draft | app_essentials Essential 17 |
| Payment | One monthly payout line on a bond's ledger (amount, paid flag, TDS flag); unique per bond and month. | payout entry, ledger row, PaymentLedgerEntry | draft | domain-model; payment_ledger |
| PaymentLedgerEntry | One monthly payout record for a Bond (month, amount, paid flag, TDS flag); unique per (bond, month). | Payment, payout entry | draft | domain-model v1.1.0 |
| Payout | Cash the bond pays the user in a cycle (interest); shown in Next Payout, cashflow and returns views. | interest payout | draft | PRD; locked boards |
| Portfolio | The destination listing holdings and payouts (two tabs), with cashflow matrix and payment edit. | holdings screen | draft | locked portfolio board |
| PSRS | Product/software requirements suite (born-JSON: prd + requirements + acceptance + tests + bindings), one file per initiative in docs/requirements/. | requirements suite | draft | Global Rule 17 |
| Q11 loop | One track at a time: work → AGY audit → fix REALs → re-audit → PASS → next; minors accepted as-is (audit-efficiency addendum). | — | draft | AGENTS.md Q11 |
| Q1–Q14 | Project workflow rules in the root AGENTS.md (worktree-per-issue, merge approval, edit-channel Q13, holds Q14…). | workflow rules | draft | AGENTS.md |
| Rating | Credit quality grade on a bond (e.g. AAA, AA) with its agency (CRISIL/ICRA); fetched from the depository. | credit rating | draft | bond_master; FEAT-102 |
| REAL | Audit finding severity: must be fixed before the gate can PASS. | finding severity | draft | Q11 addendum |
| Recent search | A query the user previously ran, shown when search opens; clearable; max 20 entries. | search history, RecentSearch | draft | domain-model; FEAT-190 |
| RecentSearch | A query the user previously ran, shown in search history; clearable by the user. | recent search | draft | domain-model v1.1.0 |
| Reference bucket (Q13) | Non-visual material (feature lists, inventories, maps, specs, audit reports, notes) — direct file edit allowed. | reference material | draft | Q13 edit-channel rule |
| RTM (planning) | Level-3B living document (traceability-matrix.csv): one row per feature linking it to its evidence — GitHub issue, test file, status, defect, owner, build and notes. | traceability matrix | draft | RTM.1 checkpoint |
| Search | The destination for querying bonds, ISINs and goals across local data plus the depository cache. | query screen | draft | locked search board |
| Settings | The configuration destination: overview rows plus Privacy, Notifications, Data & Backup subscreens. | config screen | draft | locked settings board |
| Seven Questions | The 7-question design checklist: 1 DATA · 2 ACTIONS · 3 STATES · 4 SCROLL · 5 RULES · 6 CONNECTION · 7 SCREENS — applied to pages (CP3) and components (CP4). Loading rule: never show a spinner where a skeleton would work. | 7Q | draft | watchlist/goals seven-questions boards |
| Severity order | Danger > Rating Mismatch > payout reminders; ties newest-first. | — | draft | domain-model v1.1.0 |
| Shared component | Reused on at least 2 pages as the same component: identical tokens and behaviour, page content arrives via props (props in, callbacks out, no store coupling). | common component | draft | CI invariant; Essential 16 |
| Status lifecycle (documents) | created → reviewed → approved → locked → archived. | document states | draft | Global store layer checklists |
| Stitch | The design tool (project 16804812002355326779): the ONLY channel for design changes (edit screen / design-system / generate), export via stitch download. | design tool | draft | Q13; android-application-design skill |
| Superseded | Replaced by a newer record (ADR status or document state); history is never deleted. | retired, replaced | draft | ADR-001 DOC.3/DOC.7 |
| Sync | A manual refresh that fetches latest data; shows Synced/Idle (accent + time), Syncing, or failure-red until the next success. | refresh, manual sync | draft | AF-A1..A4; app_frame contract |
| Target amount | monthly_amount x total_months — computed, never typed. | — | draft | domain-model v1.1.0 |
| TDS | Tax deducted at source applied to interest only — never to principal; boolean per ledger entry. | — | draft | domain-model v1.1.0 |
| Template | A page-level arrangement of sections and regions; not a single component. | layout template | draft | app_essentials Essential 17 |
| Token | A named visual value (colour, radius, type) used once and referenced everywhere; a token change is a behaviour change (review like code). | design token | draft | app_essentials Essential 16 |
| Traceability | The computed feature to requirement to test linkage (RTM/FCM), never hand-waved. | — | draft | Global Rule 17 |
| Variant | A prop of ONE component (e.g. variant=primary) — never a copied component. | prop | draft | CI checkpoint (CI-4) |
| Watchlist (holding set) | The set of Bonds with watch_state=watching — the domain sense of the word (distinct from the Watchlist page). Candidates are never auto-promoted to holdings. | Watchlist domain, watch candidates | draft | domain-model v1.1.0 |
| Watchlist (page) | The watchlist destination screen: candidates, compare, Move flow; its all-sections board is the locked layout truth. | — | draft | planning docs; registry |
| Yield | Annualised return percentage on a position or candidate (e.g. 9.60% p.a.). | return rate, p.a. | draft | watchlist/search boards |

