# Restructure run — 2026-12-08

Written on 2026-12-20 from the git history; no record was kept on the day itself. PROVISIONAL until the Developer signs at step 6.2.

| | |
|---|---|
| Order | the Developer, 2026-12-08: folders first, content later (issue #348, closed 2026-12-08) |
| Standard | `tools/structure/structure.json` 1.0.0 (today 1.2.0); tailoring in `docs/adr/0001-folder-structure.json` |
| Landed | pull request #349 and the commits below |

## What was found

The first check reported 183 errors: 152 missing folders or files, 12 unknown top-level items, 12 doubled files, 7 names in the wrong letter case.

## What was moved

| Commit | Step |
|---|---|
| `887366ac` | folder skeleton; contracts, database, design, front end and documents moved to their new places (465 files) |
| `a8b4b9a9` | unwanted old files moved to a second legacy folder, today `legacy/pre-professional/`; paths corrected (292 files) |
| `aff95ac0` | README, launcher scripts, documentation maps, CODEOWNERS |
| `dcb7694f` | stage locks (ADR-0002) |
| `bf92c404` `34469c1e` `d9fd4e92` `99bb9dc4` `f09ac9e3` `1cfe4f42` | automatic checks made to fit the new folders |

## How it was verified

The structure check runs on every pull request. On 2026-12-20 it reports 0 errors and 1 known warning on the tracked repository, `legacy/` left out.

## Still open

- `pyproject.toml` and the two requirement files move to `backend/` when the code starts (condition C5).
- The two release scripts in `scripts/` move to `config/scripts/` with the release work.

## Exit

The folders match the standard. The open moves belong to the build phase. Exit signed PROVISIONAL by the PM (Claude) under the Developer's delegation, 2026-12-20.
