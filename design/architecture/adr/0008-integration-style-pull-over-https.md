---
status: proposed
date: 2026-12-17
decision-makers: Adi-Mudi (Developer) — PROVISIONAL, recorded by PM (Claude) under the Developer's delegation
consulted: AGY and OpenCode (advice through the architecture batch 4 audit; accepted only after both pass)
informed: front-end and back-end implementation
id: ADR-AR-0008
reversibility: two-way
---

# Integration style: the engine pulls over HTTPS; no webhooks, no events

## Context and Problem Statement

The engine talks to 11 public sources, Google and GitHub. Should integrations be synchronous request-reply or event-driven?

## Decision Drivers

* the phone cannot receive inbound calls (no server, no public address)
* public sources offer only pages and feeds
* one wrapper per vendor, testable with fixtures

## Considered Options

* pull over HTTPS (GET pages / APIs; Gmail API calls) from the engine, on request or on the job door
* webhooks / push from vendors
* a message bus or event stream

## Decision Outcome

Chosen option: "pull over HTTPS from the engine", because nothing can push to a phone app without a server, and every vendor here offers request-reply only.

**Y-statement.** In the context of an on-device engine and public vendors, facing the choice of integration style, we decided for pull over HTTPS from the engine, to achieve integrations that work without a server, accepting that updates arrive only when the engine asks.

### Consequences

* Good, because one shared outbound client with timeouts, breaker, allow-list (ADR-BE-0007)
* Good, because fixture tests per wrapper
* Bad, because changes at a source are seen only when the engine asks (on lookup or sync)
* Bad, because polling costs a little battery and data — bounded by per-host limits

### Confirmation

the integration catalog (IF-EXT-001…004) and gateway wrappers; the SSRF host allow-list test.

## Pros and Cons of the Options

### Pull over HTTPS

* Good: works with every vendor
* Bad: no real-time push

### Webhooks

* Good: real-time
* Bad: needs a public server

### Event bus

* Good: decoupling
* Bad: no bus on a phone; vendors do not publish events

### Scoring (1 = poor … 5 = best, weights from the decision criteria in architecture-design.json › decisions.pass1.criteria)

| Option | Privacy 30 % | Reliability 25 % | Effort 20 % | Run cost 15 % | Reversibility 10 % | Total |
|---|---|---|---|---|---|---|
| Pull over HTTPS | 5 | 4 | 5 | 5 | 4 | 4.65 |
| Webhooks | 2 | 4 | 2 | 2 | 3 | 2.6 |
| Event bus | 3 | 4 | 1 | 3 | 3 | 2.85 |

### Cost and effort

run cost 0; effort: one wrapper per vendor (integration design).

## More Information

* Reversibility: **two-way**.
* Revisit when: a vendor offers push that works without a server (e.g. platform push to the device), or a server appears (ADR-AR-0001 revisited).
* Related: ADR-BE-0004, ADR-BE-0007, ADR-AR-0006
* Catalog: design/integration/catalog.json
