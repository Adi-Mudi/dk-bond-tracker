# Checklist audit · Contract design batch 1 — Overview (S1, 115 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the HEAD when you start (report the hash).

## 0. Background
The app: Flutter Android shell + embedded Python engine (Flask) on `http://127.0.0.1:5000`, loopback nonce, SQLite. One developer; the app and the engine ship in one APK; the only API consumer is that Flutter app. Contracts were designed before this checklist was applied; this audit checks them against `tools/checklists/design/04_contract.json`, one subtab per batch (11 batches). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end.
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 1` (checklist md5 `aaa57c731042dba2999955a41bd68819`).

## 1. What to audit
**All 115 checkpoints S1-L1-1.1 … S1-L4-11.3.** The author's verdict and evidence for each one is in `docs/reviews/contract-design/batch01-overview.json` (rows[]). Judge each row: is the verdict right, does the evidence exist and say what the row claims?
Changed in this batch (see `git diff origin/feat -- contracts/` — the earlier commit `5238530b` is CR-API-04, also part of 0.4.0):
- `contracts/openapi.yaml` 0.4.0-dev.2: 45 operation descriptions, `default` → `UnexpectedProblem` on 50 operations, field descriptions and `x-data-class` on request bodies.
- `contracts/shared-conventions.json`: `ErrorCode.x-catalog`, `x-conventions.data_classes / null_vs_absent / unknown_fields / naming_exception`, Money `x-data-class`.
- `contracts/schemas/*.json`: 49 field descriptions; corrected texts (prefs.driveConnected, watchlistAutoDeleteDays, bond.creditDay, bond.amount).
- New `contracts/catalog.json`: inventory, boundaries, reviewers, health metrics, exceptions EX-1…EX-8, open decisions OD-1…OD-4.
- `contracts/adr/README.md` index; changelogs.

Check the new descriptions against the sources they cite: `docs/requirements/db_claude_core_rules_psrs_20261209.json` (DBC-01, 11, 24, 28, 33 and its `contract_flags`), `design/backend/api-route-plan.json` (service, gateway, checks per operation), `design/backend/errors-logs/errors-and-logs.json` (codes), `design/backend/auth/auth-detail.json` 4.2 (driveConnected), `design/backend/api/api-detail.json` (the S4-* ids the record cites).
Also judge the exceptions: is each waiver honest and limited, or is it hiding a gap that should be fixed now (additive) or in the next MAJOR?
Run (no network needed except npx): the `contract-lint.yml` steps — parse + $ref check, Spectral (`npx --yes @stoplight/spectral-cli lint contracts/openapi.yaml --ruleset contracts/.spectral.yaml`), example validation — and, if you have oasdiff, `oasdiff breaking` against `origin/feat` with the repo's `--err-ignore` / `--severity-levels` files. The author got: 41 paths, 50 ops, 420 refs OK; Spectral 0 errors, 3 warnings; examples 208 ok; oasdiff 0 errors, 231 warnings.
Out of scope: later subtabs (Inputs, Stage 0 … Lock) except where a row defers to them.

## 2. How to judge
PASS = the row's verdict is right for this system and its evidence exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered or the verdict is wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only the rows you disagree with (id, your verdict) — agreement with the rest is assumed. 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (rows agreed / disagreed, out of 115). 5. Last line exactly: `TAG: CT-CHECKLIST-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
