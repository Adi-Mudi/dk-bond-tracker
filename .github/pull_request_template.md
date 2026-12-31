## Summary

Risk class: <!-- Normal or High, as the feature spec header -->

## AI use

AI tools: <!-- which AI tools took part and their roles, for example: Claude Code (claude-opus-5-5) builder; AGY and Kimi auditors — or: none -->

## Existing code

Reused: <!-- the existing functions, classes or components this change reuses — or: none fits, with the reason (kit 2.5.682, implementation flow 20.9) -->

## Libraries

New, raised or removed: <!-- none — or the package and its record in docs/stack/library-changes.json: what we already have was looked at first, the page, who proposed it (also an AI), the approval; tracking-check reads the record -->

What we already have: <!-- only for a new part: what we looked at in our own code and parts, and why it is not enough. tracking-check stops a new part when this line is empty -->

## Records

Records: <!-- write here "changed", or one reason of docs/build/change-rules.json: none, tests only, read at 1a2b3c4 (the newest commit). A reason needs the label no-docs on this pull request. Reasons: no visible change · tests only · build or pipeline only · record typo only. The reviewer reads the change and says if the reason is true -->

## Issue

Closes #  <!-- exactly one issue with the filled change form and the approval; every commit names its number (#570) -->
Feature ID: FEAT-

## Feature done (only for a feature pull request — every box ticked before merge)

- [ ] Every acceptance criterion in the issue is ticked: happy path, error cases and edge cases
- [ ] Numbers: every new function, also one added after the first plan, has its requirement in the PRD and the RTM, its criterion and test case in the spec, and its test (`tracking-check` green)
- [ ] Front end: the feature's components pass the Front End checks (states, accessibility, tokens, page and component design questions)
- [ ] Contract: each call's contract type chosen, the contract check run, an integration test for each call
- [ ] Database: any table or column added or changed passed the per-table and per-column questions; a Liquibase changeset in `db/on-device/` is in this pull request
- [ ] Tests: unit tests for the business logic, integration tests at the boundary, an end-to-end test for a critical journey — all green
- [ ] Review: approved by a second reviewer (Kimi or AGY, findings fixed and re-checked); no self-approval; CI green
- [ ] Security: dependency and static scans show 0 open high or critical findings for this change, and 0 secrets in the diff
- [ ] Logging: authentication events, errors and significant actions log a structured entry carrying the requestId / correlationId (ADR-OBS-0001: the engine's own id, no W3C traceparent); no sensitive field logged
- [ ] Documentation: feature spec status Verified; traceability row complete (issue, test file, status Verified, build); changed contract or schema documents updated
- [ ] Accessibility: automated checks show 0 WCAG 2.2 A / AA failures; text at 200 % stays readable on the changed screens
- [ ] Performance: the changed operations and screens stay within their NFR budgets
- [ ] Constraints: no row of `docs/planning/design-constraints.json` is broken (a broken constraint blocks review like a failing test); the feature spec's constraints line names the rows it obeys
- [ ] Product owner: the Developer saw the feature on the staging build and recorded acceptance
- [ ] Feature flag (flagged features only): flag name, default and removal issue recorded

## Gates

- [ ] pytest green
- [ ] flutter analyze + test green
- [ ] structure-check green
- [ ] docs updated in the same change

## Database changes (only when `db/` or `design/db/` changed)

- [ ] DrawDB MCP changed first; JSON/SVG/SQL exported; `gen_docs.py`, `gen_coverage.py`, `gen_locks.py`, `build_changelog.py --check` clean
- [ ] `tools/workshop-kit/drawdb/check_levels.py` 0 errors on all three levels
- [ ] new `db/on-device/vNNN/` only (released versions never edited); labels set; requirement / gap ids in changeset comments
- [ ] risk tier: Low / High (High = rehearsal on heavy load + restore test; `design/db/migration-plan.json`)
- [ ] change request recorded if a signed lock changed (`gen_locks.py --change-request`)

## Screenshots

<!-- screen changes only: before and after, taken on the phone -->

## Files changed

