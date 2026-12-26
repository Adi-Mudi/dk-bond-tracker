# Contributing

This project is open source ([MIT licence](LICENSE)). Everyone is welcome to read, download and change the code, and to send a pull request.

## Send a change

1. Open an issue first and say what you want to change, or pick an open one.
2. Fork the repository and make a branch from `feat`.
3. Run `make setup` once, then `make test`, `make lint` and `make check` before you send it.
4. Open a pull request **into `feat`**. Say what changed, why, and how you tested it. Say so if an AI tool wrote code.
5. Write commits as Conventional Commits (Example: `fix(app-shell): keep the menu open`): subject at most 72 characters, and say why in the text below it. When `feat` has moved on, merge it into your branch; do not rebase what you pushed.
6. The checks must be green. The maintainer reviews it and decides; an answer can take some days.

The rules: [source](docs/source-policy.json), [code](docs/coding-standards.json), [review](docs/review-checklist.json).

Your change is under the same MIT licence. Please keep it small, one topic each.

- The screens in `design/frontend/stitch/confirmed/` are locked: propose a change in an issue, do not edit them.
- `legacy/` is the old app and is not changed.
- Never put real bond data, account data, keys or passwords in code, tests, issues, pictures or logs.
- Report a weakness privately ([SECURITY.md](SECURITY.md)), not in an issue.
- An app you build yourself needs your own signing key and app id. Only the maintainer releases DK Bond Alert.

## How the project team works

Working agreements of the build (implementation step 1; `docs/build/build-plan.json` S06 and S11). Agreed under the Developer's delegation of 2026-12-17, PROVISIONAL until the Developer signs.

1. **Issue first:** every feature or fix starts as a GitHub issue that names its feature id (`FEAT-NNN`).
2. **Branch:** all work of the team is on `contract-upgrade`; a pull request goes into `feat` only. After each merge the branch moves to the new `feat` by fast-forward (`make sync`) before new work starts. Other branches and `legacy/` are never touched.
3. **Checks before a pull request:** pytest, flutter analyze/test, contract lint, `tools/versioning/check_versions.py`, `tools/versioning/check_locks.py`, `tools/structure/check_structure.py`. They also run by themselves before every commit and push (`tools/git-hooks/`, switched on by `make setup`); a commit with a mistake is not made. CI repeats them.
4. **Review:** two independent reviewers (AGY first: tester and security; Kimi last: developer) check every batch; the author never approves their own work. AI agents never merge code: from the Foundation on, the Developer merges code pull requests (rule 20.6). Documentation pull requests are merged by Claude after both reviewers pass.
5. **Size:** one feature at a time; a slice is built, reviewed and merged in at most 5 working days, with at most 1 contract change set, in pull requests of at most 400 changed lines.
6. **AI use:** AI agents write and review under `AGENTS.md`; they never sign, release, or hold keys or secrets. AI-written code meets the same Definition of Done.
7. **Hours and communication:** the build runs every working day; the Developer is asked only for decisions and acceptances, in plain words, with a recommendation. Reviewers reply through `hc send`. Decisions are written in git (ADRs, gate records), never only in chat.
8. **Pairing:** no human pairing (one person); each change is paired with an independent AI review instead.
9. **Documentation** is updated in the same change as the code it describes.
10. **Record format (the Developer's rule, 2026-12-21):** Markdown is only for README files, agent files (`AGENTS.md`, `CLAUDE.md`), this file and similar guides. Every new plan, status, register, decision and log is a JSON file with an id, a status, an owner and a date per item, checked by a script (`tools/build-plan/check_build_records.py`). YAML is used only where a tool needs it (CI, OpenAPI, Liquibase).
