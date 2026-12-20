---
status: accepted
date: 2026-12-17
decision-makers: Adi-Mudi (Developer) — PROVISIONAL, recorded by PM (Claude) under the Developer's delegation
consulted: AGY and OpenCode (advice through the architecture batch 4 audit — both PASS 2026-12-17)
informed: front-end and back-end implementation
id: ADR-AR-0003
reversibility: two-way
---

# Sync and async split: user requests answer at once, background work runs on the job door

## Context and Problem Statement

Some work must answer the owner immediately (screens, saves, a lookup); other work is periodic or slow (midnight run, alerts, outbox mail, update check). Which flows are synchronous and which are queued?

## Decision Drivers

* the owner waits on screen only for what they asked for
* no lost work when the app is killed
* one process, no broker
* NFR-PERF-001 / 004 budgets

## Considered Options

* user requests sync (fetch with a 30 s deadline); everything else on the in-process job door, durable through SQLite
* all fetches async with polling
* a separate worker process / WorkManager
* a message broker

## Decision Outcome

Chosen option: "user requests sync; everything else on the in-process job door", because the owner expects a lookup answer in the same screen, and the remaining work is small, periodic and safely restartable from database state (ADR-BE-0004, ADR-BE-0005).

**Y-statement.** In the context of one engine process on a phone, facing user-facing lookups and small periodic jobs, we decided for synchronous user requests and an in-process job door made durable by SQLite, to achieve simple, restart-safe background work, accepting that jobs run only while the app runs.

### Consequences

* Good, because one rule for implementers: request-reply for user actions, job door for the rest
* Good, because durability from job_run and feedback_outbox rows — no broker to run
* Good, because jobs share the same service functions as HTTP
* Bad, because jobs run only while the app runs; missed work is caught up at the next start (HO-S4-01)
* Bad, because a slow user lookup holds a request thread up to 30 s
* Bad, because no parallel job execution (one job thread)

### Confirmation

the async catalog (design/backend/async-jobs/async-catalog.json) lists every job with producer, consumer, timeout and idempotency; tests per job are planned in the back-end test design.

## Pros and Cons of the Options

### Sync user requests + job door

* Good: simple, durable via SQLite
* Bad: jobs only while the app runs

### All fetches async

* Good: no long requests
* Bad: polling UI, more states

### Worker process / WorkManager

* Good: runs when the app is closed
* Bad: a second process and lifecycle; not needed for v1

### Message broker

* Good: standard async
* Bad: a broker on a phone for one user

### Scoring (1 = poor … 5 = best, weights from the decision criteria in architecture-design.json › decisions.pass1.criteria)

| Option | Privacy 30 % | Reliability 25 % | Effort 20 % | Run cost 15 % | Reversibility 10 % | Total |
|---|---|---|---|---|---|---|
| Sync + job door | 5 | 4 | 5 | 5 | 4 | 4.65 |
| All async | 5 | 4 | 3 | 5 | 4 | 4.25 |
| Worker / WorkManager | 5 | 4 | 2 | 5 | 3 | 3.95 |
| Broker | 4 | 4 | 1 | 4 | 2 | 3.2 |

### Cost and effort

run cost 0; effort: the chosen option needs one scheduler and one queue in the engine.

## More Information

* Reversibility: **two-way**.
* Revisit when: the owner needs alerts while the app is closed (then WorkManager or a foreground service — async-outline HO-S4-01).
* Related: ADR-BE-0004, ADR-BE-0005, ADR-AR-0001
* Design: design/backend/async-jobs/
* Quality scenarios: reliability (batch 5)
