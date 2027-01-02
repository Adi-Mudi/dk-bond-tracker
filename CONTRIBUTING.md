# Contributing

This project is open source ([MIT licence](LICENSE)). Everyone is welcome to read, download and change the code, and to send a pull request.

## Send a change

1. Open an issue first with the form **Change**, or pick an open one. Every field is needed; work starts after the approval stands in it.
2. Fork the repository and make a branch from `feat`. Its name begins with the number of the issue (Example: `570-next-payment`), and so does the folder of a new work tree. GitHub refuses a pull request whose branch does not hold the number of the issue that it closes, also from a fork.
3. Run `make setup` once, then `make test`, `make lint` and `make check` before you send it.
4. Open a pull request **into `feat`**. Say what changed, why, and how you tested it. Say so if an AI tool wrote code.
5. Write commits as Conventional Commits (Example: `fix(app-shell): keep the menu open`): subject at most 72 characters, and say why in the text below it. Every commit names the issue (`#570`), and the pull request says `Closes #570`. After `make setup`, or only `python3 config/scripts/issue_number.py setup`, the hooks refuse a commit without a number, a new branch without one, and a push whose issue is closed, not approved or not there; further numbers in a text may be closed. When `feat` has moved on, merge it into your branch; do not rebase what you pushed.
6. The checks must be green. The maintainer reviews it and decides; an answer can take some days.

## How large is the change?

| Size | Limits | Way |
|---|---|---|
| **S** | at most 1 day; no new page; no change of the contract or the database; no new setting or permission | issue and pull request |
| **M** | at most 5 days, one slice; at most one change of the contract, on a page or operation that exists | short spec, then the feature loop |
| **L** | more than M, or one of these: new page, new operation, new table, new permission, new kind of personal data, new payment step, new safety control | full spec; the locked records are opened again by the form; then the feature loop |

The days are the days with commits. When the work grows, raise the size in the issue **before the next commit**. Nothing is merged under a size that is too small.

**Three ways:** *Normal*: the approval comes before the first commit. *Standard*: approved before as a kind: only documents, tests and new versions of libraries, never app code, contract, database, settings, workflows, requirements or locked records; the pull request has the label `standard-change`. *Emergency*: the app is broken for the owner; the approval comes first here too, and the pull request has the label `emergency`. Every record that belongs to the changed code is written within 2 working days. Within 5, a test that shows the mistake is merged, and the issue gets two more headings: `### Outcome and side effects`, and `### Stopgap` with the change that took it out, its own issue, or "none, because ...".

**The update robot only makes offers.** Its pull request names no issue, so it is never merged. A helper takes the offer over in an own branch with an issue and closes the pull request of the robot.

**A postponed idea** (status Deferred in the traceability matrix) starts only when the issue names its row and holds the approval.

**A repair shows its mistake:** `config/scripts/check_red_first.py` runs the tests of each `fix` commit on the code before it; one of them must be red there. So the test and the repair stand in the same commit.

**The approval is clear, not only yes.** It has six parts: the request in the Developer's own words, what is there today, what will be different, why, what was agreed and what was not, and the day and time. The issue and the approval are older than the first commit.

**Code and its records change together.** `docs/build/change-rules.json` says which record belongs to which code; `config/scripts/check_records.py` stops a pull request without it. A rule can ask for several records, and then each of them changes; a criterion counts only when a line with its number changed. A change that needs no record has the label `no-docs` and says so in its text with one of four reasons and the newest commit: `Records: none, tests only, read at 1a2b3c4`. Records that come later, in a pull request of their own, are refused. The reviewer reads the change and says if the reason is true; the owner of the release reads all reasons in the release text, and a wrong one opens the change again and corrects a rule. Before each version for the phone a tester who did not build it compares 5 changes or 10 % of all, the larger number, with the running app; the result and the read reasons stand in `docs/release/product-audits/`, and without them no app is built.

`config/scripts/check_change.py` checks all of this in every pull request (`tracking-check`) and once a day for what was left open after a merge. `--form` prints the empty form, `--issue 570` checks an issue before the first commit.

The rules: [source](docs/source-policy.json), [code](docs/coding-standards.json), [review](docs/review-checklist.json).

Your change is under the same MIT licence. Please keep it small, one topic each.

- The screens in `design/frontend/stitch/confirmed/` are locked: propose a change in an issue, do not edit them.
- `legacy/` is the old app and is not changed.
- Never put real bond data, account data, keys or passwords in code, tests, issues, pictures or logs.
- Report a weakness privately ([SECURITY.md](SECURITY.md)), not in an issue.
- An app you build yourself needs your own signing key and app id. Only the maintainer releases DK Bond Alert.

## How the project team works

Working agreements of the build (implementation step 1; `docs/build/build-plan.json` S06 and S11). Agreed under the Developer's delegation of 2026-12-17, PROVISIONAL until the Developer signs.

1. **Issue first:** every change starts as a GitHub issue with the filled form and the approval; a feature names its id (`FEAT-NNN`).
2. **Branch:** all work of the team is on `contract-upgrade`; a pull request goes into `feat` only. After each merge the branch moves to the new `feat` by fast-forward (`make sync`) before new work starts. Other branches and `legacy/` are never touched.
3. **Checks before a pull request:** pytest, flutter analyze/test, contract lint, `tools/versioning/check_versions.py`, `tools/versioning/check_locks.py`, `tools/structure/check_structure.py`. They also run by themselves before every commit and push (`tools/git-hooks/`, switched on by `make setup`); a commit with a mistake is not made. CI repeats them.
4. **Review:** two independent reviewers (AGY first: tester and security; Kimi last: developer) check every batch; the author never approves their own work. AI agents never merge code: from the Foundation on, the Developer merges code pull requests (rule 20.6). Documentation pull requests are merged by Claude after both reviewers pass.
5. **Size:** one feature at a time; a slice is built, reviewed and merged in at most 5 working days, with at most 1 contract change set, in pull requests of at most 400 changed lines.
6. **AI use:** AI agents write and review under `AGENTS.md`; they never sign, release, or hold keys or secrets. AI-written code meets the same Definition of Done.
7. **Hours and communication:** the build runs every working day; the Developer is asked only for decisions and acceptances, in plain words, with a recommendation. Reviewers reply through `hc send`. Decisions are written in git (ADRs, gate records), never only in chat.
8. **Pairing:** no human pairing (one person); each change is paired with an independent AI review instead.
9. **Documentation** is updated in the same change as the code it describes.
10. **Record format (the Developer's rule, 2026-12-21):** Markdown is only for README files, agent files (`AGENTS.md`, `CLAUDE.md`), this file and similar guides. Every new plan, status, register, decision and log is a JSON file with an id, a status, an owner and a date per item, checked by a script (`tools/build-plan/check_build_records.py`). YAML is used only where a tool needs it (CI, OpenAPI, Liquibase).
