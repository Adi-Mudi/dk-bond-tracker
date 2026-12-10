## Summary

## Issue

Closes #

## Gates

- [ ] pytest green
- [ ] flutter analyze + test green
- [ ] structure-check green
- [ ] docs updated in the same change

## Database changes (only when `db/` or `design/db/` changed)

- [ ] DrawDB MCP changed first; JSON/SVG/SQL exported; `gen_docs.py`, `gen_coverage.py`, `gen_locks.py`, `build_changelog.py --check` clean
- [ ] `tools/drawdb/check_levels.py` 0 errors on all three levels
- [ ] new `db/changelog/vNNN/` only (released versions never edited); labels set; requirement / gap ids in changeset comments
- [ ] risk tier: Low / High (High = rehearsal on heavy load + restore test; `design/db/migration-plan.md`)
- [ ] change request recorded if a signed lock changed (`gen_locks.py --change-request`)

## Files changed

