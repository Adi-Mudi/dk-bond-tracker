# ADR-0004: Requirements live as JSON documents in the repository

- Status: accepted, PROVISIONAL (final signature of the Developer at step 6.2)
- Date: 2026-12-18 (records the way requirements have been kept since 2026-11)
- Deciders: PM (Claude) under the Developer's delegation
- Context file: `docs/planning/requirements-plan.md` §10

## Needs

Storage, versions, stable IDs, links to design, code and tests, review comments, and export. Here export means a readable copy for the owner, not a data export of the app.

## Options

| Option | Storage and versions | Links to design, code and tests | Reviews | Cost |
|---|---|---|---|---|
| A. JSON documents in the repository, GitHub pull requests and issues | git history, a version line in every file | IDs used in the RTM, the contract (`x-feature-ids`), test case IDs; checked by scripts | pull requests and auditor batches | free |
| B. A spreadsheet | file copies, no real history | by hand | none | free |
| C. A requirements tool (for example Doorstop, or a ReqIF tool) | its own store | its own links | its own | free to paid; a new tool to learn |
| D. Issues only | issue history | issue links | issue comments | free |

## Decision

Option A. The requirements are already kept this way: the PRD, the core data rules and the RTM are JSON files that the generators and lock checks read. A readable copy for people is produced as HTML pages in `docs/planning/`.

## Consequences

- One requirement is traced end to end before the baseline: requirement → RTM row → contract operation → design → test case. The trace is recorded in the step 4.2 audit records (`docs/reviews/requirements/`).
- A move to another tool needs a new decision record.
