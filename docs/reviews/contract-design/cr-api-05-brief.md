# Audit · Contract change request CR-API-05 — Developer decisions OD-1…OD-4 (pre-implementation step 1.5)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`; diff with `git diff <commit>~1 <commit>`.

## 0. Background
The contract checklist (batches 1–8) is closed except Governance and Lock (batches 10–11). Before the lock, the four open Developer decisions OD-1…OD-4 (`contracts/catalog.json` › open_decisions) had to be settled. Under the Developer's full-access delegation of 2026-12-17 the PM decided them **PROVISIONAL** (the Developer signs or changes them at the final sign-off). Rule applied: the locked front-end design (`frontend/confirmed/`) is the source and is never edited; later explicit Developer rulings stay unless the front end contradicts them.
Decision text: `contracts/catalog.json` › open_decisions (each with `decision` and `status`). Contract changes: `contracts/openapi.yaml` (info.version 0.4.0-dev.6, info.description entry "CR-API-05"), `contracts/schemas/prefs.json`, `contracts/shared-conventions.json`, `contracts/changelog.json`, `contracts/CHANGELOG.md`, regenerated `contracts/layer_contract.json` › 2_method_contracts; catalog EX-5 / EX-10 closed; handoff HO-CT-10.

## 1. What to judge
1. **Each decision** — sound, consistent with the locked front end (`frontend/confirmed/settings`, `watchlist`, `portfolio`, `goals`), with the DB rules (`docs/requirements/db_claude_core_rules_psrs_20261209.json`) and with the backend design? In particular: OD-1 "not taken" items (companyLimit, limitOverride in responses, one page-size maximum); OD-3 (Drive backup in version 1 vs the older "not in version 1" text — look for leftovers anywhere in `contracts/`); OD-4 (DBC-24 fill-once vs the Edit actions on the locked screens).
2. **The contract edits** — complete and correct? Every official fact gone from the createBond / updateBond bodies and their examples; integer qty / quantity; executionDate non-null; searchEntities `q`; RateLimit headers replaced in all 12 operations + components; setListingStatus `deprecated: true`; gmailConnected required in prefs and in every prefs example; no text left that still promises these "for the next MAJOR"; moveBond / companyLimitExceeded wording.
3. **Versioning** — the breaking changes ship inside 0.4.0 under SemVer 2.0.0 §4 (major version zero) and the branch rule "raise the number once"; `shared-conventions.json` versioning text states the pre-1.0 exception. Note: the CI oasdiff gate in `.github/workflows/contract-lint.yml` was NOT changed (the PM's edit was refused by the session's safety check; it needs the Developer's approval) — so CI will report the breaking changes. Judge whether this is recorded honestly (CHANGELOG.md).
4. **Run**: `python3 tools/versioning/check_versions.py --base origin/feat`; `python3 -B docs/reviews/contract-design/gen_method_contracts.py --check`; parse + example validation (contract-lint steps); optionally `oasdiff breaking` against `git archive origin/feat contracts` — every breaking item must be one listed in the changelog entry.
5. **Back-end follow-up** HO-CT-10 — complete list of what the locked back-end design must change?

## 2. Reply format (chat only) — compact
1. Audited commit. 2. Findings table: `# | item | REAL/MINOR | what is wrong | evidence | suggested fix (file)`. 3. One line per decision OD-1…OD-4: agree / disagree + reason. 4. Last line exactly: `TAG: CT-CR-API-05 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CR-API-05-OC <…>` (OpenCode).
5. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
