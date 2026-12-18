---
name: Feature (one per FEAT-NNN)
about: The work order for one approved feature spec — one feature, one issue
title: "[FEAT-NNN] "
labels: ['type:feature']
---

<!-- Title: [FEAT-NNN] plain description, exactly as in docs/planning/feature-inventory.csv. One issue per feature. -->

## User story

<!-- One sentence from the feature spec. -->

## Acceptance criteria

<!-- Numbered, copied from the spec; the reviewer ticks each one. Happy path, error cases and edge cases. -->
- [ ] 1.

## Links

- Feature spec: `docs/specs/FEAT-NNN…`
- Feature map row: `docs/planning/feature-component-map.csv` (components, contract operations, tables, Depends On)
- Traceability row: `docs/planning/traceability-matrix.csv`
- Requirement IDs (NFR, security, interface) from the feature row:
- Architecture reference: `design/architecture/` and the back-end design section for the feature folder (`design/backend/feature-folder-map.json`)
- Blocked by: #<!-- issues matching the map's Depends On -->

## Implementation notes

<!-- Optional; leave blank if none. -->

## Planning

- Priority (Must / Should / Could → label priority:P1 / P2 / P3):
- Risk class (High / Normal / Low, from the Feature Inventory):
- Release / milestone:
- Owner:
- Feature flag (name, default, removal issue) — only for flagged features:

## Security impact

Does this change touch authentication, authorisation, personal data or secrets? **yes / no** — if yes, say how; a security review is required.

## Sub-tasks

<!-- Steps of more than one day, as checkboxes (not separate issues). -->
- [ ]

## Definition of ready

- [ ] Feature spec approved
- [ ] Acceptance criteria written above
- [ ] Designs and contracts it uses are tagged

<!-- Close only when every acceptance criterion is ticked and CI passes; the closing pull request sets the traceability row to Verified with the build. -->
