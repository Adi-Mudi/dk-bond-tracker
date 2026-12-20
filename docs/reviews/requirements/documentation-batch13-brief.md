# Checklist audit · Requirements (step 4.2) — documentation batch 13 (Traceability groups 4 to 7, 17 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Traceability groups 1–3 are closed (batch 12). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Traceability**, groups 4–7 (checkpoints 4.1–7.3) — the last Traceability batch.

Changed: `docs/reviews/requirements/gen_traceability.py` 1.2.0 — every row's Requirement version is a short fingerprint of its own text (plus the changed date for PRD / DBC rows); new hand-owned column Verified against version; checks: a Verified row whose text changed is suspect, Partial / Verified need a test file, every app test file names its matrix row (orphan check; `apps/frontend/test/widget_test.dart` template exempt); evidence statuses (Implemented, Partial, Verified) are kept across runs (finding D13-F-01). `docs/planning/traceability-matrix.csv` regenerated. `docs/planning/handoff-record.md` 0.9.0 §11.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch13.json` (11 pass, 6 partial). Look hardest at:
- **The new checks:** plant cases in your /tmp clone and confirm each fires: a Verified row with a stale Verified against version, a Partial row without a test file, an orphan test file under `tests/`, a defect without its test; and that a hand-set Verified / Partial status survives a regeneration (D13-F-01). Do unchanged rows keep a stable fingerprint between runs?
- **Verdicts:** 4.4 (fingerprint approach), 5.3 (git release tags as the release copy), 6.4 (no results yet), 5.5; partials 4.5 (not in the GitHub workflow), 5.1, 5.2, 5.4.
- **§11 truth** and the exemption of the Flutter template (what is in `apps/frontend/test/widget_test.dart`?).
- **Side effects:** every check, including `gen_traceability.py --check`.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 17). 5. Last line exactly: `TAG: RQ-DOC-B13 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B13-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 minors are fixed (`documentation-batch13.json` › `round_1`; now 10 pass, 7 partial): row 5.3 is partial (no app release evidence yet); `gen_traceability.py` 1.2.1 also scans `apps/frontend/integration_test/` for orphan tests; `handoff-record.md` 0.9.1 §11 says the check is run by hand before every merge and no repository script or workflow calls it yet; row 5.5's note names the planned and archived paths. Plant an orphan `*_test.dart` under `apps/frontend/integration_test/` in your shared clone to confirm it now fires, check nothing else changed, and re-run every check. Clone with `git clone --shared` (/tmp is small).

## Round 3
AGY's round 2 minor is fixed: row 7.1's note now reads "9 in groups 1–3; 5 in groups 4–6: 4.5, 5.1, 5.2, 5.3, 5.4". Record version 0.1.0-dev.3+partial-count-groups-4-to-6. Check that only this note, the version and the round blocks changed, and re-run `check_versions.py --base origin/feat` in the main repository.
