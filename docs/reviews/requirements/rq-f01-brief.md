# Change batch audit · RQ-F-01 — watchlist expiry job off in version 1 (DBC-11)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
In overview batch 3 both auditors confirmed finding RQ-F-01: the locked back-end design scheduled a "Watchlist expiry" job that deletes watching-only entries after prefs.watchlistAutoDeleteDays (default 3), and the contract described the setting as auto-delete — against the owner ruling DBC-11 (no automatic deletion in version 1; DBC-H2 coming soon, with approval). This commit fixes it with CR-BE-L-05 (back end) and CR-API-07 (contract, wording only). Record: `docs/reviews/requirements/rq-f01-watchlist-expiry.json`. Approvals PROVISIONAL.

## 1. What to audit
- **Correct and complete:** does every place that claimed an automatic deletion now say "off in version 1 (DBC-11), designed for DBC-H2"? Search the whole repository (back end, contract, layer contract, architecture, observability, overview HTML/drawio). Is anything left?
- **No behaviour hidden:** did any path, field, type, bound, default, owner, layer, call or table change? Is the database untouched, as the record says?
- **Locks and versions done right:** CR-BE-L-05 in layers-detail, the new s3 pass 1 lock v0.6.0 (and be-lock pointing to it, BE-GO-17), CR-API-07 in the contract baseline (0.3.0) and both changelogs, contract 0.4.2, layer contract 1.2.1. Run every check: `tools/versioning/check_locks.py`, `tools/be-design/check_locks.py --check`, `gen_plans.py --check`, `gen_coverage.py --check`, `gen_verification_trace.py --check`, `contracts/locks/check_contract_lock.py --check`, `docs/reviews/contract-design/gen_method_contracts.py --check`, the database checks, `check_versions.py --base origin/feat`.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Findings table: `# | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 3. Last line exactly: `TAG: RQ-F01 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-F01-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `rq-f01-watchlist-expiry.json` › `round_1`. Check: `layers-detail.json` (jobs table, idempotency line), `async-detail.json` (start-up rule and idempotency line — found by the author while checking), `data-access-detail.json`, `api-detail.json`, `contracts/schemas/prefs.json` (summary) and `bond.json` (createdAt), CR-API-07 items and the re-hashed baseline, BE-GO-17. Search once more for any text that still describes an automatic deletion in version 1, and re-run every check.

## Round 3
AGY's round 2 minor point is fixed with **CR-BE-A-01**: `design/backend/async-jobs/async-outline.json` 1.0.2 (job list item 2 and the ordering rule say off in version 1, DBC-11; changelog entry), new pass 1 lock `design/backend/locks/s6-async-pass1-v0.2.0.json` (change_request inside), `async-detail.json` lock_basis, `be-lock.json` (s6 → v0.2.0, BE-GO-18), `design/backend/README.md`. Check that it is right, that nothing else in the outline changed, and re-run every check. Then the whole batch: is any text left that describes an automatic deletion in version 1?

## Round 4
AGY passed round 3 with no findings. OpenCode's round 3 minor point is fixed in commit `4ba6d96c`: the status line of `design/backend/async-jobs/async-outline.json` now names `design/backend/locks/s6-async-pass1-v0.2.0.json` (PROVISIONAL; v0.1.0 superseded by CR-BE-A-01). The s6 lock was re-hashed and BE-GO-18 was re-recorded once (no second decision). Check that only the status line changed in the outline, that the s6 lock checksum, `be-lock.json` and the evidence manifest match, that the record has `round_3` and `round_4`, and re-run every check. Reply PASS / PASS-WITH-MINORS / FAIL.
