# Feature specs — template and rules

| | |
|---|---|
| Template version | 1.0.0 · 2026-12-19 · PROVISIONAL (approved with the requirements baseline at step 4.3; final signature at step 6.2) |
| Owner | the PM (Claude) keeps the template; the Developer approves every change to it |
| Checklist | `tools/workshop-kit/checklists/04_requirements/08_feature-spec.json` (once per project; this file is its output) |
| Scaffold | `python3 -B docs/reviews/requirements/gen_feature_spec.py FEAT-NNN` writes a new spec with the header and §11 filled from the locked sources |
| Lint | `python3 -B docs/reviews/requirements/check_feature_specs.py` — 0 errors before any review |

A feature of size S (column Size in `docs/planning/feature-inventory.json`; limits in `tools/workshop-kit/sequence/implementation-flow-checklist.json`, `sizeTiers`) has no spec: its criterion and its test stand in its issue and in its row of the traceability matrix (Developer 2026-12-26).

The small features of the Watchlist page share four short specs in `docs/planning/watchlist-*.md`, one for each group: criteria and test cases in tables, no 13 sections (order of 2026-12-27, FE-D-34). Each of their test cases has a test with its number, and each test its row; no check reads these four files yet.

This folder holds one feature spec per feature, `docs/specs/FEAT-NNN.json`, read by people and by AI agents. A spec is written in the feature loop: after the Design Gate, before the feature's handoff checklist (requirements checklist 09) and before any code. A template change follows the same rule as any baseline change: a change request, a new template version, approval by the Developer.

## 1. Rules

1. **One file per feature.** The file name is the feature code, `FEAT-NNN.md`, exactly as in `docs/planning/feature-inventory.json` (the one registry of codes) and the traceability matrix. The name never changes.
2. **Codes are permanent.** A code is taken from the registry, never typed from memory. It never changes and is never reused. A dropped feature keeps its row and its spec with status Retired; its spec moves to `docs/archive/specs/`.
3. **Code and title together.** Every place that names a feature writes the code and its plain title side by side (`FEAT-009 ISIN lookup + Fetch`). Other documents point to the spec by code; they never copy its goal or criteria.
4. **The code travels.** The contract names the feature in `x-feature-ids` on each operation; test files carry the code in their name or first line; every commit that changes the feature names the code in its message.
5. **Fixed structure.** The metadata header and the 13 body sections below, in this order, with these headings. A section that does not apply says "none" with the reason; no section is left out or empty.
6. **Glossary words only.** Domain words are terms of `docs/planning/glossary.json`. A new term is added to the glossary in the same change.
7. **Linked, not copied.** Contract operations, tables, NFR, security, interface and constraint rows are named by their ID and linked; their text is not pasted into the spec.
8. **No vague words.** The lint refuses the words in its `BANNED` list (for example fast, easy, user-friendly, appropriate, etc., TBD). Numbers carry units.
9. **AI drafts are marked.** The header field "Drafted by" says when AI tools drafted the spec; the author checks every section before review.
10. **Two passes.** Pass 1 = header, §1 and §11. The Developer (product owner and tech lead) approves the outline and the date goes in §13. Only then are §2–§10 and §12 written (pass 2). The lint fails a spec whose pass 2 sections hold content while its outline approval is missing.
11. **Content hash.** The header carries the SHA-256 of the body (everything after the header table). The lint recomputes it, so an edit without a new version is caught.
12. **System features** (no screen: jobs, the engine) name the system actor and the trigger in the user story instead of a user role.
13. **Two reading tests in every review (§10).** Stranger test: a person who was in no planning talk reads the goal and can say when the feature is finished. Completeness test: a developer or agent who has never seen this codebase can build the feature from the spec and pass every criterion without asking a question. A spec that fails either test is not approved.
14. **Base first, then code.** The first code of a feature comes in a later commit than the approval of its spec (Status Approved), and only while all ten areas of `docs/reviews/design-gate/design-gate.json`, the requirements and `docs/build/foundation.json` say Frozen. `config/scripts/check_tracking.py` refuses anything else and names what is missing. Features that had begun on 2026-12-31 stand in `docs/build/tracking-baseline.json` (Developer 2026-12-31).

## 2. Metadata header

A table with these rows, in this order:

