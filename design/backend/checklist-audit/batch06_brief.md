# Checklist audit · Stage 3 Data access & transactions — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1 (Layers) and 2 (API) are complete and audited clean; their gates are PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 3 = checklist subtab 5 "Backend Data access & transactions" (80 checkpoints). Pass 1 = group 1 (1.1–1.9) + walkthrough 2.1 and lock 2.2; pass 2 starts only after the lock. Signatures are recorded PROVISIONAL under the same delegation — judge the records, not the absence of a final signature.
Print the checkpoints: `python3 -B design/backend/checklist-audit/show_batch.py 5`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.
The engine is one SQLite file on the phone, one process, one writer (BEGIN IMMEDIATE), WAL readers, no ORM / pooler / replica: judge each checkpoint for this engine ("selected engine docs" = SQLite docs).

## 1. Pass 1 — audit now
**S5-L1-1.1 … 1.9 and S5-L1-2.1 (this audit is the walkthrough: back-end lead = the author, database owner = the Developer, provisional) = 10 checkpoints.** Record: `design/backend/data-access/data-access-outline.json`. Check every claim against `design/db/schema.sql`, `design/db/physical/P5_pragmas.sql`, `design/db/physical/P8_measured_baseline.md`, `design/db/adr/0001`, `0008`, `0009`, `design/backend/layers/layers-detail.json` (4.3, 4.4, 4.12, 4.13, 6.2, enforcement) and `design/backend/api/api-detail.json` (7.1, 6.5). The outline also corrects a Stage 1 sentence (CX-S3-1, layers-detail 4.13) and opens handoff DB-HO-02 — judge both. Do not audit 2.2–2.4 or groups 3+ yet.

