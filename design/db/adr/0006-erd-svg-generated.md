# ADR-0006 — ERD pictures: SVG generated from the DrawDB snapshots

- Status: **accepted** · Date: 2026-12-10 (developer ruling, checklist batch 1) · Decider: Developer (data owner) · Proposed by: db-claude lane

## Context
The checklist wants one SVG per level, but the DrawDB MCP has no SVG export.

## Options
- generate SVG from the exported DrawDB JSON (chosen)
- manual export from the canvas
- no SVG

## Decision
`tools/db-design/gen_docs.py` draws `design/db/erd/<level>_erd.svg` from `<level>_erd.json` (same positions, areas, tables, links). `--check` fails when a picture is out of date.

## Consequences
The pictures can never drift from the diagram; the DrawDB JSON stays the source.
