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

## 3. Round 2 — re-check of the round 1 findings
Round 1 (commits `426f3dea` + `72198047`): AGY FAIL — 3 REAL (createBond / updateBond descriptions still said "ignored" + `quantity`; Gmail OAuth operations tagged FEAT-163 Drive; changelog `breaking: false` and CHANGELOG.md section / dead link) and 5 MINOR (setListingStatus on FEAT-103; 11 feature-map ids missing from x-feature-ids; catalog A8 / EX-5 / EX-10 / stage_selection leftovers; HO-CT-10 missing bounds + email format + EX-8; DB rules phase / contract_flags).
Fixes: openapi descriptions (400, `qty`); Gmail operations → FEAT-160 / FEAT-210, FEAT-163 = getPrefs only + Drive deferred (SEC-P7); x-feature-ids extended for the 11 ids; feature map regenerated from x-feature-ids, deprecated operations flagged; changelog `breaking: true`, CHANGELOG.md 0.4.0 heading + paragraphs moved, dead link → catalog HO-CT-12 (CI rule awaits the Developer); catalog A8 gmailConnected, EX-5 / EX-10 expiry closed, HO-CT-10 complete; stage_selection 1.5 note; DB rules `phase_note` + `contract_flags_status_2026_12_17`.
Re-check those 8 items only, at the round-2 commit (`git show <commit>:<path>`; `git diff 72198047 <commit>`). Run check_versions `--base origin/feat`, gen_method_contracts `--check`, example validation. If OpenCode is auditing for the first time, audit the whole brief (§1) at the round-2 commit.
Last line exactly: `TAG: CT-CR-API-05-R2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CR-API-05-OC <…>` (OpenCode, full audit). Deliver to **t29n** with `hc send`.

## 4. Round 3 — re-check of OpenCode's findings
Round 2 (`b134a06d`): AGY `CT-CR-API-05-R2 PASS` (8/8 fixed); OpenCode full audit `CT-CR-API-05-OC FAIL` — 1 REAL (catalog boundaries A8 / A10 still tag Gmail connect FEAT-163) + 3 MINOR (changelog "held for the next MAJOR" / "removal in the MAJOR" not marked superseded; info.description "null answers 422" for executionDate; db-changes report version line). Also fixed: RTM changelog and plan text "DBC-01…48" → "DBC-01…44 + DBC-H1…H4".
Re-check those items at the round-3 commit (`git diff b134a06d <commit>`). Last line: `TAG: CT-CR-API-05-R3 <…>` (AGY) or `TAG: CT-CR-API-05-OC-R2 <…>` (OpenCode). Deliver to **t29n** with `hc send`.

## 5. Result — CLOSED 2026-12-17
AGY: R1 FAIL (8) → R2 PASS → R3 PASS-WITH-MINORS (2, fixed in `d6b1fb27`) → R4 PASS. OpenCode: full audit FAIL (1 REAL + 3 MINOR) → R2 PASS (both residuals already fixed at `d6b1fb27`). Decisions OD-1…OD-4 agreed by both auditors (PROVISIONAL; Developer confirms at the final sign-off, OD-4 caveat: the locked Edit actions must mean fill-once). Open: HO-CT-12 (CI oasdiff pre-1.0 rule needs the Developer).