## 2. How to judge
PASS = the record answers the checkpoint for this engine with evidence that exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 10). 5. Last line exactly: `TAG: BE-CHECKLIST-B6P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B6P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Round 2 — pass 1 confirmation
Round 1 (commit `ef5f8940`): AGY FAIL tag (8/2/0: 1.4 REAL, 2.1 MINOR); OpenCode FAIL tag (7/3/0: 1.1 REAL, 2.1 REAL, 1.6 MINOR). Fixes in `data-access/data-access-outline.json` 1.0.1 › round_1, new `data-access/pass1-walkthrough.json` (2.1), and `layers/layers-detail.json` › enforcement ast_rules (7th rule, CX-S3-2).
Re-check the same 10 ids at HEAD and confirm each finding closed. Same reply format; last line `TAG: BE-CHECKLIST-B6P1C <…>` (AGY) or `TAG: BE-CHECKLIST-B6P1C-OC <…>` (OpenCode). Deliver to t29f.

## 5. Pass 2 batch A — transactions and concurrency
Pass 1 is locked: `design/backend/locks/s5-data-access-pass1-v0.1.0.json` (PROVISIONAL, commit 5c781841) — check the SHA-256 values match the files and that pass 2 starts after it (2.2, 2.3).
**Audit S5-L1-2.2, 2.3, S5-L2-3.1 … 3.8 and S5-L2-4.1 … 4.8 = 18 checkpoints** in `design/backend/data-access/data-access-detail.json`. Verify every named index, trigger, constraint and column against `design/db/schema.sql` (including NULL behaviour of unique indexes), every SQLite claim against the SQLite docs, and every cross-reference against layers-detail / api-detail / contracts/openapi.yaml. "Adapted" or "not applicable" items must give a reason that holds for this engine.
Same reply format (counts total 18); last line `TAG: BE-CHECKLIST-B6A <…>` (AGY) or `TAG: BE-CHECKLIST-B6A-OC <…>` (OpenCode). Deliver to t29f.

## 6. Batch A round 2 — confirmation
Round 1 (commit `e99703b4`): AGY FAIL tag (14/4/0: 4.1, 4.4, 4.5, 4.8 REAL); OpenCode PASS-WITH-MINORS (16/2/0: 3.5, 3.8 MINOR; note 3.6). Fixes: `data-access/data-access-detail.json` 1.0.1 › round_1 and corrections CX-S3-3 (api-detail 6.5) / CX-S3-4 (layers-detail 3.14); contract **0.3.1 (CR-API-02, additive)** — 409 Conflict on updateBond, createGoal, updateGoal; info.description note; contracts/changelog.json + CHANGELOG.md; generated plans refreshed. Verify: oasdiff against `e99703b4` reports no breaking change; Spectral 0 errors; every write a database rule can refuse declares 409; the 4.4 singleton seeding works on the real schema.
Re-check the same 18 ids. Same reply format; last line `TAG: BE-CHECKLIST-B6AC <…>` (AGY) or `TAG: BE-CHECKLIST-B6AC-OC <…>` (OpenCode). Deliver to t29f.

## 7. Batch A round 3 (4.1 only) + pass 2 batch B — queries and connections
Batch A round 2 (commit `1635edd0`): AGY PASS 18/18; OpenCode FAIL tag (17/1/0: 4.1 REAL — removeInvalidBond and the fetch merges). Fix: contract **0.3.2 (CR-API-03, additive)** — 409 on removeInvalidBond; 4.1 now gives a reason for every write without 409 (per family), and the fetch-merge rule (a refused provider record is skipped; SQLite RAISE(ABORT) undoes only that statement — tested). Re-check **S5-L2-4.1** (and oasdiff vs `1635edd0`).
Batch B: **S5-L3-5.1 … 5.13 and S5-L3-6.1 … 6.11 = 24 checkpoints** in `data-access/data-access-detail.json` 1.1.0. Batch B also adds an 8th AST rule to `layers/layers-detail.json` › enforcement (CX-S3-5) and fixes the request-thread count (4) used for sizing. Check numbers against `design/db/inputs/inputs_baseline.md` §8 and `design/db/physical/P8_measured_baseline.md`; SQLite / Python sqlite3 claims against their docs; "adapted" and "not applicable" reasons must hold for this engine.
Counts total 25 (4.1 + 24). Last line `TAG: BE-CHECKLIST-B6B <…>` (AGY) or `TAG: BE-CHECKLIST-B6B-OC <…>` (OpenCode). Deliver to t29f.

## 8. Batch B round 2 — confirmation
Round 1 (commit `c0fbc2cf`): AGY FAIL tag (22/3/0: 6.9 REAL; 4.1, 6.10 MINOR); OpenCode PASS-WITH-MINORS 25/25 (note 5.3 label). Fixes in `data-access/data-access-detail.json` 1.1.1 › round_3; contract 0.3.2 edited in place (same CR-API-03, not yet released): example on removeInvalidBond 409, applyLookup in the v0.3.2 note.
Re-check the same 25 ids (4.1 + 5.1–5.13 + 6.1–6.11). Last line `TAG: BE-CHECKLIST-B6BC <…>` (AGY) or `TAG: BE-CHECKLIST-B6BC-OC <…>` (OpenCode). Deliver to t29f.

## 9. Batch B round 3 (4 ids) + pass 2 batch C — cache design and errors checked absent
Batch B round 2 (commit `71c6cc4e`): both FAIL tag on 5.9, 6.1, 6.9 (REAL), 6.10 — the round 3 fixes had been listed in round_3 but not written into the checkpoint texts (the fix script did not save). Now applied (record 1.1.2 › round_4), plus the 6.2 cross-reference. Re-check **S5-L3-5.9, 6.1, 6.2, 6.9, 6.10**.
Batch C: **S5-L4-7.1 … 7.9 and S5-L5-8.1 … 8.12 = 21 checkpoints** in `data-access/data-access-detail.json` 1.2.0. Most of group 7 is "not applicable — no cache"; judge whether each reason holds and whether the re-open rule is stated. For 8.x "checked absent", check the named guard exists in this record or in Stage 1. For 8.12, check git history: the pass 1 files unchanged since lock commit 5c781841 and their SHA-256 still match.
Counts total 26 (5 + 21). Last line `TAG: BE-CHECKLIST-B6C <…>` (AGY) or `TAG: BE-CHECKLIST-B6C-OC <…>` (OpenCode). Deliver to t29f.

## 10. Batch C round 2 (3 ids) + pass 2 batch D — output and gate
Batch C round 1 (commit `1e4fe5af`): AGY PASS 26/26; OpenCode PASS-WITH-MINORS (7.6, 7.9 MINOR; note 7.3). Fixes in `data-access-detail.json` 1.3.0 › round_5. Re-check **S5-L4-7.3, 7.6, 7.9**.
Batch D: **S5-L1-2.4 and S5-L5-9.1 … 9.6 = 7 checkpoints.** New files: `data-access/query-index-map.json` (generated by `tools/gen_query_index_map.py`, which loads the DB lane's heavy 10-year data and runs EXPLAIN QUERY PLAN — run it with `--check` and judge the plans and every full-scan reason), `data-access/service-notes.json` (generated by `tools/gen_data_access_notes.py` — check it against service-layer-plan.json and the contract), `data-access/pass2-review.json` (all rounds; check it against this brief and the replies you sent). 2.4: confirm no pass 1 change after the lock without a change request.
Counts total 10. Last line `TAG: BE-CHECKLIST-B6D <…>` (AGY) or `TAG: BE-CHECKLIST-B6D-OC <…>` (OpenCode). Deliver to t29f.
