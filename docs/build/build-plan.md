# Build plan — DK Bond Tracker (implementation step 1, "Plan the build")

Version: 0.1.0-dev.1+first-build-plan · 2026-12-21 · written by the PM / tech lead (Claude) under the Developer's full-access delegation of 2026-12-17 · status PROVISIONAL until the Developer signs.

Checklist: `tools/checklists/implementation/01_overview.json` (322 points, 5 subtabs). The status of every point, with the section of this file that answers it, is in `docs/build/step1-checklist-status.json`. Flow: `tools/implementation-flow-checklist.json`, step 1, checkpoints 1.1–1.5.

## 1. Inputs (entry gate)

| Input | Where | State |
|---|---|---|
| Design exit gate | `docs/reviews/design-gate/design-gate.json`, `docs/planning/implementation-readiness.html` | passed by both auditors; approved by the Developer 2026-12-20, Conditional Go |
| Requirements exit gate | `docs/planning/locks/requirements-baseline-v0.1.0.json` | closed |
| Design baseline tag | release tag `2.1.3+final-document-passed-by-both-auditors` (the design as approved); the folder move is `2.1.4` | named |
| Front-end lock | `docs/planning/locks/front-end-design-v1.1.0.json`, screens in `design/frontend/stitch/confirmed/` | locked |
| Contract lock | `contracts/locks/contract-baseline.json` | stages 1, 2, 5 locked; component contract (C6) open |
| Database lock | `design/db/locks/` | locked |
| Back-end design lock | `design/backend/be-lock.json` | locked; 16 new kit points open (see section 14) |
| Architecture, security, integration, deployment, NFR, observability locks | `design/*/lock-record.json`, `observability/lock-record.json` | locked with conditions |
| Decision records | `docs/adr/`, `design/*/adr/`, `contracts/adr/`, `observability/adr/` | accepted |
| Risk registers | `design/architecture/risk-register.json`, `design/security/risks.json`, conditions C4–C8 of the readiness document | carried over; reviewed each iteration (section 7) |
| Non-functional budgets | `docs/planning/non-functional-requirements.md`, HO-NFR-05 (APK and memory sizes at the first release build) | in hand |
| Security level | `docs/planning/security-requirements.md` (OWASP MASVS L1 plus the money rules: no delete outside the Watchlist, no share, backup only to Google Drive) | chosen |
| Feature inventory and map | `docs/planning/feature-inventory.csv` (235 features), `docs/planning/feature-component-map.csv` | baselined |
| Feature specs | template `docs/specs/README.md`; pilot `docs/specs/FEAT-009.md` approved (0.9.2) | one approved; each next feature gets its spec at step 7.2 |
| Requirement traceability | `docs/planning/traceability-matrix.csv` (641 rows) | ready |
| Test plan | `docs/planning/locks/test-plan-v0.3.0.json` | baselined |
| Glossary | `docs/planning/glossary.md` (219 terms) | baselined |
| Open conditions of the design gate | C4 AI set-up (rest), C5 iteration 0, C6 component contract and backup proof, C8 first-feature walk-through | owned in sections 6 and 14 |

All inputs are files in git under version control. They change only by change request (CR-…), which is recorded in the lock records.

## 2. Process, strategy and constraints

- **Process (ISO/IEC/IEEE 12207 implementation and integration):** steps 1–6 run once (plan, stack, foundation, source protection, code rules, secure pipeline). Steps 7–18 then loop once per feature. Step 19 runs once per release. Group 20 is checked on every pull request.
- **Strategy:** build only from the locked design. Build one vertical slice at a time: one feature through contract → database → back end → front end → staging → acceptance. The foundation is built once, first. A design gap found during the build goes through change control (a CR against the lock); it is never fixed in code alone.
- **Build constraints:**
  - Android only. The lowest version is Android 9 (API 28).
  - Flutter shell plus an embedded Python engine on 127.0.0.1. The stack trial passed on the phone (`docs/stack/engine-spike.md`).
  - Local SQLite store, no server.
  - The app installs as an update over the old app, with the same package id and signing key.
  - The signing key stays private and outside the repository.
  - Money rules: no delete outside the Watchlist, no share or export, backup only to Google Drive.
  - Release target: 1 February 2027.
