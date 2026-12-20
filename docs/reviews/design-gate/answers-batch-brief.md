# Audit brief: the Developer's answers and the import of the old app's data

Read-only audit of the commit named in the message; range = `origin/feat` to that commit. Make a fresh clone in your own folder. Never run rm. Do not touch the connected phone or the emulator.

The Developer's answers of 2026-12-20: lowest Android 9; release 1 February 2027; all of version 1 is Must; no paid security check, open source; the new app must install as an update of the old one and convert the data on the user's phone; a bought bond with missing details goes to the Watchlist; ten MVP parts checked one by one; darker line around the typing boxes; other small points are decided by Claude as PROVISIONAL defaults.

Check:
- **A** `design/db/operations/legacy-import.md`: every field against `legacy/src/db.py` and `design/db/schema.sql` (types, CHECKs, triggers B1, B2, B4, B7, B17), the crash table of §2, the TDS formula against the CHECK of `monthly_payment`, rows that could be lost, missed old columns.
- **B** The corrected `inputs_baseline.md`, the start sequence D8-3 in `runtime-outline.json`, report CR-019 and the database locks.
- **C** The signing key record in `deployment-design.json` (certificate of the published APKs 1.0.8, 1.0.9, 1.0.12; no secret in the repository).
- **D** Android 9 (API 28) everywhere: NFR register, its document, test plan, constraints, contract catalog (CR-API-14), architecture model and picture; no other live text may still say API 24.
- **E** `open-questions.md`, `design-constraints.md`, `implementation-readiness.html` (MVP table: feature IDs against `feature-inventory.csv`) agree with each other.
- **F** FE-S-12: `error_strip_form.html` changed in five border colours only; picture, Stitch source record, `developer-list.json`, gaps report, token `border-field`.
- **G** `docs/reviews/agents/agents-md-additions.md`: clear, complete against `docs/reviews/agents/batch01…04`, no clash with AGENTS.md beyond its correction table. AGENTS.md itself is unchanged.
- **H** Whole repository: versions, locks, contract lock, all `--check` generators, database tests, structure check.

Reply: 1 commit, 2 findings table (number, REAL or MINOR, what, evidence, fix), 3 parts A to H, last line the TAG.
