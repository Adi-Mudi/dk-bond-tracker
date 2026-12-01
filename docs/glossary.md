# Glossary

One authoritative definition per term · alphabetical · sourced from the official standard only (no invented meanings) · living document, updated in place · 2026-11-29.
If two documents disagree about a term, this file (and the source it cites) wins; fix the other document (one source, no reconciliation — ADR-001).

| Term | Meaning | Source |
|---|---|---|
| Accepted (ADR status) | An ADR that is in force; once accepted it is never rewritten — a change makes a new ADR that supersedes it. | ADR-001 DOC.3 |
| ADR (Architecture Decision Record) | A numbered, four-section decision record (status · context · decision · consequences). File name `NNN-title`, number never changes. | ADR-001 DOC.3 |
| All-sections board | The review deliverable: one row of 412dp phone frames showing a page's full flow side by side (48px gaps). | AGENTS.md design review format (2026-11-25) |
| Approved (component status) | Stable — use this. Component status vocabulary: approved · experimental · deprecated · removed. | app_essentials Essential 16/17 |
| Atom / molecule / organism | Size tiers: smallest unit / small combination / full region — a communication aid for component inventory. | Component inventory standard (CI checkpoint 2) |
| Born-JSON | New truth documents are authored as JSON at birth; markdown survives only as loader docs (AGENTS.md, SKILL.md) and legacy migration sources. | Global Rule 17 |
| Checkpoint (CP1–CP4) | The four per-page verification gates, in fixed order and fixed names: **CP1 Feature Inventory** (every feature, stable ID + user→outcome sentence) · **CP2 Component Inventory** (every component: size tier, shared/page-specific, states+edges, NEW flags) · **CP3 Page Seven Questions** (page answers exactly 7: DATA · ACTIONS · STATES · SCROLL · RULES · CONNECTION · SCREENS) · **CP4 Component Designs** (each component × the same 7 questions + GESTURE RULES + NESTING RULE). Each gate = AGY audit → fix REAL → re-audit → PASS (Q11). | AGENTS.md Q11; watchlist/goals checkpoint audits |
| Component (design system) | A built piece with properties and states; variants are props of ONE component, never copies. | app_essentials Essential 17 vocabulary |
| Component Inventory (CI) | Level-2 living document: every component with size tier, reuse scope (shared vs page-specific), flags and states. | ADR-003 |
| Contract (L1–L4) | Per-feature interface levels: L1 Front End↔Controller · L2 Controller↔Service · L3 Service↔Repository · L4 Repository↔Database; lives in `docs/contracts/`. | ADR-003 |
| Convention vs pattern vs component | Convention = widely shared expectation; pattern = reusable recipe with context; component = built piece; template = page-level arrangement; flow = sequence of screens. | app_essentials Essential 17 |
| CP (checkpoint) | See Checkpoint. | Q11 |
| Deprecated (component status) | Do not use — see the migration note; removal follows a published migration path and a deprecation period. | app_essentials Essential 16 |
| design bucket (Q13) | Everything the product looks like (screens, boards, themes, visuals) — changes ONLY via Stitch, never hand-edited. | Q13 edit-channel rule |
| Design system (Stitch) | A named token/style asset in the Stitch project (e.g. "DK Bond Tracker — Nordic Mist (Primary)"); screens regenerate against it. | Stitch design-systems list; android-application-design skill |
| DOC.1–DOC.17 | The documentation standard's numbered rules (entry point, grouping, ADR format, gates, ownership, growth watch…). | docs/INDEX.json; ADR-001 |
| Empty-state-first | Every page design starts from the empty/first-open state (zeroed stats, form hidden until +); content is added on top. | AGENTS.md (developer 2026-11-25) |
| Essentials (E0–E17) | The app-wide standards documents (layout language, components, tokens, patterns & governance…). | app_essentials |
| FCM (Feature-Component Map) | Level-3A living document: feature → the components it is built from. | ADR-003 |
| FEAT-NNN | The global feature ID (e.g. FEAT-015), allocated only in the FI, referenced identically by FCM, RTM and specs. Legacy page IDs (watchlist A1–H7, goals G01–G36) stay as mapping columns. | ADR-003 |
| Feature | A distinct capability a user can exercise that ships independently and delivers value; small and testable; includes hidden states (loading/empty/error). | FI checkpoint standard |
| Feature Inventory (FI) | Level-1 living document: the ONE place `FEAT-NNN` IDs are allocated; every other doc references IDs that exist here. | ADR-003 |
| Feature spec | Per-feature specification artifact type; IDs (FEAT-NNN) live in the planning Feature Inventory and RTM (docs/features/ reserved, empty as of 2026-12-01). | ADR-003 |
| First-open state | A page's initial state with zero data: LEDGER default, zeroed stats, empty placeholder, form hidden until FAB/tab. | watchlist/goals locked boards |
| Grandfather | An existing document keeps its current home until the developer orders migration (DOC.15: move + update links in one commit + log). | ADR-001/002 |
| Kit (shared component kit) | The40-type reusable component registry used across ≥2 pages (`app_components.html`); promoted only after use in a second place. | app_essentials Essential 16 |
| KITnn | Kit registry number (e.g. KIT33 = segmented control) cited in component inventories and maps. | app_components kit registry |
| Legacy ID | A page-local feature ID (watchlist `A1–H7`, goals `G01–G36`) kept as a mapping column beside the FEAT ID. | ADR-003; FI |
| Living document | A document updated in place (never versioned copies): the four planning docs are living. | ADR-003 |
| Lock / LOCKED | The developer has approved a design; locked screens are read-only references, edited only through the Stitch pipeline. | STITCH_LOCK_REGISTRY |
| Mirror vs source | A mirror (docs page, registry view) reflects the source; when they disagree, fix the mirror. | ADR-001; app_essentials governance |
| Nordic Mist | The PRIMARY theme (light family ★): bg #EFF2F5 · primary #28595B · ink #18212C…; the single focused base until the developer confirms it complete. | foundations/themes.md; Q12 NAMED BASE |
| One-source rule | One source of truth per design decision; no reconciliation copies. | app_essentials Essential 17 |
| Page-specific component | Built with its page (not reused); flagged NEW when not yet in the design system. | CI checkpoint 3 |
| Pattern | A reusable recipe for a recurring problem (when to use, a11y, resize) — not a component until it recurs in >1 place with the same requirements. | app_essentials Essential 17 |
| PSRS | Product/software requirements suite (born-JSON: prd + requirements + acceptance + tests + bindings), one file per initiative in `docs/requirements/`. | Global Rule 17; docs/requirements/ |
| Q11 loop | One track at a time: work → AGY audit → fix REALs → re-audit → PASS → next; minors accepted as-is (audit-efficiency addendum). | AGENTS.md Q11 |
| Q1–Q14 | Project workflow rules in the root AGENTS.md (worktree-per-issue, merge approval, edit-channel Q13, holds Q14…). | AGENTS.md |
| REAL / MINOR | Audit finding severity: REAL = must fix before PASS; MINOR = noted, accepted as-is. | Q11 addendum; audit reports |
| Reference bucket (Q13) | Non-visual material (feature lists, inventories, maps, specs, audit reports, notes) — direct file edit allowed. | Q13 edit-channel rule |
| RTM (Traceability Matrix) | Level-3B living document: feature → requirement (shall) → acceptance check, with release phase. | ADR-003 |
| Seven Questions | The7-question design checklist: **1 DATA · 2 ACTIONS · 3 STATES · 4 SCROLL · 5 RULES · 6 CONNECTION · 7 SCREENS** — applied to the whole page (CP3) and to every component (CP4). Loading pattern rule: never show a spinner where a skeleton would work. | watchlist_seven_questions.html; goals7Q standard |
| Shared component | Reused on ≥2 pages, looks/behaves IDENTICALLY everywhere; props in · callbacks out · no store coupling. | CI invariant; Essential 16 |
| Status lifecycle (documents) | created → reviewed → approved → locked → archived. | Global store layer checklists |
| Stitch | The design tool (project `16804812002355326779`): the ONLY channel for design changes (edit screen / design-system / generate), export via `stitch download`. | Q13; android-application-design skill |
| Superseded | Replaced by a newer record (ADR status or document state); history is never deleted. | ADR-001 DOC.3/DOC.7 |
| Token | A named visual value (colour, radius, type) used once and referenced everywhere; token change = behaviour change (review like code). | app_essentials Essential 16 |
| Traceability | The computed feature↔requirement↔test linkage (RTM/FCM), never hand-waved. | Global Rule 17 (RTM) |
| Variant | A prop of ONE component (e.g. variant=primary) — never a copied component. | CI checkpoint 4; Essential 17 |
| Watchlist (page) | First fully checkpointed page under the loop: CP1–CP4 all PASS; its all-sections board is the locked layout truth. | planning docs; registry |
