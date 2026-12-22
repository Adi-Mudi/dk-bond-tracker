# Requirements audit · documentation checklist batch 18 — User Docs (41 checks, the last part)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. To run anything, clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and `git -C <clone> checkout --quiet <commit>`. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch; if a folder exists, clone into a new name (`/tmp/audit_agy2`). Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/02_documentation.json` › subtab "Documentation — User Docs" (groups 1–12, 41 checkpoints). Its lead says articles are written per release as features ship; before implementation the docs **plan** is what can exist. The app has one owner, no other roles, English only, no public API, and is published on GitHub Releases (no Play store). Record: `docs/reviews/requirements/documentation-batch18.json` (rows with verdict, where, note; finding D18-F-01).

## 1. What to audit
- For each of the 41 rows: is the verdict right (pass / partial / n/a) and is the evidence real? A pass needs the thing to exist now; partial = written but not yet used; n/a needs a true reason (check `docs/planning/problem.md`, `stakeholders.md`, `design/nfr/nfr-design.json` i18n, `design/deployment/deployment-design.json`, `SECURITY.md`).
- `docs/planning/user-docs-plan.md`: correct facts (settings, limits and rule ids, messages, legal pages, accessibility, release channel)? Does it follow the owner rulings — nothing is ever shared, exported or sent (FE-S-06); COMING SOON never described as working; glossary words?
- `docs/reviews/requirements/check_user_docs.py`: does it check what the plan says (header, Type = folder, How to titles, alt text, version-tagged screenshots, retired words, share wording)? Try it on a scratch article inside your clone.
- `docs/release_note_template.json` 2: version-1 sections, no CSV or export, data-loss wording rule kept, `config/scripts/release-checklist.sh` still satisfied (signing_model, migration_flow).
- Planning pages (`pre-implementation-flowchart.html`, `pre-implementation-sequence.html`): true status.
- Run in your clone: `tools/versioning/check_versions.py --base origin/feat` (fetch `origin feat` into the clone first, or run it in the main repo at the audited commit), `check_locks.py`, `check_user_docs.py`, `gen_glossary.py --check`, `gen_traceability.py --check`, `gen_handoff_files.py --check`, and `tools/structure/check_structure.py --root <clone> --stages overview,requirements --exclude legacy`.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings table: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 41. Last line exactly: `TAG: RQ-DOC-B18 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B18-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Both auditors passed round 1 with minors (record › `round_1`). Fixed: `docs/planning/user-docs-plan.md` §6 (alert history 90 days by default, an owner setting of 1 to 365 days), `docs/release_note_template.json` plan field (→ docs/planning/user-docs-plan.md §5), record changed_files (design-status.html removed). Check these three, that nothing else changed (`git diff 986a5012 <commit>`), and re-run the checks. Never run rm.
