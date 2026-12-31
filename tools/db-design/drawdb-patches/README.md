# Our three changes of DrawDB

We draw the database with the DrawDB build of `anatoly-lab/drawdb-mcp`. Three repairs of our own stand on top of it. They are kept here, so they cannot get lost with one computer.

| Patch | Our commit | What it does |
|---|---|---|
| `0001-subject-areas.patch` | `e14dd0b`, 2026-12-05 | an export can be opened in the drawing page, and an import keeps its areas |
| `0002-relationship-ends.patch` | `10e7498`, 2026-12-08 | an export stops when a connection leads to a table or column that does not exist |
| `0003-dialect-at-confirm.patch` | `674789f`, 2026-12-09 | an import takes the kind of database from its file |

- **Base:** <https://github.com/anatoly-lab/drawdb-mcp>, tag `v2.0.0-beta.3`, commit `3d686dabad3e59fd4244ce417fe3f98aaaab1835` of 2026-08-02.
- **Licence:** AGPL-3.0-only, as DrawDB itself. That holds for these patches too, not for the rest of our project. They are a tool on the computer and never part of the app.
- **Result:** the tree `0f761360e5d7f138560476fcc5b8a6fcd763b19d`. Proved on 2026-12-31: base and patches give exactly the tree of our commit `674789f`.
- **Weaknesses:** the daily search looks at the tag of the makers, not at these three changes.

## Build it again

It needs Git, Node.js 20 from 20.19 on, or 22.22 and newer, and pnpm 8.15.0. PATCHES is the full path of this folder.

```bash
git clone https://github.com/anatoly-lab/drawdb-mcp.git
cd drawdb-mcp
git checkout 3d686dabad3e59fd4244ce417fe3f98aaaab1835
git apply --index "$PATCHES"/*.patch
git write-tree        # must say 0f761360e5d7f138560476fcc5b8a6fcd763b19d
pnpm install
pnpm build
```

The build itself was not repeated for this proof; the commands are the ones of the makers' README.
