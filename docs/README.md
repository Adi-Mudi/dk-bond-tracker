# DK Bond Tracker — Documentation

Entry point (ADR-003, 2026-11-29). One line per folder — what it contains. The machine-readable surface map is [INDEX.json](INDEX.json).

```
docs/
├── README.md                                  # this file — entry point
├── planning/glossary.csv                     # Glossary (GL.1-GL.10): one plain meaning per term (aliases, status, owner, sweep)
├── planning/                                  # four living docs — whole app, updated in place
│   ├── feature-inventory.html             # FI — Level 1  (FEAT-NNN allocated here; living HTML per FI.1)
│   ├── component-inventory.html           # CI — Level 2 (living HTML per CI.1)
│   ├── feature-component-map.csv           # FCM — Level 3A (living CSV per FCM.1)
│   ├── domain_model/                        # Domain model (JSON + class puml + master ER puml)
│   └── traceability-matrix.csv             # RTM — Level 3B (living CSV per RTM.1)
├── features/                                  # one spec file per feature   [reserved — spec stage]
│   └── FEAT-001-[name].md …                  # ID matches Feature Inventory and RTM
├── contracts/                                 # four contract levels per feature  [reserved — contract stage]
│   ├── shared-conventions.md
│   └── FEAT-NNN-[name]/L1..L4 .yaml           # FE↔Controller / Controller↔Service / Service↔Repository / Repository↔DB
├── design/                                    # design docs: foundations · guidelines · patterns · governance · changelog (ADR-004)
│   ├── README.md                           # design entry + reading order
│   ├── foundations/themes.md               # 4 locked themes · Nordic PRIMARY
│   ├── guidelines/overview.md              # routing map to guideline sources
│   ├── patterns/README.md                  # pattern index (recipes)
│   ├── governance.md                       # owners · status · deprecation
│   └── changelog.md                        # design change log
├── architecture/
│   └── decisions/
│       ├── 001-docs-structure.json            # ADR series — numbered, never renumbered
│       ├── 002-docs-folder-tree.json            # superseded by 003
│       ├── 003-planning-stage-tree.json       # planning-stage tree (current)
│       └── 004-design-docs-folder.json        # design docs folder (current)
├── onboarding/
│   └── setup.md                           # how to run the project locally  [reserved — root README covers today]
├── requirements/                              # PSRS suites (born-JSON, per initiative)
├── design_audit/                              # design-audit HTML artifacts
└── [root JSON docs]                          # architecture/RTM add-position, brainstorm, INDEX, misc (see INDEX.json)
```

| Folder | What lives there | Status |
|---|---|---|
| `planning/glossary.csv` | Glossary — alphabetical term definitions (meaning, aliases, status, source), GL.1-GL.10 | **exists** |
| `planning/` | FI · CI · FCM · RTM — the app-wide planning truth (226 features tracked in FI) | **exists** |
| `features/` | One spec per feature, `FEAT-NNN-[name].md` | reserved (DOC.14) |
| `contracts/` | `shared-conventions.md` + per-feature L1–L4 yaml | reserved (DOC.14) |
| `design/` | Design docs: foundations · guidelines · patterns · governance · changelog | **exists** |
| `architecture/decisions/` | ADR series `NNN-title` | exists (001–004) |
| `onboarding/` | `setup.md` — run the project locally | reserved (README §setup covers today) |
| `requirements/` | PSRS requirement suites (JSON) | exists |
| `design_audit/` | Audit report HTML | exists |

**ID rule:** `FEAT-NNN` is allocated once in `planning/feature-inventory.html` and referenced identically by the FCM, the RTM, and the global PRD/RTM. Legacy page ids (watchlist `A1–H7`, goals `G01–G36`) stay as a mapping column until page docs migrate (DOC.15).

**Other surfaces:** design/lock docs live in `frontend/confirmed/` (see its `INDEX.json`); session plans in `.IDE_Plans/` (gitignored); root `README.md` covers onboarding today.
