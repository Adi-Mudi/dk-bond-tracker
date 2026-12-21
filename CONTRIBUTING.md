# Contributing

Working agreements of the build (implementation step 1; `docs/build/build-plan.json` S06 and S11). Agreed under the Developer's delegation of 2026-12-17, PROVISIONAL until the Developer signs.

1. **Issue first:** every feature or fix starts as a GitHub issue that names its feature id (`FEAT-NNN`).
2. **Branch:** all work is on `contract-upgrade`; a pull request goes into `feat` only. Other branches and `legacy/` are never touched.
3. **Checks before a pull request:** pytest, flutter analyze/test, contract lint, `tools/versioning/check_versions.py`, `tools/versioning/check_locks.py`, `tools/structure/check_structure.py`. CI repeats them.
4. **Review:** two independent reviewers (AGY: tester and security; OpenCode: developer) check every batch; the author never approves their own work. AI agents never merge code: from step 3 on, the Developer merges code pull requests (rule 20.6). Documentation pull requests are merged by Claude after both reviewers pass.
5. **Size:** one feature at a time; a slice is built, reviewed and merged in at most 5 working days, with at most 1 contract change set, in pull requests of at most 400 changed lines.
6. **AI use:** AI agents write and review under `AGENTS.md`; they never sign, release, or hold keys or secrets. AI-written code meets the same Definition of Done.
7. **Hours and communication:** the build runs every working day; the Developer is asked only for decisions and acceptances, in plain words, with a recommendation. Reviewers reply through `hc send`. Decisions are written in git (ADRs, gate records), never only in chat.
8. **Pairing:** no human pairing (one person); each change is paired with an independent AI review instead.
9. **Documentation** is updated in the same change as the code it describes.
10. **Record format (the Developer's rule, 2026-12-21):** Markdown is only for README files, agent files (`AGENTS.md`, `CLAUDE.md`), this file and similar guides. Every new plan, status, register, decision and log is a JSON file with an id, a status, an owner and a date per item, checked by a script (`tools/build-plan/check_build_records.py`). YAML is used only where a tool needs it (CI, OpenAPI, Liquibase).
