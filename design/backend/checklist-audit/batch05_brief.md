# Checklist audit · Stage 2 API — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, and do not run git write commands. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stage 1 (Layers, subtab 3, 172 checkpoints) is complete: audited clean by both auditors; its gate is PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 2 = checklist subtab 4 "Backend API — design in 6 levels" (102 checkpoints). Pass 1 = Level 1 groups 1–2 (1.1–1.10, 2.1–2.3) + walkthrough 3.1 and lock 3.2; pass 2 (groups 4–8) starts only after the lock. Signatures in this stage are recorded PROVISIONAL under the same delegation — judge the records, not the absence of a final signature.
Print the checkpoints: `python3 -B design/backend/checklist-audit/show_batch.py 4`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.

## 1. Pass 1 — audit now
**S4-L1-1.1 … 1.10, S4-L1-2.1 … 2.3, S4-L1-3.1 (this audit is the walkthrough) = 14 checkpoints.** Do not audit 3.2–3.4 or groups 4–8 yet.

## 2. Evidence
- **Start here:** `design/backend/api/api-outline.json` 1.0.0 — checkpoints, consumers, style_guide, inventory, resources, prior_drafts.
- Inputs: `contracts/openapi.yaml` 0.2.9, `contracts/api_style_selection.json` (signed Contract Stage 1 decisions — style is NOT re-decided in this tab, checkpoint 1.4), `contracts/shared-conventions.json`, `contracts/changelog.json`, `contracts/.spectral.yaml`, `.github/workflows/contract-lint.yml`, `docs/requirements/dk_bond_tracker_global_prd_20261130.json` (acceptance_criteria given/when/then), `design/backend/inputs/requirement-screen.json`, `design/backend/coverage/coverage.csv`, `design/backend/api-route-plan.json`, `design/db/migration-plan.md`, `design/db/coverage/crud-matrix.csv`, `design/backend/layers/layers-detail.json` (Stage 1, CR-BE-02).
- Verify yourself: counts (operations by method, 201s without Location, list/item $ref reuse, consumers), that the style decisions quoted match api_style_selection, that Spectral runs (`npx --yes @stoplight/spectral-cli lint contracts/openapi.yaml --ruleset contracts/.spectral.yaml`).
- Known and accepted: contract changes found here (Location on 201, jsonSchemaDialect, 413/415/422, RateLimited headers, house Spectral rules) are planned for pass 2 as one additive contract revision 0.3.0 (CR-API-01); judge whether naming them now is enough for pass 1.

## 3. How to judge
PASS / PARTIAL (say exactly what is missing) / FAIL / N/A (with reason). Mark each finding **REAL** or **MINOR**. Loop rule: findings are fixed and re-checked in the next round until both auditors are clean.

## 4. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 14). 5. Last line exactly: `TAG: BE-CHECKLIST-B5P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B5P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 5. Round 2 — pass 1 confirmation
Round 1 (commit `34b3fe09`): AGY PASS-WITH-MINORS (11/3/0), OpenCode FAIL tag (12/2/0, 2 REAL: 1.1, 3.1). Fixes: `api/api-outline.json` 1.0.1 (1.1 exact trace keys + CR-API-01 x-feature-ids for updateBond/getBondHistory; 2.2 full list of carried-over deviations; 2.1 tables source; 1.2 citation) and new `api/pass1-walkthrough.json` (3.1: roles, material, findings W1–W5).
Re-check the same 14 ids at HEAD and confirm each finding closed. Same reply format; last line `TAG: BE-CHECKLIST-B5P1C <…>` (AGY) or `TAG: BE-CHECKLIST-B5P1C-OC <…>` (OpenCode). Deliver to t29f.