- **Enabling systems:** GitHub (repository, Actions CI, issues, releases), the release bot `release.yml` on `feat`, the Android SDK and emulators, the Developer's phone, the two auditors (AGY, OpenCode), and Prism as the mock server (OQ-09).
- **Units packaged and stored:** source in git. The app as a signed APK/AAB built by CI, kept with its release tag. The Python packages are locked with hashes (`uv pip compile --generate-hashes`, step 2).
- **Results and anomalies recorded:** CI runs are kept on GitHub. Defects go to `docs/testing/defects/`, and audit findings to `docs/reviews/`.
- **Traceability:** every pull request names its feature id. Every feature links its spec, its RTM rows and its evidence (`docs/evidence/{feature-name}/`).

## 3. Integration order and approach

- **Approach:** incremental. Each feature is integrated as one vertical slice, never "big bang".
- **Order inside one feature:** contract (step 8) → database (9) → repository (10) → service (11) → API (12) → back-end tests (13) → front-end data (14) → components (15) → screens (16) → staging (17) → acceptance (18).
- **Interfaces named per step:**
  - The contract operations of the feature (`contracts/openapi.yaml`).
  - The tables (`design/db/coverage/crud-matrix.csv`).
  - The service and gateway (`design/backend/service-layer-plan.json`).
  - The screens (`design/frontend/stitch/confirmed/`).
- **Integration enablers:** the Prism mock server from the contract (before the back end exists), the generated client, the on-device test database, and the emulators.
- **Regression per increment:** the full automatic test run on every pull request (CI `test`, `database`, `lint`, `layer-guard`, `structure-check`, `version-check`).

## 4. Verification, configuration and secure development

- **Verification during the build:** tests per layer, contract tests and CI on every pull request. Two independent reviewers (AGY: tester and security; OpenCode: developer) check every batch before a merge.
- **Configuration management:**
  - Every versioned file carries `MAJOR.MINOR.PATCH-dev.N+suffix`, and the release bot finalises it on `feat`.
  - Lock records hold SHA-256 checksums (`tools/versioning/check_locks.py`).
  - Changes to locked items go through a change request (CR-…).
- **Secure development:** OWASP MASVS L1 and the security requirements. Secret scan and dependency scan in CI (step 6). No secret in the repository. Security notes are attached to each feature issue.

## 5. Release plan

- **Product goal:** the owner keeps a correct record of their bonds and payouts on their own phone, and is warned in time (`docs/planning/problem.md`).
- **Story map and first release slice:** the feature–component map, by page. The first release slice is the MVP: ten parts, which the Developer checks and accepts one by one:
  1. Install the new app over the old one; the saved bonds are inside (FEAT-236).
  2. Add a bond: type the ISIN and the app fills in the details (FEAT-009, 010, 012–015, 237).
  3. A bond that breaks the rules is refused (FEAT-011, DBC-01).
  4. Save it and see it in the Watchlist (FEAT-021, 022, 024, 026).
  5. Remove a bond from the Watchlist (FEAT-034, 036, 037).
  6. Move a bond to the Portfolio after buying it (FEAT-030, 033).
  7. See all bought bonds and open one (FEAT-088–093, 100–104).
  8. See the payout table, month by month (FEAT-095–099).
  9. Mark a payout as received (FEAT-105–113).
  10. Dashboard: correct totals, next payout and bond state (FEAT-124–130).
