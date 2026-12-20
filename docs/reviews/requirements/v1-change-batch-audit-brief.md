# Audit · version 1 change batch (the Developer's front-end answers of 2026-12-20)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit named in the dispatch message. Never run rm, also not on your own clone. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · range `origin/feat..<commit>`.

## 1. What the Developer decided (do not question the decision; check that it is written correctly everywhere)
1. Company rule (DBC-01): one bought, unfinished bond per company. Before buying, the same ISIN may be on the Watchlist once per broker. Once bought, no bond of that company is accepted. A Move keeps only the bought entry. DB CR-016, ADR-0012, CR-API-11.
2. Four bond states (DBC-29, PF-H3, PF-H4): Danger with its reason (missed payout | rating lowered), Maturing, On-going, Matured. CR-API-12. The 90 days for "Maturing" and "Danger before Maturing" were confirmed by the Developer on 2026-12-20.
3. Google Drive backup (ST-D1, `design/security/backup-encryption.md`): always encrypted on the phone; the same Google account opens it; a password is an optional extra lock, off at the start; at most once a day when something changed, and Back up now; the last three kept; restore only at the first start after an installation. CR-API-13, ADR-BE-0010.
4. Email alerts and backup stay in version 1; 16 pages approved. "Depository Mismatch Alerts" removed; two alert switches (ST-N2).
5. Screenshots allowed; the recent-apps preview hidden on Android 13 and newer (SEC-12). Smallest text 11 (AF-A13).
6. Nothing is deleted except on the Watchlist; nothing is exported or shared. App name DK Bond Alert.
The full list: `docs/planning/v1-change-batch.md`.

## 2. What to check
- A. Contract: `contracts/openapi.yaml` 0.5.0 (58 operations, 48 paths). Are the eight backup operations complete, consistent with `backup-encryption.md`, and safe (password never kept or logged, 409 when data exists, wrong password told apart from a damaged file, failures change nothing)? Is every answer code justified? Can every one of the 16 pages in `design/frontend/stitch/confirmed/backup/` and `design/frontend/stitch/confirmed/email-alerts/` be built from the contract? Name any value a page shows that no operation returns.
- B. Encryption design: is anything in `backup-encryption.md` wrong, unsafe or impossible on Android with Python 3.13? Is the weakness of the account key stated honestly?
- C. Four states: is DBC-29 complete (no bond without a state, none with two)? Does any current document still use the old words (settled, delayed) for a bond state, or "held until SEC-P7" for the backup?
- D. Database: triggers of CR-016 right, also for a broker filled in later and a refused Move; CR-017 and CR-018 really change no table or column; a separate report for each in `docs/reviews/db-changes/`.
- E. Back end: feature `backup` in layers, plans, import rules (`apps/backend/.importlinter.ini`), coverage and the query map; ADR-BE-0010; no operation missing from a list that names operations one by one.
- F. Locked front end: `git diff --stat origin/feat <commit> -- frontend design/frontend` shows only new approved pages, the app icon and label, the Goals label and corrected folder links. Nothing else changed. No `legacy/`, workflow or AGENTS.md change.
- G. Locks and versions: run `python3 -B tools/versioning/check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `contracts/locks/check_contract_lock.py --check`, `design/backend/tools/check_locks.py --check`, every `--check` generator in `design/db/tools`, `design/backend/tools` and `docs/reviews/requirements`, the database tests (`python3 -m unittest discover -s design/db/physical/tests`), and `tools/structure/check_structure.py`.

Known and open, not findings: the note boxes in the two ERD files (DrawDB could not be reached); `cryptography` on Android not proven; the older locked boards keep the old words.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Findings: `# | REAL/MINOR | what | evidence (file:line) | suggested fix`. 3. One line per part A to G: checked / not checked, result. Last line exactly: `TAG: V1-CHANGE-BATCH <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: V1-CHANGE-BATCH-OC <…>` (OpenCode). Send to terminal **t29y** with `hc send t29y "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 (`daf128b6`): AGY FAIL, OpenCode FAIL. All findings fixed except these, which are answered, not changed:
- `docs/planning/settings_psrs_20261130.json` and `portfolio_psrs_20261129.json` have `"status": "superseded"`; they are history and stay as they were. The valid text is the global PRD.
- "64 %" on `backup_running` and "three newest backups" on `restore_choose` stay on the approved pages; `design/frontend/stitch/confirmed/backup/` notes tell the builder what to show.

Fixed: own 502 text per backup operation; one error code per cause (`driveNotConnected`, `appNotEmpty`, `appUpdateRequired`, `backupDamaged`, `backupPasswordWrong`); `prefs.driveEmailAddress` and `prefs.lastEmailSentAt` (kept in the SecretStore, no column); password minimum only when it is set; WAL side files and the Drive checksum in `backup-encryption.md`; queries R24 to R27; old counts and "held" wording; `P2` §8 marked as history; Python bytecode removed from git.

Check: (1) each round 1 finding is really closed, (2) the fixes brought no new mistake (`git diff daf128b6 <commit>`), (3) part G again. Same reply format and TAG lines. Never run rm.

## Round 3
Round 2 (`38200e8e`): AGY PASS-WITH-MINORS, OpenCode FAIL. All findings fixed:
- every current document searched for "held / deferred / out of scope / not designed" next to the Drive backup; about 40 lines corrected (records of past decisions, locks, change logs and superseded files stay as they were);
- `backupPasswordWrong` has its own exception name in the method contracts; "ErrorCode (13 codes)"; the sentence on 200 bodies; R25 writes only the backup columns and the new R28 only `is_drive_connected`;
- monthly payment states `scheduled → recorded` in the conceptual design; third-party and non-functional wording.

New since round 2: the Developer confirmed on 2026-12-20 that Maturing starts 90 days before maturity, that one label shows at a time and that Danger comes before Maturing (DBC-29, sixth acceptance case).

Check: (1) each round 2 finding is closed, (2) no new mistake (`git diff 38200e8e <commit>`), (3) part G. Same reply format and TAG lines. Never run rm.

## Round 4 (small, after `a8e76c25`)
The Developer confirmed on 2026-12-20 a help line on the fault screen: `design/frontend/stitch/confirmed/app-start/fault.html`, its picture, notes and source record, FE-S-08 in the developer list. Glossary 1.4.0: Danger, Maturing, Matured, On-going, Google Drive Backup reworded; new: Missed payout, Rating lowered, Restore, Extra lock, Back up now, Fault screen.
Check only `git diff a8e76c25 <commit>` (words agree with DBC-29 and `backup-encryption.md`) and part G. Same reply format and TAG lines. Never run rm.

## Round 5 (small, final)
Results: round 3 AGY PASS, OpenCode PASS-WITH-MINORS; round 4 AGY PASS-WITH-MINORS. Fixed: 19 import rules, 28 queries in order R1–R28, 13 services; the two glossary lines (On-going, Google Drive Backup). Found while fixing: the backup feature was missing in `layers-detail.json` `layer_map`, in the architecture overview picture and in the context map of ADR-AR-0004 (dated line added, decision unchanged).
Check only the diff: AGY from `4a22a413`, OpenCode from `a8e76c25` (so also round 4 above), plus part G. Same reply format and TAG lines. Never run rm.

## Result
Round 5 (`29e50f31`): AGY PASS, OpenCode PASS-WITH-MINORS. The three minors are closed: the help line was also made in Stitch (new screen id in `app_start_stitch_source.json`), "(job door)" is back in the architecture picture with today's contract versions, and the non-functional requirements have a new version and date. Batch closed.
