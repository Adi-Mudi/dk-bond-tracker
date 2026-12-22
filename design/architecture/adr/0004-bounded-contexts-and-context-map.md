---
status: accepted
date: 2026-12-17
decision-makers: Adi-Mudi (Developer) — PROVISIONAL, recorded by PM (Claude) under the Developer's delegation
consulted: AGY and OpenCode (advice through the architecture batch 4 audit — both PASS 2026-12-17)
informed: front-end and back-end implementation
id: ADR-AR-0004
reversibility: two-way
---

# Bounded contexts: one feature folder per context, upstream sync context feeds the others

## Context and Problem Statement

The engine serves eight screens and several background jobs over one database. How is the domain split so that each part has clear data and rules?

## Decision Drivers

* one owner per table (no shared writes)
* features map to the screens of the locked front end
* changes stay inside one feature

## Considered Options

* feature contexts (dashboard, watchlist, portfolio, goals, alerts, search, settings, about, sync, oauth, feedback, maintenance) with one owning feature per table
* layered modules by technical concern only (controllers / services / repositories)
* one context for the whole domain

## Decision Outcome

Chosen option: "feature contexts with one owning feature per table", because it mirrors the screens and the contract operations, keeps every table's rules in one place and lets a feature change another feature's data only through that feature's service (ADR-BE-0002).

**Y-statement.** In the context of one engine with eight screens over one database, facing shared tables and rules, we decided for feature contexts with one owner per table, to achieve contained changes and clear data ownership, accepting some duplicated read projections.

### Consequences

* Good, because each table has one owning feature that writes it
* Good, because a screen change maps to one feature folder
* Good, because the context map is explicit (below)
* Bad, because reads of another feature's tables are repeated as named SELECT-only projections (ADR-BE-0002)
* Bad, because app_settings is split by column group between settings and oauth (ADR-BE-0002)
* Bad, because more folders than a layered split

### Confirmation

feature-folder-map.json lists every folder and the tables it owns; the layer-guard CI job checks imports from the first engine code on (it skips while apps/backend/src is empty).

## Pros and Cons of the Options

### Feature contexts

* Good: one owner per table
* Bad: more folders

### Technical layers only

* Good: fewer folders
* Bad: rules spread across layers

### One context

* Good: simplest start
* Bad: no ownership, every change touches everything

### Scoring (1 = poor … 5 = best, weights from the decision criteria in architecture-design.json › decisions.pass1.criteria)

| Option | Privacy 30 % | Reliability 25 % | Effort 20 % | Run cost 15 % | Reversibility 10 % | Total |
|---|---|---|---|---|---|---|
| Feature contexts | 4 | 5 | 4 | 5 | 4 | 4.4 |
| Technical layers | 4 | 3 | 4 | 5 | 4 | 3.9 |
| One context | 4 | 2 | 5 | 5 | 3 | 3.75 |

### Cost and effort

no run cost; effort is the folder structure already designed in the back end.

## More Information

* Reversibility: **two-way**.
* Revisit when: a feature grows past one owner's tables, or two features need to write the same table.
* Context map (caller → called service, design/backend/service-layer-plan.json): dashboard → sync; watchlist → sync, portfolio; portfolio → sync, goals; alerts → oauth, portfolio; search → watchlist, sync; settings → sync, oauth; about → feedback; maintenance (jobs) → portfolio, sync, alerts, watchlist, feedback, about. Upstream contexts that call no other: sync, goals, oauth, feedback. The graph has no cycles; shared kernel: apps/backend/src/shared (config, logging, db, http middleware, audit); anticorruption layer: one gateway wrapper per source in sync (ADR-BE-0007)
* Related: ADR-BE-0002, ADR-BE-0003, design/backend/feature-folder-map.json
* Added 2026-12-20 (the decision is unchanged): a 13th feature context, backup → oauth, with its own column group of app_settings and the Google Drive gateway (contract CR-API-13, ADR-BE-0010).
