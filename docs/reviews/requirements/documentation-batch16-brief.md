# Checklist audit · Requirements (step 4.2) — documentation batch 16 (Issues & Gate groups 1 and 2, 14 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD; no GitHub issue, label or setting changed. When you need to run something, clone with `git clone --shared . /tmp/<name>` (/tmp is small); delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Seven documentation parts are closed. This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Issues & Gate**, groups 1–2 (checkpoints 1.1–2.8).

Changed: `.github/ISSUE_TEMPLATE/feature_request.md` and `bug_report.md` rewritten (finding D16-F-01: the bug template used the non-existent label type:defect); `docs/planning/handoff-record.md` 0.10.0 §12 issues and gate rules. No GitHub issue, label or workflow was changed.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch16.json` (10 pass, 4 partial). Look hardest at:
- **The templates against checkpoints 2.2, 2.6, 2.7** and the issue body of 3.1–3.4 (title with FEAT-NNN, user story, acceptance criteria checkboxes, links, sub-tasks, definition of ready); the severity scale against `observability/observability-design.json`; do the labels exist (`gh label list` is read-only)?
- **§12** against 2.3, 2.4, 2.5, 2.8; `SECURITY.md`.
- **Group 1** against the inventories and the map (counts: 204 features with components, 22 local state only, 169 with operations, E7 the only orphan, 79 new components).
- **Verdicts:** any pass that is really partial, or the reverse; is listing #338–#340 for the Developer (not closing them) right?
- **Side effects:** templates are not workflows (no CI change); every check.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 14). 5. Last line exactly: `TAG: RQ-DOC-B16 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B16-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 minors are fixed (`documentation-batch16.json` › `round_1`; verdicts unchanged 10 pass, 4 partial): the feature template has an architecture-reference link and an optional "Implementation notes" section, and shows Must / Should / Could → priority:P1 / P2 / P3; `handoff-record.md` 0.10.1 §12 says what the area:* labels are (platforms and kinds of work, plus two older page labels) and that page, risk, release and owner labels wait for the Developer; notes 1.3, 1.4, 1.6, 2.2, 2.3 name their scope. Check these and that nothing else changed.
