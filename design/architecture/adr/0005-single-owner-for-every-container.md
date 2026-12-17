---
status: proposed
date: 2026-12-17
decision-makers: Adi-Mudi (Developer) — PROVISIONAL, recorded by PM (Claude) under the Developer's delegation
consulted: AGY and OpenCode (advice through the architecture batch 4 audit; accepted only after both pass)
informed: front-end and back-end implementation
id: ADR-AR-0005
reversibility: two-way
---

# One owner for every container and context: the Developer

## Context and Problem Statement

Team Topologies asks for one owning team per container. The project has one person and two AI auditors.

## Decision Drivers

* clear accountability
* no hand-offs between teams
* review independence

## Considered Options

* the Developer owns every container and context; AGY and OpenCode review
* split ownership between invented roles
* no explicit ownership

## Decision Outcome

Chosen option: "the Developer owns every container and context; AGY and OpenCode review", because there is one person; naming roles that do not exist would hide that, and two independent reviewers cover the four-eyes need.

**Y-statement.** In the context of a one-person project, facing the one-team-per-container rule, we decided that the Developer owns every container and context with AI auditors as reviewers, to achieve clear accountability, accepting a bus factor of one.

### Consequences

* Good, because one accountable owner everywhere (CODEOWNERS @Adi-Mudi)
* Good, because no coordination cost
* Bad, because a single point of knowledge (bus factor 1) — mitigated by written designs, ADRs and runbooks
* Bad, because self-approval — mitigated by independent auditor review of every batch

### Confirmation

CODEOWNERS lists the Developer for every top-level area; every design batch carries both auditors' verdicts.

## Pros and Cons of the Options

### Developer owns all

* Good: true to the team
* Bad: bus factor 1

### Invented role split

* Good: looks like a team
* Bad: fiction

### No ownership

* Good: none
* Bad: nobody accountable

### Scoring (1 = poor … 5 = best, weights from the decision criteria in architecture-design.json › decisions.pass1.criteria)

| Option | Privacy 30 % | Reliability 25 % | Effort 20 % | Run cost 15 % | Reversibility 10 % | Total |
|---|---|---|---|---|---|---|
| Developer owns all | 5 | 4 | 5 | 5 | 5 | 4.75 |
| Invented split | 5 | 4 | 3 | 5 | 4 | 4.25 |
| No ownership | 5 | 2 | 4 | 5 | 3 | 3.85 |

### Cost and effort

no cost.

## More Information

* Reversibility: **two-way**.
* Revisit when: a second person joins the project.
* Related: ADR-AR-0001, observability response_2026_12 (one-person accepted limit)
* Team: architecture-design.json › inputs.team
