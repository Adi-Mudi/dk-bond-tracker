# DK Bond Tracker — system architecture

The zoomed-out map of the app: one Android app on the owner's phone, made of a Flutter app shell, an embedded Python engine, a SQLite database, a log folder and secure storage. There is no server.

## Where to read

| File | What it holds |
|---|---|
| `architecture-design.json` | the architecture description: overview, context, containers, decisions, quality and risks |
| `workspace.dsl` | the one C4 model: context, container and deployment views |
| `nodes.json` | every part of the model with its ID (CNT-01 app shell, CNT-02 engine, CNT-03 database); the pictures show the same IDs |
| `dynamic-views.dsl` | four step-by-step flows on the same model |
| `context-partners.json`, `container-edges.json` | outside systems; every connection with its protocol |
| `adr/` | eight system-level decisions (MADR 4.0) |
| `quality-scenarios.json`, `risk-register.json` | measurable quality goals; risks, non-risks and technical debt |
| `*.svg` | one picture per diagram, drawn from the sources above |
| `lock-record.json` | the architecture lock: file checksums, exceptions, open items |
| `locks/` | signed outline (pass 1) lock records |
| `system-architecture-overview.html` | animated companion picture |

`dk_bond_tracker_domain_model_v1.json` and the two `.puml` files are the early domain model (2026-12-02), kept as the recorded input of the database design. Where they differ from the database design or the contract, the later designs win (for example: alert retention is an owner setting, not a fixed 90 days).

## How to read the diagrams

A solid line is a call that waits for its answer. A dashed line is work done in the background, through an in-process queue or the outbox table. On the animated page `system-architecture-overview.html` every line is dashed because it moves; there the colour tells the kind of connection.

## How to check the model

Run `config/scripts/check_drawings.sh` (Structurizr and PlantUML, versions inside; Java 21). It runs `validate` and `inspect -severity error,warning` on `workspace.dsl` and `dynamic-views.dsl` and compares the pictures. GitHub runs it on every pull request that changes this folder.

The pictures (`*.svg`) are drawn after every change of a source with `config/scripts/check_drawings.sh write`. They are never edited by hand. Then `python3 -B config/scripts/check_nodes.py` compares the model, `nodes.json` and the pictures.

## Changing anything here

Locked 2026-12-17 (PROVISIONAL until the Developer signs). A change needs a change request in `architecture-design.json` › `change_requests`, an impact check, approval, a new version and new checksums. `python3 -B tools/versioning/check_locks.py` reports any locked file that changed.
