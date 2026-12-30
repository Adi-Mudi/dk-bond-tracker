# Design Documentation

Entry point for the design layer (ADR-004, community-researched structure · 2026-11-29).

**Reading order (community practice — overview routes to specifics):**
1. `README.md` (here) — what the design layer is and where things live
2. `foundations/` — tokens & themes (colors, typography, radius, the 4-theme matrix)
3. `guidelines/` — UX rules, chrome contract, accessibility, microcopy (routing pages)
4. `patterns/` — repeated-layout recipes
5. `governance.json` — owners, status lifecycle, review & deprecation path
6. `changelog.md` — design change log

```
docs/design/
├── README.md                 # this file — entry + reading order
├── foundations/
│   └── themes.json            # 4 locked themes · Nordic Mist PRIMARY · token sources
├── guidelines/
│   └── overview.md          # routing map → the essentials that hold the rules
├── patterns/
│   └── README.md            # pattern index (recipes, not components)
├── governance.json            # ownership · status · deprecation · drift watch
└── changelog.md             # design change log
```

**Boundary (ADR-004):** this folder holds design DOCS only.
- Stitch-locked UI designs → `design/frontend/stitch/confirmed/` (Q13: design edits via Stitch ONLY)
- Architecture diagrams (excalidraw) → `src/design/`, indexed by `../design_catalog.json`
- Audit reports → `../design_audit/`
- Design decisions needing a record → ADR series in `../architecture/decisions/`

This folder links to those sources — it never duplicates them (fix the source, then the mirror).