## 6. Pass 2 batch A — groups 4 (contract first) and 5 (resources & endpoints), 26 checkpoints
Pass 1 locked (`locks/s4-api-pass1-v0.1.0.json`, provisional). Audit **S4-L2-4.1 … 4.6** and **S4-L3-5.1 … 5.20** in `design/backend/api/api-detail.json` › checkpoints, against the real files — do not trust the record's own claims:
- Contract revision **0.3.0 (CR-API-01)**: `contracts/openapi.yaml`, `contracts/schemas/*.json` (5 new files), `contracts/changelog.json`, `contracts/CHANGELOG.md`, `contracts/layer_contract.json` (6_exception_map), `contracts/api_style_selection.json` (§1.9, §1.10). Compare with the previous commit (`git diff HEAD~1 -- contracts/`).
- Re-run the checks yourself where you can: Spectral (`npx --yes @stoplight/spectral-cli lint contracts/openapi.yaml --ruleset contracts/.spectral.yaml`), the example step of `.github/workflows/contract-lint.yml`, and `oasdiff breaking` (old contract from `git show HEAD~1:contracts/…` into one folder with its schemas). The record says: 0 errors / 49 warnings; 207 examples ok; only 9 response-property-one-of-added items from moving inline schemas to files — check that explanation.
- Follow-on Stage 1 change: CR-BE-L-02 in `layers/layers-detail.json` › lock_rules › S3-L1-2.4 and `locks/s3-layers-pass1-v0.3.0.json` (hashes must match the files).
- Open items OI-API-01 (request bounds, decided in batch B 6.14) and OI-API-02 (parked rename) are declared; judge whether parking them is acceptable for 5.1 / 5.10 / 5.14 / 5.16.
Not in this batch: groups 6–8 (batches B–D).
Reply format as §4, counts total **26**, last line `TAG: BE-CHECKLIST-B5A <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B5A-OC <…>` (OpenCode). Deliver to t29f.

## 7. Round 2 — batch A confirmation + batch B (group 6, errors, authz & safety, 19 checkpoints)
Round 1 (commit `188f409c`): AGY FAIL tag (22/3/0 + 1 N/A: 4.4 REAL, 5.6 REAL, 5.1 MINOR); OpenCode FAIL tag (25/1/0: 5.6 REAL + 4 count notes). Fixes in `api/api-detail.json` › round_1 and in the contract (still 0.3.0, not yet released):
- 5.6: getBonds.counts, browseFacts.total, getGoals.total + counts, getAlerts.counts, getWatchMonths months[].bondCount now required; Problem is the one stated exception (RFC 9457 omit rule; type/instance no longer nullable — shared-conventions.json).
- 4.4: `tools/gen_coverage.py` and `tools/gen_plans.py` (2.0.2) read a contracts/schemas file used by only one operation as that operation's text; coverage, requirement-screen and the 3 plans regenerated (all `--check` fresh). This changed DashboardService projections in the locked `service-layer-plan.json` → CR-BE-L-02 extended, `locks/s3-layers-pass1-v0.3.0.json` re-hashed.
- 5.1/5.4/5.5/5.17 count basis stated; bond.qty in responses is integer (DBC-33).
**Part 1:** re-check the batch A ids that were not PASS for you (AGY: 4.4, 5.1, 5.6; OpenCode: 5.6) and spot-check that the fixes broke nothing else in batch A.
**Part 2:** audit **S4-L4-6.1 … 6.19** in `api/api-detail.json` against the files (contract info.description now has retry guidance, request bounds and the 405/406 note; `contracts/layer_contract.json` 6_exception_map; `layers/layers-detail.json`; `contracts/api_style_selection.json`; `inputs/inputs.json` client_behaviour). OI-API-01 is now decided in 6.14 — judge the decision (service check now, schema bounds at the next MAJOR).
Counts: part 1 = the ids you re-check; part 2 total **19**. Last line `TAG: BE-CHECKLIST-B5AB <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B5AB-OC <…>` (OpenCode). Deliver to t29f.

