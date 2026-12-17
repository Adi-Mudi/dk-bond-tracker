---
status: proposed
date: 2026-12-17
decision-makers: Adi-Mudi (Developer) — PROVISIONAL, recorded by PM (Claude) under the Developer's delegation
consulted: AGY and OpenCode (advice through the architecture batch 4 audit; accepted only after both pass)
informed: front-end and back-end implementation
id: ADR-AR-0001
reversibility: one-way
---

# Local-first modular monolith on the owner's phone

## Context and Problem Statement

One person tracks their own bonds. Their financial data is private, the app must work offline, and one developer builds and runs everything with no budget. Which overall architecture style fits?

## Decision Drivers

* privacy: no personal finance data on a server
* offline use (NFR-PERF-002)
* one developer, no operations team
* run cost 0
* reliability of money data (NFR-REL-001)

## Considered Options

* local-first modular monolith on the phone (shell + engine + SQLite in one APK)
* client app + cloud backend (REST API + managed database)
* microservices / serverless backend
* pure Flutter app with Dart-only logic and SQLite (no engine)

## Decision Outcome

Chosen option: "local-first modular monolith on the phone", because it is the only option that keeps every byte on the device, works offline by construction, costs nothing to run and needs no operations, while feature folders and closed layers keep it modular inside.

**Y-statement.** In the context of a personal finance tracker for one owner, facing privacy, offline and zero-budget constraints, we decided for a local-first modular monolith on the phone and against a cloud backend or services, to achieve privacy, offline use and no operations, accepting no multi-device sync and the phone's resource limits.

### Consequences

* Good, because nothing private leaves the phone; offline by construction
* Good, because no server to run, secure or pay for
* Good, because one deployable to build, test and release
* Bad, because no multi-device sync and no server backup (backup is a separate decision, SEC-P7)
* Bad, because the phone's CPU, storage and battery are the limits (NFR-CAP-001 bounds)
* Bad, because a second language (Python) inside a Flutter app adds a loopback edge and a start-up step (ADR-BE-0008)

### Confirmation

the deployment views in workspace.dsl show only on-device containers; the structure-check CI job runs today and the layer-guard job starts checking imports with the first engine code; any new outbound host must be in the integration allow-list.

## Pros and Cons of the Options

### Local-first modular monolith

* Good: privacy, offline, cost 0
* Bad: no sync across devices

### Client + cloud backend

* Good: sync and server backup
* Bad: personal data on a server, run cost, operations, online dependency

### Microservices / serverless

* Good: independent scaling
* Bad: distributed complexity with one user and one developer (Fowler MonolithFirst)

### Pure Flutter / Dart

* Good: one language, no loopback edge
* Bad: the source parsers and rules are planned in Python (back-end design); Dart HTML / CSV tooling is thinner — see ADR-AR-0002

### Scoring (1 = poor … 5 = best, weights from the decision criteria in architecture-design.json › decisions.pass1.criteria)

| Option | Privacy 30 % | Reliability 25 % | Effort 20 % | Run cost 15 % | Reversibility 10 % | Total |
|---|---|---|---|---|---|---|
| Local-first modular monolith | 5 | 5 | 4 | 5 | 3 | 4.6 |
| Client + cloud backend | 1 | 4 | 2 | 1 | 3 | 2.15 |
| Microservices / serverless | 1 | 3 | 1 | 1 | 2 | 1.6 |
| Pure Flutter / Dart | 5 | 4 | 3 | 5 | 3 | 4.15 |

### Cost and effort

run cost: 0 / month for the chosen option; a cloud backend would cost a server or managed DB plus its security work; build effort: chosen option ≈ the back-end plan (working engine by 2027-01-31, D-BE0-3).

## More Information

* Reversibility: **one-way** — reviewed by both auditors before acceptance.
* Revisit when: a second device or a second user is required, the app is published to other people, or a measured NFR-CAP limit is missed.
* Related: ADR-AR-0002, ADR-AR-0007, ADR-BE-0001, ADR-BE-0008, ADR-OBS-0001
* Requirements: NFR-PERF-002, NFR-REL-001, inputs scope (no server)
* Quality scenarios: design/architecture/quality-scenarios.json (batch 5)