| Field | Meaning |
|---|---|
| Feature | `FEAT-NNN` and the plain title, exactly as in the feature inventory |
| Spec version | `MAJOR.MINOR.PATCH`; 0.x while Draft; a change after approval raises it |
| Status | Draft-outline · Draft · In review · Approved · Verified · Deprecated · Superseded · Retired |
| Template | the template version this spec follows |
| User story | As the owner (or the system actor and its trigger), I want …, so that … |
| Page and design | the page and the locked board folder (`design/frontend/stitch/confirmed/…`), the components by ID and name |
| Contract | each operation by `operationId`, method and path, linked to `contracts/openapi.yaml` |
| Tables | each table with its CRUD letters, linked to the locked schema |
| Glossary terms | the glossary terms the spec uses |
| NFR · Security · Interface · Constraints | the IDs that apply (derived by the rules in §4 of this file, checked by the author) |
| Priority · Size · Risk class · Release slice | from the feature inventory |
| Feature flag | from the feature inventory; name and default when yes |
| Owner | the person who keeps the spec current |
| Drafted by | who drafted it, and whether AI tools were used |
| Outline approval | the approver and the date of the pass 1 approval, or "pending" |
| Reviewer | the named reviewers (never the author) and the date they confirmed every requirement passes the testable, unambiguous and complete gates, or "pending" |
| Content hash | SHA-256 of the body |

## 3. Body sections

| § | Heading | Holds | Pass |
|---|---|---|---|
| 1 | Goal and non-goals | the problem in one sentence (who, which pain, what it costs today); the goal in one sentence about the outcome; the non-goals | 1 |
| 2 | Acceptance criteria | 3 to 8 criteria with stable IDs `FEAT-NNN.AC-n`, each Given / When / Then or an input → expected-output table, outcome only, one condition each; the functional requirements `FR-NNN` they realise (numbered inside the spec) | 2 |
| 3 | Edge cases | empty, duplicate, permission, outside-call failure, concurrency, boundary values, malformed data, time, interruption, offline, rate limit, app lifecycle — each as a testable scene or "none" with the reason | 2 |
| 4 | Business rules and dependencies | numbered business rules (one sentence, true / false; the `DBC-nn` they come from); the dependency grid (operation → tables → other operations and features) | 2 |
| 5 | Paths | the one happy path with its starting state and finish; every alternate route and what decides it; the error path of every step and what the owner sees and can do | 2 |
| 6 | Flow edges | abandonment and return, prerequisites, timing and expiry, reversal, end states | 2 |
| 7 | Roles and data | what each role sees; first use versus returning; the data per criterion, where it lives, its history and deletion | 2 |
| 8 | Test cases | `FEAT-NNN.TC-n`, each mapped to exactly one criterion, Given / When / Then with numbered atomic steps, type, level, test data, automation status, postconditions | 2 |
| 9 | Open questions, assumptions and decisions | numbered questions (question → owner → resolve-by date → status → section it blocks); assumptions apart from facts; a short decision log | 2 |
| 10 | Review record | reviewers by role, date, each review item as pass · blocker · accepted risk · not applicable | 2 |
| 11 | Four-layer outline | front end, contract, database, back end; privacy, security, non-functional, constraints, domain entities, observability, feature flag — each line filled or "none" with the reason | 1 |
| 12 | Impact and launch | breaking-change test, data migration, downstream impact, rollout, success measure, health signals, rollback | 2 |
| 13 | Approval and version history | the outline approval, the approval of the whole spec (version, approver, date, content hash), the dated version history with reasons | 1 and 2 |

## 4. How the scaffold fills the header and §11

The scaffold reads only locked or living sources and never invents a value:

- **Front end:** the page and board of the feature inventory; components and their states from `docs/planning/feature-component-map.json` and `docs/planning/component-inventory.json`.
- **Contract:** the operations of the locked back-end coverage (`design/backend/inputs/coverage.json`), with method, path and response codes read from `contracts/openapi.yaml`.
- **Database:** the tables and CRUD letters of the coverage, all in the locked schema `design/db/schema.sql`; a migration is "no" unless the feature adds a table or column.
- **Back end:** the services of the coverage; every write is one transaction (NFR-CAP-002); every call passes the nonce guard (SEC-15) and the service rules.
- **Privacy:** the personal-data columns of `design/db/governance/classification.json` among the feature's tables.
- **Domain entities:** the glossary term of each table in `design/db/coverage/entities.json`.
- **Observability:** `request_summary` for each operation, plus the gateway events when the feature calls outside (`design/backend/errors-logs/errors-detail.json` event catalog).
- **Security, NFR, interface and constraint IDs:** by the rules `SEC_RULES`, `NFR_RULES`, `IR_RULES` and `DC_RULES` in the scaffold (for example: a feature that calls the public sources gets SEC-05, SEC-14, SEC-20, IR-003, DC-010, DC-019). The author checks every derived ID in pass 1 and may add one with a reason; the lint reports a derived ID that is missing.

