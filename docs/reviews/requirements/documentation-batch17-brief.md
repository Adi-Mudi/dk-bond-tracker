# Checklist audit · Requirements (step 4.2) — documentation batch 17 (Issues & Gate groups 3 to 6, 30 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD; no GitHub issue, label or setting changed (read-only `gh` is fine). When you need to run something, clone with `git clone --shared . /tmp/<name>`; delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Issues & Gate groups 1–2 are closed (batch 16). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Issues & Gate**, groups 3–6 (checkpoints 3.1–6.2) — the last Issues & Gate batch.

Changed: `.github/pull_request_template.md` (issue and feature ID lines; a new Feature done list with the 13 items of group 4 — a template, not a workflow); `docs/planning/handoff-record.md` 0.11.0 §12 (one issue per feature, links, commits, closing, regressions).

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch17.json` (12 pass, 18 partial). Look hardest at:
- **Group 3 passes** (rules and templates written; no issue exists yet): is a pass honest for 3.1–3.4 and 3.6–3.10, and is 3.5 rightly partial?
- **Group 4** (all partial: the Feature done list exists but no feature is built): does each list item say what its checkpoint asks; are 4.4 (Liquibase in db/changelog/), 4.6 (AGY / OpenCode as second reviewer), 4.7 (only Dependabot, no static or secret scan, SEC-P10) and 4.8 (W3C trace ID in the observability design) true?
- **Group 5** against the live issues (read-only `gh issue list --state open --limit 200`): 5.1 (#339), 5.3 (design work without issues), 5.4, 5.5 (oldest update).
- **Side effects:** the pull request template is not a workflow; every check.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 30). 5. Last line exactly: `TAG: RQ-DOC-B17 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B17-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes (`documentation-batch17.json` › `round_1`; now 6 pass, 24 partial): the Feature done logging item and row 4.8 ask for the engine's requestId / correlationId (ADR-OBS-0001, no W3C traceparent); rows 3.4, 3.6, 3.7, 3.8, 3.10 and 5.2 are partial (written, not yet used); row 4.7 names SEC-P1 with SEC-P10; row 6.1 counts 22 partial rows in groups 3–5. Check these and that nothing else changed.
