# build

Build records, in JSON, checked by `tools/build-plan/check_build_records.py`.

- `build-plan.json`: the plan, with milestones, risks, conditions, RACI, training and signatures as lists
- `feature-order.json`: all 239 features in build order, each with its status
- `stepN-checklist-status.json`, `stepN-gate.json`: points and gate of steps 1 to 4 (numbers of tools kit 2.5.557: step 3 is Protect the source, step 4 is Foundation)
- `foundation.json`: the parts of the foundation and how a feature uses them; its `lock_state` must be Frozen before the first code of a new feature
- `old-branches.json`: the branches that GitHub had on 2027-01-02 without an issue number in their names; only they may come without one, and the file goes away with them
- `standards-register.json`: standards cited by the checklists (generated)
- `workshop-kit.sha256`: the checksum of every file of the tools kit

## This project's own checklists

The kit in `tools/workshop-kit/` is replaced as a whole and never edited; what is ours stands here (Developer 2026-12-26 and 2026-12-30).

| File | What it holds |
|---|---|
| `docs/build/feature-order.json` | The order of the features and the state of each |
| `docs/build/step1-checklist-status.json` to `docs/build/step6-checklist-status.json` | Our answers to kit steps 1–6, each with a gate file (`docs/build/step1-gate.json` to `docs/build/step6-gate.json`) |
| `docs/build/features/` | Our answers to kit steps 7–18: a folder for each feature, a record for each checklist |
| `docs/reviews/kit-audit/` | The full audit from 2026-12-30: every point of the kit answered from scratch, one file for each subtab; `progress.html` shows the state |
| `docs/review-checklist.json` | What a reviewer checks on a pull request |
| `docs/planning/release_checklist.json` | What is checked before a release |
| `design/db/operations/readiness-checklist.json` | What is checked before the database goes live |

- The answers in these records are `pass`, `partial`, `pending` or `n/a`; `partial` names the step, feature or issue that closes it.
- `python3 -B tools/build-plan/check_feature_checklists.py` and `python3 -B tools/build-plan/check_build_records.py` check them. `python3 -B tools/build-plan/check_kit.py` proves that the kit is unchanged, against `docs/build/workshop-kit.sha256`.
- `tools/build-plan/kit_audit.py` writes, takes and checks the answers of the full audit; its first lines name every command. There the answers are `pass`, `fail` or `n/a`; a `pass` and an `n/a` have a proof: file, line and words copied from that line. Each main tab has two rounds: check, repair, check, repair. Each round is read by one fresh Claude Code session, never the builder; round 2 begins only after all repairs are complete and every check is green. (Only round 1 of main tab 1, the answers `tab01-1` to `tab01-4`, came from four Kimi.) A main tab may finish with points that stay `fail`; `report-<tab>.html` in `docs/reviews/kit-audit/` shows each with its reason. Each such point stands in one group of reasons in `roots.json`, for example "On hold, decided by you"; the check refuses a point without a reason and a good point with one. A point on hold never counts as good. Each also says what closes it: a feature, a main tab, a day, an event, "never" or "not decided". `kit_audit.py check` names the points that are due, and stays green. Then all work stops until the Developer says that the next main tab begins (`AGENTS.md`, Full audit).

## For auditors

Read `tools/workshop-kit/AGENTS.md` first and then this file, before every audit and every batch, also in a second round. Then read the brief: it names the batch, its checklists and our records. Audit only that batch, against the kit condition and the evidence in our record. An auditor changes no project file.

## Every document: format, owner, day of the last reading

- A record is a JSON file. `tools/records/check_formats.py` refuses any other format; the allowed files stand with their reason in `tools/records/formats.json`. Every record has a form: it names its `"$schema"`, or its kind stands in `tools/records/forms.json`; `tools/records/check_forms.py` compares them. `tools/records/check_documents.py` runs every program that writes a document and compares, looks for links and paths that lead to nothing, and for vague words; its lists stand in `tools/records/documents.json`. Each code example in a document runs in `tests/integration/test_documents.py`. A page whose content is a record of the form `page.schema.json` is built by `tools/records/page_record.py` with the word build. A text record is read with `python3 tools/records/record_text.py show FILE` and written with `put FILE NEW`.
- `docs/records.json` lists every document with its owner, the day of its last reading and its version. After a new or changed document: `python3 tools/records/document_list.py --write`. After somebody really read one and it is still right: `--read FILE`.
- Every document, a finished record too, is read again after 90 days: the job `read-again` of `weekly.yml` opens one task for each document that is due, for its owner, and closes it when the new reading day is on `feat`.
