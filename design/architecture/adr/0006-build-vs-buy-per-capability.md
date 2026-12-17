---
status: proposed
date: 2026-12-17
decision-makers: Adi-Mudi (Developer) — PROVISIONAL, recorded by PM (Claude) under the Developer's delegation
consulted: AGY and OpenCode (advice through the architecture batch 4 audit; accepted only after both pass)
informed: front-end and back-end implementation
id: ADR-AR-0006
reversibility: two-way
---

# Build vs buy per capability: build the domain, use open source and free platform services

## Context and Problem Statement

Each capability can be built, bought, rented as SaaS, or taken from open source. The run budget is zero.

## Decision Drivers

* run cost 0
* privacy (no third party sees owner data)
* exit cost
* effort

## Considered Options

* build domain logic; open source for frameworks and libraries; free platform services only where unavoidable (Google OAuth / Gmail, GitHub)
* buy a bond-data API subscription
* SaaS backend (Firebase, Supabase)

## Decision Outcome

Chosen option: "build domain logic; open source libraries; free platform services only where unavoidable", because paid data APIs and SaaS backends cost money and move owner data off the phone; public sources and open-source tools meet the need.

**Y-statement.** In the context of a zero-budget private app, facing the build-or-buy question per capability, we decided to build the domain, use open source and only free platform services, to achieve cost 0 and privacy, accepting parser upkeep for public sources.

### Consequences

* Good, because no subscriptions; nothing to cancel
* Good, because owner data stays local
* Bad, because public sources change without notice — parser upkeep (drift alerts, integration runbook)
* Bad, because Google and GitHub terms can change — both are optional or replaceable

### Confirmation

design/integration/catalog.json lists every external with its status, and contracts/third_party_contract.json (vendor table, quota) records cost 0; the dependency scan and SBOM for open-source libraries are designed but not wired yet (security design, TP3-P10).

## Pros and Cons of the Options

### Build + open source + free services

* Good: cost 0, private
* Bad: parser upkeep

### Paid bond-data API

* Good: stable data
* Bad: cost, licence, a third party sees which bonds the owner holds

### SaaS backend

* Good: managed sync
* Bad: cost, owner data off the phone

### Scoring (1 = poor … 5 = best, weights from the decision criteria in architecture-design.json › decisions.pass1.criteria)

| Option | Privacy 30 % | Reliability 25 % | Effort 20 % | Run cost 15 % | Reversibility 10 % | Total |
|---|---|---|---|---|---|---|
| Build + OSS | 5 | 4 | 3 | 5 | 4 | 4.25 |
| Paid data API | 3 | 5 | 4 | 1 | 2 | 3.3 |
| SaaS backend | 1 | 4 | 4 | 2 | 2 | 2.6 |

### Cost and effort

capabilities: UI — Flutter (OSS); engine — Python (OSS) + own code; storage — SQLite (OSS); bond facts — public sources (free); mail — Gmail API (free quota); distribution — GitHub Releases (free); exit cost for each: low (open formats, no data held by vendors).

## More Information

* Reversibility: **two-way**.
* Revisit when: a free source closes or blocks the app permanently, or a paid source becomes the only way to get a needed fact.
* Related: ADR-AR-0008, ADR-BE-0007, design/integration/catalog.json
* Cost: inputs.budget (0 / month)
