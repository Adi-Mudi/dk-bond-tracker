# Requirements audit · feature-spec checklist batch 3 (step 4.2 batch 40) — Functional subtab groups 4–10, 43 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/08_feature-spec.json`, subtab 2 Functional, groups 4 (happy path), 5 (alternate and error paths), 6 (flow edges), 7 (roles and data), 8 (the yes / no test), 9 (language precision) and 10 (shape of each criterion). Once per project: rules in the template and lint, shown in the pilot. This commit adds README §5 rules 7–8 (criterion shape, data line), §7 (paths), §8 (flow edges), §9 (roles and data); lint 1.2.0 (parts of §5 and §7, the seven edges of §6, a data line and numbered outcomes in every criterion, no slash between words in §2); and the pilot `docs/specs/FEAT-009.md` 0.4.0 with §5, §6, §7 and refined §2 criteria. Record: `docs/reviews/requirements/feature-spec-batch03.json` (42 pass, 1 partial). Locked front-end design and contract are read-only.

## 1. What to audit
- For each of the 43 rows: is the verdict right and the evidence real? Is the 1 partial (7.7) honest?
- FEAT-009 §5: is the happy path, its starting state and end true to the designs (watchlist board, `contracts/openapi.yaml` lookupIsin and createBond, `contracts/shared-conventions.json` ErrorCode x-catalog client actions, integration-detail S8-L2-3.2 / 3.10, ADR-BE-0004)? Is every step's error path, message and next action right and is there no dead end? Does the Mermaid diagram match the written paths?
- FEAT-009 §6 and §7: are the answers true (app lock and engine ready, nonce, one owner, the data elements in `design/db/coverage/data-requirements-inventory.csv`, rules B10 / B11 in `design/db/coverage/business-rules.csv`, `fetch_run` trigger `isinEntry` written only at save)?
- FEAT-009 §2: are the criteria now binary, falsifiable, one sentence with numbered outcomes, units with population, no slash, no negative-only outcome, active voice, independent?
- The lint: does it enforce README §5 rules 7–8, §7, §8, §9 as claimed?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_feature_spec.py --check`, `check_feature_specs.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 43. Last line exactly: `TAG: RQ-FS-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-FS-B3-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY FAIL (REAL: §3 row 12 forbade the 401 retry that §5 and the contract allow; MINOR: §2 data lines and the §7 table differed, AC-6 had no reason, no rule IDs; MINOR: the lint missed spaced slashes and the cross-cutting rows), OpenCode PASS-WITH-MINORS (the diagram had no 400 return to Idle). Fixes: FEAT-009 0.4.2 — one 401 rule (re-read the nonce, send exactly once more); data lines with rule IDs, identical in §2 and §7; all 14 XC rows Given / When / Then with positive numbered outcomes; the diagram shows 400 → Idle and the 401 resend; README rule 7 covers cross-cutting criteria; lint 1.2.1 (XC shape, §2 ↔ §7 data sync, spaced slashes). Check each fix, that nothing else changed (`git diff 8feb7b51 <commit>`), and re-run the checks. Never run rm.