## 5. How to write §2 Acceptance criteria

1. **Terms first.** Every word a criterion depends on (for example "valid", the deadline) is defined once at the top of §2.
2. **Functional requirements.** A table, one row per requirement `FEAT-NNN.FR-nnn` (numbers local to the spec, never reused): the requirement as one behaviour in EARS form (When, While, If … then, Where … the app shall …); priority Must, Should or Could (not all Must); source (the PRD, security or contract ID); derived — "no", or "yes — from" its parent design or constraint; rationale; status (Draft → Implemented → Partial → Verified only on a passing named build); verification method (test, inspection, analysis or demonstration); the acceptance criteria that realise it. Every requirement is realised by at least one criterion and every criterion names its requirements. Numbers (NFR), outside systems (interface) and forced limits (constraints) are not written as requirements here: they live in their own documents and the header names them.
3. **Acceptance criteria.** 3 to 8 per feature, `FEAT-NNN.AC-n`, each Given / When / Then, one condition, the owner or the system as the actor, an outcome the owner can see or a tester can measure, independent of the others. No colours, sizes or layout — the locked board holds those. Every unhappy path of §3 that a user meets has a criterion. Exact user-facing copy is written in the criterion.
4. **Cross-cutting criteria.** A table `FEAT-NNN.XC-n` with one row per security requirement the feature touches (every ID of the header Security field), plus accessibility (focus order for a keyboard, contrast, 48 dp targets, 200 % text), privacy (consent, retention, deletion of the feature's personal data, or "none" with the reason), audit and analytics events, and the performance limit with its percentile. These rows sit outside the 3-to-8 count.
5. **Criteria that do not apply.** Copy and localisation, defaults, lists (sort, filters, page size, empty and end of list), notifications (trigger, recipient, content, opt-out), destructive actions (confirmation or undo) and system behaviour — each answered, or "none" with the reason.
6. Criteria are written in pass 2, before any code of the feature exists (README rule 10).
7. **Shape of one criterion** (functional and cross-cutting alike). One sentence with a named starting state, the actor in active voice and the action; each outcome after "then" is numbered (1), (2), … and is separately pass or fail; each outcome is something the owner sees or a tester measures. Numbers carry their unit and population (for example "within 30 seconds, for every Fetch"). No slash between words — write "and" or "or" (a slash inside quoted screen copy is kept as the screen shows it). No outcome is only a negative: a "no …" outcome sits beside a positive one.
8. **Data line.** Every acceptance criterion (AC) ends with "Data:" and the data elements it reads or writes — the element ID of `design/db/coverage/data-requirements-inventory.json`, the action (C, R, U or D) and the rule ID — or "none" with the reason; the §7 "Data per criterion" row of the criterion repeats that text exactly.

9. **Classify before writing.** Can a test pass or fail on it? → functional (a requirement here). Does it carry a number or a quality word? → non-functional (the NFR document). Does it talk to something the app does not own? → interface (the contract and the interface inventory). Is it a forced limit? → constraint (the design-constraints registry). Still unsure → write it as functional and mark it "flagged for review" in §9.
10. **Business rules** are not hidden in one screen: they live once in the global catalog (`design/db/coverage/business-rules.json`, core data rules DBC-nn) and §4 lists the ones the feature obeys.

## 6. How to write §3 Edge cases

A table with one row per kind below, in this order; each row is a scene a tester can set up, the expected result, and its mark — **Blocker**, **Accepted risk** (with its owner) or **Not applicable** (with the reason):

Empty · Duplicate · Permission · Outside-call failure · Concurrency · Boundary values · Malformed data · Timing and interruption · Special characters · Three kinds of empty · Time · Must-not rules · Blockers versus accepted risks · State check · Network loss mid-action · Scale limits · Role change mid-session · Partial success · Combined conditions · Error copy · Offline and sync conflict · App lifecycle · Rate limit reached · Edit conflict · Other user's data · Deep link into the feature · Old app version.

The lint checks that §2 has its five parts, 3 to 8 criteria in Given / When / Then, a cross-cutting row for every security ID of the header, and that §3 has every kind with a mark.

## 7. How to write §5 Paths

Six parts, in this order: **Happy path** (one sentence, then the starting state — data, permissions and steps already done —, the numbered steps and "Finished when" with an observable end), **Alternate routes** (a table: route, what decides it, steps, end state), **Error path for every step** (a table: step, failure, what decides it, what the owner sees — the exact text —, what the owner can do; no dead end), **Failures the app handles** (every error code of the contract operations, with the app's action), **Screen states** (idle, loading, empty, error, partial, success, conflict, offline — each shown or "none" with the reason) and **Flow diagram** (a Mermaid state or activity diagram matching the written paths, when the flow has more than one branch).

## 8. How to write §6 Flow edges

A table with these seven edges, each answered: Abandonment and return · Prerequisites · Multi-actor steps · Timing and expiry · Reversal · Cross-device continuation · End states (every terminal state with its stored state and its message).

## 9. How to write §7 Roles and data

Six parts: **Roles** (the permission-based view and the new versus returning owner), **Data collected and where it lives** (input → field → rules → table), **Data per criterion** (the data line of every criterion), **New data elements** (definition, type and size, allowed values, required, owner and privacy class — or "none"), **History and deletion** (what is kept as history or audit and how the data is deleted) and **Error paths, their tests and safe answers**.

The lint checks the parts of §5 and §7, the seven edges of §6, a "Data:" line in every acceptance criterion that the §7 table repeats exactly, Given / When / Then with numbered outcomes in every acceptance and cross-cutting criterion, and no slash between words (with or without spaces) in §2 outside quoted copy and code.

## 10. How to write §8 Test cases

1. **One criterion per case.** Each case `FEAT-NNN.TC-n` verifies exactly one acceptance or cross-cutting criterion; one criterion can have several cases. A case with no criterion is not allowed; a criterion with no case blocks the spec's approval.
2. **Positive, negative and boundary.** Every acceptance criterion has at least one positive and one negative case, and a boundary case or "not applicable" with the reason, shown in a coverage table. Security, permission and data-integrity criteria always have a negative case.
3. **Shape.** Given (the starting state, named data), numbered steps with one action each, Then (the observable result with exact text, status code or count). One scenario per case.
4. **Attributes.** Level (static, unit, widget, contract, integration, manual exploratory or manual), tags (feature, regression or smoke) with the automation status (automated, manual only or candidate), priority (critical: every build; scheduled: on a schedule), owner. Common test data, setup and the state after the test may be written once above the table; test data is synthetic, never production personal data.
5. **Results.** A results table per case: status (passed, failed, blocked, unexecuted), environment, date, tester, defect. A run updates it and the traceability matrix in the same change; a changed criterion marks its cases "reassess". Known gaps are rows, never left out.
6. **Names in code.** Automated cases live in the repository and carry the IDs in their names (for example `test_FEAT009_AC1_TC1_found`); manual cases live in the spec. Tests describe behaviour, not SQL or internal method names; contract tests check status codes.
7. **Written at spec time** with the criteria, before any code, and reviewed by someone other than their author (§10 of the spec).
8. **Exploratory charter.** A high-risk feature adds a time-boxed charter (Test Plan §9.10); other features say "not required" with the risk class.

The lint checks that every case names one existing criterion, every acceptance and cross-cutting criterion (except a "none" row) has a case, every acceptance criterion has a negative case, the kind, level and tags use the words above, and the coverage and results tables exist.

## 11. How to write §4 Business rules and dependencies and §12 Impact and launch

**§4** has two parts. **Business rules** (README §5 rule 10). **Dependencies**, filled by the scaffold from the locked back-end coverage and the feature–component map: the feature's operations and every feature that uses them (the contract's clients), each table with every other operation that reads or writes it, and a grid of features (rows depend on columns, two levels of the map's links). A link is a reason to look, not proof of breakage: the author writes, under the grid, what data or behaviour crosses each link and whether this feature's change crosses it. An unknown client is written as a finding with an owner.

**§12** has six parts, in this order:

1. **Breaking-change test** — the five conditions (removes or renames; adds a required input; tightens validation; changes type or meaning; alters status codes, error shapes or events), each answered, and the result.
2. **Parallel window** — when breaking: the new MAJOR contract version, the window length written before shipping, migration guidance per client; otherwise "not applicable" with the reason.
3. **Data migration** — when the schema changes: what it does, reversible or not, existing rows, staging run on production-size data, verified backup, rollback script exercised, lock timeout ≤ 5 s, batched backfill above 100,000 rows, expand and contract, no drop in the same release, one change per file, backfill verified, monitoring with an error-rate threshold; otherwise "none" with the reason.
4. **Downstream impact** — tests and criteria to change, stored-data volume (rows at launch and after 12 months for a new table), security, privacy, store and legal, cost, support and docs, old app versions — each with its decision (accept, mitigate or block), who decided and when.
5. **Additive changes** — the three confirmations (no field removed, no parameter made required, no behaviour altered).
6. **Launch records** — analytics events, success metric with a number and a date, rollout, post-launch review date, guardrail metrics, experiment, health signals and alerts, rollback path, flag removal date, rollout stages, kill switch tested, store review lead time, user communication, support, localisation, sunset plan — each answered or "not applicable" with the reason.

The lint checks that §4 holds the scaffold's dependency lines and that §12 has its six parts.

## 12. Review, approval and change

This section is the **review checklist** (template 1.0.0); every review record names it.

1. **Reviewers by role:** the product owner, a developer and a tester review every spec; a security reviewer joins for high-risk features and a designer when the feature changes a screen. In this project the Developer is the product owner and approves; AGY reviews first, as tester and security reviewer, and Kimi last, as developer (OpenCode until 2026-12-22) — the author never approves alone (README rule 13; header Reviewer ≠ Owner).
2. **Time limit:** a spec in review gets its verdict within 2 working days.
3. **In the repository:** comments and the verdict are recorded on the pull request that changes the spec, and in §10.
4. **A gate:** no build starts before an approval is recorded; a review run beside the coding is not a review.
5. **Review items:** clarity, completeness, consistency, correctness, testability, scope, contracts and data, release safety, dependencies — each ends as pass, blocker, accepted risk (with its reason and owner) or not applicable (with the reason). Effort follows the risk class: a Low-risk feature gets the core items (clarity, completeness, testability), a High-risk one the whole list.
6. **Automatic blockers**, known before the review starts: contract behaviour left open, a dependency with no fallback, a stateful change with no rollback, an unmeasurable criterion, a NEEDS CLARIFICATION marker, a lint error. Blocked means no coding at all until the changed sections pass a new review.
7. **The record** (§10): spec version reviewed, review checklist, reviewers by role, where, dates (in review → verdict, so time in review is measured), outcome (approved, approved with conditions, blocked), rationale, open risks with their owner, conditions with deadlines, follow-ups.
8. **Approval is tied to a version and a hash:** an approved spec has a lock record `docs/planning/locks/FEAT-NNN-vX.Y.Z.json` holding the SHA-256 of §1–§12 (checked by `tools/versioning/check_locks.py`); §13 names it, the readiness (Ready, Conditionally ready with its conditions, Not ready) and the dated version history.
9. **After approval:** every change is a new version with its date and reason and a new review of the changed sections — a wording-only change is re-checked by a reviewer, a behavioural change gets the full review. The old version stays in git history; a superseded spec points to its successor; a retired spec moves to `docs/archive/specs/`, read-only.
10. **Unknowns:** an unclear point is marked `NEEDS CLARIFICATION:` with the question, never guessed; open questions sit in §9 with the section they block, an owner and a date; a deferred one names what triggers it. Assumptions are written "We assume X because Y. If X is not true, Z must be revisited." No marker may remain in an approved spec.
11. **Boundaries:** §9 names what the builder must not touch, change or add.
12. **Living document:** one owner keeps the spec current; it changes in the same pull request as the code; a divergence is fixed where it arose; a known-stale section carries `STALE since YYYY-MM-DD, owner NAME` until updated; a release, contract change, deprecation or screen rewrite triggers a review; before sign-off the spec is compared with the finished code.
13. **Definition of Ready:** lint 0 errors; approved and locked; readiness Ready, or Conditionally ready with no condition that changes a criterion; open questions empty or deferred; the handoff checklist (requirements checklist 09) run for the feature with every item ticked or not applicable with a reason. The feature issue is then created from the approved version and names its lock record; AI agents build only from that locked version.
14. **Measures:** defects traced to a spec gap are counted per release in the release record and fed back into this template; a defect that escaped because a handoff-checklist line was missing adds that line to `tools/workshop-kit/checklists/04_requirements/09_handoff-checklist.json` with a new checklist version; time in review comes from the §10 dates, and the share of specs that pass review the first time is reported per release.

The lint checks the status words, the §10 parts, the readiness line, no NEEDS CLARIFICATION marker in an In review, Approved or Verified spec, and every STALE marker's date and owner.