- **Feature order by value, risk and dependency:** the MVP parts first, in the order above (part 1 carries the highest risk: losing the owner's data). After the MVP, the rest of version 1 goes page by page: Watchlist, Portfolio, Dashboard, Goals, Alerts, Search, Settings, About. Inside a page, the `Build Order` column of the feature–component map decides. All features of version 1 are Must (OQ-02), so the order is by risk and dependency, never "everything priority one".
- **Riskiest items early:**
  - The Python engine inside Flutter: done; the trial passed on the phone.
  - The update over the old app with its data: MVP part 1.
  - The Google Drive backup proof (C6): before the backup feature.
  - The 16 KB and 64-bit checks: step 3.
- **Spikes time-boxed:** at most one working day each, with pass marks written before the spike (as in `docs/stack/engine-spike.md`).
- **Milestones:**
  - M0, plan signed: step 1.
  - M1, stack lock: step 2.
  - M2, foundation with the hello slice on the emulator and the phone: steps 3–6, proposed 2027-01-08.
  - M3, MVP parts 1–10 accepted.
  - M4, all pages done.
  - M5, release candidate.
  - M6, release on 1 February 2027.
- **Capacity:**
  - The builder is Claude with the build agents. The Developer accepts each part (about 30 minutes per part) and holds the signing key.
  - Sizes are in working days (OQ-12).
  - 235 features in about six weeks is tight. The release plan is checked against the real speed at the end of every iteration. If it does not fit, the Developer chooses what moves after 1 February; the MVP never moves.
  - This is risk R-BUILD-01 (section 7).

## 6. Iterations

- **Iteration 0 (steps 2–6):**
  - Stack lock, lock files and exact pins.
  - The walking skeleton: one hello slice from screen to engine to database, on the emulator and the phone.
  - CI scans and the SBOM; the 64-bit and 16 KB checks.
  - The requirement checkers and `check_locks` in CI.
  - Branch protection; code rules and the AI rules (rest of C4).
- **Rhythm:** iterations of one week (Monday to Sunday). Each iteration ends with a demo of the accepted increment to the Developer, a short retrospective (written in the iteration record), a risk review and a re-check of the release plan.
- **Iteration records:** `docs/build/iterations/` is not in the folder plan, so each iteration is one section of `docs/build/iteration-log.md`. The section holds the plan, what was done, the demo result, the retrospective, the risks and the measures.
- **Work in progress:** at most one feature in build at a time (the Developer's rule: one feature at a time) and at most one open pull request per feature.
- **Progress visible:** GitHub issues, one per feature, with a milestone per MVP part and per page. The iteration log, and the status page `docs/planning/design-status.html`, updated per iteration.
- **Features pulled in backlog order:** the next feature is always the next one in the order of section 5 whose dependencies are done.
- **Increment demonstrated:** the Developer sees each MVP part working on the phone before it is accepted.
- **Release candidate per release slice:** after MVP part 10, and again after the last page.

## 7. Risks reviewed each iteration

| Id | Risk | Owner | Action |
|---|---|---|---|
| R-BUILD-01 | 235 features do not fit before 1 February 2027 | PM | re-plan each iteration; the MVP never moves |
| R-BUILD-02 | the update over the old app loses data | PM | MVP part 1 first; the import proof (`design/db/verification/legacy_import_proof.py`) runs on the real old database copy |
| R-BUILD-03 | the Google Drive backup proof (C6) is late | PM | proof before the backup feature |
| R-BUILD-04 | the cryptography package for cp313 has known HIGH CVEs | security champion | Android's own AES-256-GCM through the shell; change request against `design/security/backup-encryption.md` before the backup is built |
| R-BUILD-05 | `/tmp` on the build machine is a 1 GB memory disk | PM | tests and builds use a temp folder outside `/tmp` |

The design risk registers (`design/architecture/risk-register.json`, `design/security/risks.json`) are reviewed at the same time.

## 8. Environments and access

| Environment | What | Access |
|---|---|---|
| Development | the Developer's Linux machine: Flutter 3.47.9, Dart 3.13.7, JDK 21, Android SDK (NDK 28.2, build-tools 36.0.0), uv 0.11.19, Python 3.13 for the engine; exact pins and toolchain files come in step 2 | the Developer; Claude, AGY and OpenCode work in the local repository |
| CI | GitHub Actions on the repository (jobs `test`, `database`, `lint`, `layer-guard`, `structure-check`, `version-check`; release bot on `feat`) | runs on every pull request |
| Test | Android emulators: Android 9 (API 28) and Android 16; the Developer's phone (Android 10, arm64) by USB | the Developer gives permission for each install on the phone; the old app is never uninstalled |
| Staging | an internal test build (signed APK) installed on the phone (OQ-06) | the Developer |
| Production | the release build, installed as an update over the old app | the Developer only: the signing key never leaves the Developer's machine and is never in the repository |

Separation: development data stays on the machine. Tests use synthetic data (`tests/fixtures/`). The phone's real data is only read by the import of MVP part 1, on the phone itself. Production data is never copied into the repository.

Accounts needed:
- GitHub: ready.
- A Google Cloud OAuth client for the Drive backup: needed before the backup feature (owner: the Developer, PROVISIONAL date: the iteration before the backup feature).
- Play Console: only if the Developer publishes there; not needed for 1 February.

Contract mocks: Prism, generated from `contracts/openapi.yaml`, set up in step 3.

Test data plan: the test plan (`docs/planning/locks/test-plan-v0.3.0.json`). Synthetic fixtures in `tests/fixtures/` and `apps/backend/tests/fixtures/`. The heavy-volume set of `tools/db-physical/p3_workload.py`.

Feature flags: no remote flag service, and the app sends nothing out. Flags are compile-time settings in `config/settings/flags/`. A flag defaults to off (safe). Both states are tested. A removal ticket is opened when the flag is created. The "coming soon" labels of the parked items are the first flags.

## 9. Definition of Ready (a checklist, not a wall)

A feature may enter the build (step 7) when:
1. Its issue links the approved spec (`docs/specs/FEAT-NNN.md`).
2. Each slice is within the size cap: one pull request of at most 400 changed lines (rule 20.2).
3. The story meets INVEST.
4. Its dependencies are done or mocked.
5. Its security notes are attached.
6. Its design (screens and components) is linked.
7. Its test approach is known.
8. Its budgets and telemetry are noted.
9. No question is open.
10. It has an estimate and an owner.

If one item is missing, the PM writes why, and the Developer may let the feature in anyway. Ready is a checklist that helps the team; it is not a gate that stops it.

## 10. Definition of Done (one written DoD; version 1.0.0)

**Story done.** Every item below is true. Tool-checkable items are checked by CI.
1. The feature works end-to-end on the emulator and on the phone.
2. Automated tests exist for each layer; CI is green on the branch; new tests are not flaky.
3. An independent reviewer approved it (not the author); the Developer accepted it.
4. Static and security checks pass; security requirements are verified; a sensitive change has a security review.
5. Accessibility is checked (labels, contrast, touch size).
6. Telemetry is added as designed. The app sends no analytics, so this covers local logs only, with no personal data in logs.
7. Docs are updated: the RTM row, the changelog entry, the release note entry, the API reference regenerated if the contract changed, the runbook, and the dashboards and alerts.
8. The acceptance criteria are met and the performance budget is checked.
9. Errors follow the contract shape; text is outside the code (ARB files); the empty, loading and error states are built.
10. It runs on Android 9 to 16. An API change is backward compatible. A flag's default is safe and both flag states are tested.
11. Personal data is handled as classified; the threat model is updated when the change touches it.
12. Outputs are stored in the agreed folders:
    - the code on `feat`;
    - the migration files in `db/on-device/`;
    - the contract verification record;
    - the SBOM and provenance;
    - the test data fixtures;
    - the verification files;
    - the evidence in `docs/evidence/{feature-name}/`;
    - a signed attestation and a DoD snapshot.

**Feature done:** every story of the feature is done, the RTM row is verified, and the feature is signed (step 18).

**Release done:**
- Every feature is verified.
- The build baseline is tagged.
- The handoff package is ready.
- A rollback has been rehearsed (step 19).

**Rules:**
- Code written by AI meets the same DoD.
- A hotfix meets the DoD.
- Undone work is never released.
- The DoD is versioned. It gets stronger over time and never weaker in the middle of a feature.
- It is reviewed at each release.

**Records kept:**
- the pull request record and the CI run;
- the decisions, in ADRs;
- the technical debt, in the iteration log;
- the test completion summary;
- the evidence, linked from the issue and tied to the build tag.

Retention: for the life of the repository.

## 11. Roles (RACI)

There is one person (the Developer) and three AI agents. The roles below say who does what. One person may hold several roles, but an author never reviews their own work.

| Role | Who |
|---|---|
| Product owner, feature owner, release approver, go / no-go approver, data owner, privacy contact, change board | the Developer (Adi-Mudi) |
| Tech lead and design conformance, PM, author of code and documents, platform owner (golden path), contract owner, verification owner, AI governance owner (proposes; the Developer decides) | Claude |
| Reviewer independent of the author; test role; security champion | AGY (tester and security reviewer) |
| Reviewer independent of the author; code reviewer; evidence reviewer | OpenCode (developer reviewer) |
| Accessibility owner | Claude writes the checks; AGY reviews; the Developer accepts |
| Supplier contact per vendor | the Developer (Google: Drive OAuth; GitHub) |
| Code owners per area | `CODEOWNERS` (the Developer) |

**Segregation of duties:**
- The author never approves their own change.
- **Code pull requests (from step 3 on) are merged by the Developer**, as rule 20.6 says ("AI agents cannot approve or merge"). Documentation and design-record pull requests stay under the delegation of 2026-12-17: Claude merges them after both auditors pass. This is PROVISIONAL until the Developer signs.
- Only the Developer releases to the phone.

**The AI agent role is bounded:** agents write and review; they never sign, release or hold keys. AI stance and policy: `AGENTS.md` and `docs/ai/`.

**Decision rights and escalation:** a design question goes to the Developer, in plain words, with a recommendation. A blocking audit failure is fixed and re-audited. A stop or release decision belongs only to the Developer.

**Other duties:**
- Training is recorded in the iteration log: what each agent was briefed on.
- Knowledge is spread through the records in git; no knowledge lives only in chat.
- Management commitment to secure development is the Developer's money rules above.
- Manufacturer duties under the EU Cyber Resilience Act are assessed at the release step (19).
- Roles are reviewed at each release.

**Team shape:** one stream-aligned flow (one feature at a time). The platform and shared tooling owner is Claude. The enabling specialists are the two auditors. Team boundaries follow the architecture: shell, engine, store.

## 12. Standards register

Every checkpoint of the checklists in `tools/checklists/` cites its standard with its edition (for example ISO/IEC/IEEE 12207:2026, IEEE 1028, MADR 4.0, OWASP MASVS).
- **The register** is the set of those citations together with `docs/stack/` (step 2).
- **Owner:** Claude, reviewed at each release.
- **Tailoring:** recorded per checkpoint, as "n/a" with its reason in the status files.
- **Conflict rule:** a law or the Developer's money rules come first, then the locked design, then the checklist.
- **Legal obligations:** India IT Act and DPDP Act 2023 for personal data, which stays on the phone; Google Play policy, if the Developer publishes there.

## 13. Measures

- **DORA, from GitHub:**
  - merges and releases per week;
  - lead time from first commit to merge;
  - change failure rate, measured by reverted or hot-fixed merges;
  - time to restore a red `feat`.
- **Quality:**
  - DoD first-time pass rate (audits passed in round 1);
  - escaped defects (found after acceptance);
  - flaky test rate;
  - test coverage of changed lines.
- **Developer experience:** the Developer's minutes per acceptance.
- **AI capability check:** does each agent's output pass the DoD, per iteration.
- **Rules:**
  - The measures are defined here, before use.
  - The baseline is taken at the end of iteration 0.
  - The measures are never used to rank people or agents.
  - The internal knowledge (the records in git) is readable by the AI agents.

## 14. Gate (step 1 exit)

- **Gatekeepers:** the Developer (decides) and the two auditors (check). The criteria are this file and the checklist, written before the gate. The evidence is shared in the audit briefs.
- **Decision options:** Go, Conditional Go or No-Go.
- **Phase-exit criteria** (the feature works end-to-end, all features verified, final SBOM, rollback rehearsed, and so on) are checked at step 19. At step 1 they are planned, not met.
- **Conditions owned:**
  1. C4, rest of the AI set-up: step 5.
  2. C5, iteration 0: steps 2–6.
  3. C6, the component contract and the backup proof: before the first feature that needs them.
  4. C8, walk through the first feature: step 7 for MVP part 1.
  5. 16 new back-end checklist points of kits 2.5.518 / 2.5.545 (for example 10-3.8 "One settings list"): written before the foundation (step 3) uses the settings.
- **Re-gate triggers:** a change to a design lock, a release date change, or a change of the team.
- **Record:** `docs/build/step1-gate.json`.

## 15. Signature

Signed PROVISIONAL by Claude (PM, tech lead) under the delegation of 2026-12-17 and reconfirmed on 2026-12-17, after both auditors pass. The Developer signs at the end, as agreed.