## 8. Round 3 — batch B confirmation
Round 2 (commit `ee6a2896`): batch A closed for both (AGY 4.4/5.1/5.6 PASS; OpenCode 5.6 PASS). Batch B: AGY FAIL tag (16/3/0: 6.1 REAL, 6.14 REAL, 6.6 MINOR); OpenCode PASS-WITH-MINORS (19/19 + notes on 6.6 and 6.16). Fixes in `api/api-detail.json` › round_2, `contracts/openapi.yaml` info.description 'Request bounds', `contracts/layer_contract.json` (405 row), `contracts/changelog.json`:
- 6.1: oauthCallback bad state / PKCE / provider error is 400 (its contract), not 401; 405 row in 6_exception_map (11 rows).
- 6.14: malformed / overlong / wrong-prefix id path parameters are 404 (same as 6.17), not 422; string count basis (25 inline + 29 via shared $ref); If-Match and oauthCallback query bounds written.
- 6.6: moveBond named in the fetch group; local writes without a rate group recorded as a justified deviation.
- 6.16: validator library chosen in Stage 2 (openapi-core), version pinned in Stage 8.
Re-check 6.1, 6.6, 6.14, 6.16 and spot-check the rest of batch B. Counts total **19**. Last line `TAG: BE-CHECKLIST-B5BC <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B5BC-OC <…>` (OpenCode). Deliver to t29f.

## 9. Round 4 — batch C (group 7, quality, 17 checkpoints)
Round 3 (commit `4c8fc330`): batch B PASS 19/19 for both auditors — closed.
Audit **S4-L5-7.1 … 7.17** in `design/backend/api/api-detail.json` against the files: `layers/layers-detail.json` (unit of work, correlation id, enforcement / test pyramid), `errors-logs/errors-and-logs.json` (logs), `inputs/inputs.json` (hot_paths, latency_budget, observability needs, client_behaviour), `design/db/inputs/inputs_baseline.md` §7 (Q1–Q12) and `design/db/schema.sql` (index names), `contracts/api_style_selection.json` (1.3, 1.7, 1.9), `contracts/changelog.json` rules, `adr/0004-user-fetch-is-request-reply.json`, `tools/structure/structure.json` (shared/metrics), contract schemas for 7.17. Only contract change in this commit: the getHealth example version 0.2.9 → 0.3.0 (changelog line). Judge the adaptations to an on-device app (7.5, 7.6, 7.7, 7.10, 7.11, 7.12, 7.14, 7.15).
Counts total **17**. Last line `TAG: BE-CHECKLIST-B5C <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B5C-OC <…>` (OpenCode). Deliver to t29f.

## 10. Round 5 — batch C re-check + batch D (group 8, ship gate, 23 checkpoints)
Round 4 (commit `f6144b10`): AGY FAIL tag (15/2/0: 7.1 REAL, 7.4 MINOR); OpenCode FAIL tag (16/1/0: 7.1 REAL + note 7.17). Fixes in `api/api-detail.json` › round_4.
**Part 1:** re-check 7.1, 7.4, 7.17 (against `design/db/inputs/inputs_baseline.md` §7 W1–W7, `design/db/schema.sql` change_log, `design/db/physical/P8_measured_baseline.md`, `service-layer-plan.json`).
**Part 2:** audit **S4-L6-8.1 … 8.23**. New files to check: `contracts/.spectral.yaml` + `contracts/spectral/house-*.js` (7 house rules — run Spectral, and if you can, break a copy of the contract to see them fire), `contracts/oasdiff-err-ignore.txt`, `contracts/oasdiff-levels.txt`, `.github/workflows/contract-lint.yml` (oasdiff step rewritten: whole base contracts/ folder, `--fail-on ERR`), getHealth description in `contracts/openapi.yaml`, `api/pass2-review.json` (gate). The record says plain `oasdiff breaking` exits 0 even with breaking changes — check that claim and the new step if oasdiff is available.
Counts: part 1 = 3 ids; part 2 total **23**. Last line `TAG: BE-CHECKLIST-B5CD <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B5CD-OC <…>` (OpenCode). Deliver to t29f.
