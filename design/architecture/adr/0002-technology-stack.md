---
status: accepted
date: 2026-12-17
decision-makers: Adi-Mudi (Developer) — PROVISIONAL, recorded by PM (Claude) under the Developer's delegation
consulted: AGY and OpenCode (advice through the architecture batch 4 audit — both PASS 2026-12-17)
informed: front-end and back-end implementation
id: ADR-AR-0002
reversibility: one-way
---

# Technology stack: Flutter shell, Python engine, SQLite, OpenAPI, Structurizr

## Context and Problem Statement

The local-first monolith (ADR-AR-0001) needs a client framework, an engine runtime, a data store, a contract format and a diagram toolchain that one developer can use and that fit Android.

## Decision Drivers

* fit for Android and the locked front-end design (Flutter, Stitch)
* HTML / CSV / RSS parsing and rules effort for 11 public sources
* reliability and simplicity of the data store
* one stable edge between two languages
* text-based, diffable design artefacts

## Considered Options

* Flutter + embedded Python (serious_python) + SQLite + OpenAPI 3.1 + Structurizr DSL
* Flutter + Dart-only logic + SQLite (drift)
* Kotlin native Android + Room
* React Native + JS engine + SQLite

## Decision Outcome

Chosen option: "Flutter + embedded Python (serious_python) + SQLite + OpenAPI 3.1 + Structurizr DSL", because the front end is already designed and locked in Flutter, the engine design (back-end lock) is in Python with mature parsing libraries, SQLite is the standard on-device store, and an OpenAPI contract makes the Dart–Python edge explicit and testable.

**Y-statement.** In the context of a local-first Android app with a locked Flutter design and a Python engine design, facing source parsing and two-language integration, we decided for Flutter + embedded Python + SQLite with an OpenAPI contract and Structurizr diagrams, to achieve the best tool per job with an explicit edge, accepting two runtimes in one APK.

### Consequences

* Good, because each part uses the strongest tool for its job (Flutter UI, Python parsing and rules, SQLite storage)
* Good, because the contract is linted and versioned in CI
* Good, because diagrams and decisions are text in git
* Bad, because two languages and two runtimes in one APK (larger APK, a start-up step, a loopback edge)
* Bad, because serious_python is a smaller community project — pinned (CPython 3.13) and spiked first (ADR-BE-0008)
* Bad, because developers must know Dart and Python

### Confirmation

today: apps/frontend/pubspec.lock and the contract-lint CI job. By design (built in Implementation): apps/backend/requirements.lock with pip --require-hashes, and the first build spike that must prove serious_python and the loopback start-up within NFR-PERF-004.

## Pros and Cons of the Options

### Flutter + Python + SQLite

* Good: matches the locked designs
* Bad: two runtimes

### Flutter + Dart only

* Good: one runtime
* Bad: rewrite of the engine design; weaker parsing libraries

### Kotlin + Room

* Good: native performance
* Bad: front-end design is Flutter; Android-only skills

### React Native

* Good: one JS codebase
* Bad: discards the locked Flutter design

### Scoring (1 = poor … 5 = best, weights from the decision criteria in architecture-design.json › decisions.pass1.criteria)

| Option | Privacy 30 % | Reliability 25 % | Effort 20 % | Run cost 15 % | Reversibility 10 % | Total |
|---|---|---|---|---|---|---|
| Flutter + Python + SQLite | 5 | 4 | 4 | 5 | 3 | 4.35 |
| Flutter + Dart only | 5 | 4 | 2 | 5 | 3 | 3.95 |
| Kotlin + Room | 5 | 4 | 2 | 5 | 2 | 3.85 |
| React Native | 5 | 3 | 1 | 5 | 2 | 3.4 |

### Cost and effort

run cost 0 for all; build effort: lowest for the chosen option because the front-end and back-end designs already assume it; changing the engine language would mean re-designing 9 back-end stages.

## More Information

* Reversibility: **one-way** — reviewed by both auditors before acceptance.
* Revisit when: serious_python fails the first-build spike or the cold-start budget (NFR-PERF-004), or Python 3.13 nears its end of security support (October 2029).
* Related: ADR-AR-0001, ADR-BE-0008, ADR-BE-0009, contracts/api_style_selection.json
* Tech radar: design/architecture/architecture-design.json › governance.radar
* Quality scenarios: performance and reliability (batch 5)
