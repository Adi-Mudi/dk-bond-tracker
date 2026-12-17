---
status: proposed
date: 2026-12-17
decision-makers: Adi-Mudi (Developer) — PROVISIONAL, recorded by PM (Claude) under the Developer's delegation
consulted: AGY and OpenCode (advice through the architecture batch 4 audit; accepted only after both pass)
informed: front-end and back-end implementation
id: ADR-AR-0007
reversibility: one-way
---

# Hosting: everything runs on the owner's phone; signed APK distributed by GitHub Releases

## Context and Problem Statement

Where does the system run, and how does it reach the phone?

## Decision Drivers

* privacy
* cost 0
* no operations
* Android only (platform scope)

## Considered Options

* on-device only; signed APK on GitHub Releases, sideloaded; staging on a test phone first
* Google Play distribution
* cloud hosting for any part

## Decision Outcome

Chosen option: "on-device only; signed APK on GitHub Releases, sideloaded", because it matches the local-first style, costs nothing, and keeps the owner in control of updates; Play adds listing rules and data-safety work not needed for one owner in v1.

**Y-statement.** In the context of a local-first app for one owner, facing distribution and hosting, we decided to run everything on the phone and distribute the signed APK through GitHub Releases, to achieve cost 0 and owner control, accepting manual installs and roll-forward-only fixes.

### Consequences

* Good, because no hosting cost or region choice — the region is the owner's phone (India)
* Good, because every installed APK is signed with one release key, so Android accepts only genuine updates
* Bad, because no automatic updates — the owner installs each release; Android blocks downgrades, so fixes roll forward
* Bad, because sideloading needs "install unknown apps" permission for the installer

### Confirmation

today release.yml creates the version tag and the GitHub Release only. By design (built in Implementation): CI builds and signs the APK and attaches it to the release, and scripts/check-release-signature.sh verifies it (deployment design).

## Pros and Cons of the Options

### On-device + GitHub Releases

* Good: cost 0, no store rules
* Bad: manual installs

### Google Play

* Good: automatic updates
* Bad: listing, data-safety form, review — not needed for v1

### Cloud hosting

* Good: none for this app
* Bad: contradicts ADR-AR-0001

### Scoring (1 = poor … 5 = best, weights from the decision criteria in architecture-design.json › decisions.pass1.criteria)

| Option | Privacy 30 % | Reliability 25 % | Effort 20 % | Run cost 15 % | Reversibility 10 % | Total |
|---|---|---|---|---|---|---|
| On-device + GitHub | 5 | 4 | 5 | 5 | 4 | 4.65 |
| Google Play | 4 | 4 | 3 | 5 | 4 | 3.95 |
| Cloud hosting | 1 | 4 | 2 | 1 | 2 | 2.05 |

### Cost and effort

run cost 0 (GitHub free tier); effort: the tagging workflow exists; the APK build and signing steps are implementation work (deployment design).

## More Information

* Reversibility: **one-way** — reviewed by both auditors before acceptance.
* Revisit when: the app is offered to other people (then Play and its rules — deployment design keeps them in view).
* Related: ADR-AR-0001, design/deployment/adr/0001-rollout-staging-then-install.json
* Deployment views: workspace.dsl Release, Staging
