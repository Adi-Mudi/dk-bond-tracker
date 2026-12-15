# Checklist audit · Stage 9 Output & gate — DK Bond Tracker back-end design

**READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.** AGY is on quota (resets about 2026-12-18): OpenCode audits alone; AGY gets one catch-up brief later.

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1–8 are complete; their gates are PROVISIONAL (the Developer signs everything once at the end). Stage 9 = checklist subtab 11 "Backend Output & gate" (81 checkpoints); it has no pass 1 lock. Batches: A = group 1 except 1.19; B = groups 2–3; C = groups 4–5 + 1.19 (be-lock). Print: `python3 -B design/backend/checklist-audit/show_batch.py 11`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.

## 1. Batch A — design artifacts
**S11-L1-1.1 … 1.18 and 1.20 = 19 checkpoints** in the new `design/backend/output-gate/output-gate.json` (with `adr_index`). Also check: the overview `design/backend/backend_design_overview.html` (design-version 1.9.0+stage5-8-labels) and `backend_design_overview.drawio` were relabelled for Stages 5–8 and the HTML got a violet error flow — `git diff 1f6766dc -- design/backend/backend_design_overview.*` shows the label changes; confirm both files carry the same labels, that none contradicts Stages 5–8 (Gmail via OAuth PKCE, no sign-in; Drive held; feedback by the Gmail API; SecretStore; Python 3.13), and that the drawio still parses. Check the README table against the folders (1.15), the ADR statuses vs the locks (1.2), 1.18 by git and `find backend -type f`, and 1.20 against `design/backend/locks/`.

## 2. How to judge
PASS = answered for this system with evidence that exists. PARTIAL = something missing or a claim wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once, plus a line for the diagrams). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 19). 5. Last line exactly: `TAG: BE-CHECKLIST-B12A-OC <PASS|PASS-WITH-MINORS|FAIL>`.
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Batch B — evidence pack and quality reviews (round B-1)
**S11-L2-2.1 … 2.14 and S11-L3-3.1 … 3.16 = 30 checkpoints** in `design/backend/output-gate/output-gate.json` 1.1.0+batch-b, with its new sections `sign_off_record`, `open_items`, `risk_register`, `tech_debt`, `spikes`, `past_incidents`, `raci`, `review_policy`, `consistency_scan`, `nfr_verification`. Also re-check the three batch A minors (1.2, 1.15, 1.20 — changelog 1.1.0).
New in this commit, check each:
- `design/backend/tools/check_locks.py` (run it; it must print `lock discipline: clean`). Its first run found two locked generated plans changed after lock s3 v0.3.0 → **CR-BE-L-03** in `layers/layers-detail.json › lock_rules › S3-L1-2.4` and new lock `locks/s3-layers-pass1-v0.4.0.json`: confirm the CR is honest (`git diff 188f409c HEAD -- design/backend/feature-folder-map.json design/backend/service-layer-plan.json`) and the new hashes match.
- `tools/check_counts.py` (2.5), `tools/gen_verification_trace.py --check` + `output-gate/verification-trace.csv` (2.2, 2.9, 2.10), `tools/gen_evidence_manifest.py --check` + `output-gate/evidence-manifest.json` (2.7, 2.11).
- `docs/planning/glossary.csv`: 15 terms appended and the alias 'job door' on Job scheduler (3.16) — are definitions true to the design records? Any name used in module / job / log-event names still missing?
- `open_items` (2.6): compare with the handoffs and open items in all stage records — anything open that is not listed, or listed but already closed?
- Subtab 1 (Three-layer rules, 49) was never done; it is planned as batch D — say if you see a reason it must come earlier.
Reply as in section 3 with total 30 (+ a line for the three re-checks); tag `BE-CHECKLIST-B12B-OC`.

## 5. Batch C — operate readiness and gate rules (round C-1)
Order changed as you advised in B-1: **C = S11-L4-4.1 … 4.16 and S11-L5-5.1 … 5.14 (30)**; D = subtab 1 Three-layer rules (49); E = S11-L1-1.19 be-lock + S11-L5-5.15 final gate, so the be-lock freezes everything.
Record: `output-gate/output-gate.json` 1.2.0+batch-c, new sections `exit_criteria`, `readiness_review`, `service_catalogue`. Check every cited stage checkpoint says what this record claims (runbooks, rollback, probes, load test, metrics_summary contents, flags, secrets). Also re-check the three B-1 minors (output-gate 1.1.1 changelog: 2.5 text; glossary Problem row; layers-detail S3-L1-2.4 evidence).
Reply as in section 3 with total 30 (+ a re-check line); tag `BE-CHECKLIST-B12C-OC`.

## 6. Batch D — subtab 1 Three-layer rules (round D-1)
**S1-L1-1.1 … S1-L4-6.2 = 49 checkpoints** (`python3 -B design/backend/checklist-audit/show_batch.py 1`) in the new `design/backend/layers/three-layer-rules.json` 1.0.0+batch-d, with `design_doc` (fixed skeleton), `review_questions`, `living_document` and `deviations` DV-1 (this subtab written last) and DV-2 (Layers pass 1 committed 43 min before the Inputs gate commit — check by git: 9163dd79 vs 41a398d6).
Also new: `adr/0009-no-application-cache.json` (written from the locked Stage 3 decision S5-L1-1.7/1.8 — confirm it adds nothing new), overview **card 3 Lifecycles** in `backend_design_overview.html` (design-version 1.10.0+lifecycle-card) and the drawio page 3 — check every state and transition against `design/db/schema.sql` CHECK values, `async/async-catalog.json` state_machines, auth (Gmail link) and runtime (engine process) records; card 1 link 9 no longer says "Signs in" (both files). Re-check B12C minor 4.10 (output-gate 1.3.0).
Reply as in section 3 with total 49 (+ re-check line); tag `BE-CHECKLIST-B12D-OC`.

## 7. Batch E — back-end lock and final gate (round E-1)
**S11-L1-1.19 and S11-L5-5.15** in `output-gate/output-gate.json` 1.4.0+batch-e, and the new `design/backend/be-lock.json`: lock date, baseline (SHA-256 of `output-gate/evidence-manifest.json` + the current pass 1 lock of each subtab), proposed tag rule, signers (PROVISIONAL), append-only `decisions` with the outcome **Conditional Go (PROVISIONAL)**, rationale, conditions (= open_items kind 'condition'), next milestone. Check: `python3 -B design/backend/tools/check_locks.py` (now also checks the be-lock baseline), `check_counts.py` (all 999 keyed), `gen_evidence_manifest.py --check` (be-lock is left out of the manifest because it holds the manifest's hash). Is the outcome justified by exit_criteria EC-1…EC-8? Is any condition missing?
Also: the whole Stage 9 set — anything still inconsistent across output-gate, three-layer-rules, README, stages.json?
Reply as in section 3 with total 2 (+ a line for the whole-set check); tag `BE-CHECKLIST-B12E-OC`.

## 8. AGY catch-up — Stage 8 pass 2 and Stage 9 (one round, AGY only)
AGY was on quota while OpenCode audited alone; this catch-up is a condition of the final sign-off (output-gate open_items, be-lock BE-GO-1…3). Audit the HEAD when you start, read-only as in the header.
**Part 1 — Stage 8 Runtime & config pass 2 (53 ids):** `design/backend/runtime/runtime-detail.json` (S10 groups 3–10), as briefed in `checklist-audit/batch11_brief.md` sections 4–6; OpenCode's rounds A-1…C-1 are in `runtime/pass2-review.json`.
**Part 2 — Stage 9 (81 + 49 ids):** `output-gate/output-gate.json` (subtab 11, with `audit_rounds` A-1…E-1), `layers/three-layer-rules.json` (subtab 1), `be-lock.json`, `adr/0009-no-application-cache.json`, overview card 3 + drawio page 3, the tools `check_locks.py`, `check_counts.py`, `gen_evidence_manifest.py`, `gen_verification_trace.py` (run them), CR-BE-L-03 / lock s3 v0.4.0, the glossary rows. Print the ids with `show_batch.py 10`, `11`, `1`.
Focus on what one auditor may have missed: security (you are the Security Plan reviewer), claims that cite another record, and whether Conditional Go is justified.
Reply as in section 3 but list only PARTIAL / FAIL ids in the findings table and give counts per part (53, 81, 49); last line exactly: `TAG: BE-CHECKLIST-AGY-CATCHUP <PASS|PASS-WITH-MINORS|FAIL>`. Send to t29f with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 9. AGY re-check of the catch-up findings (round AGY-2)
Re-check only your 7 findings at the new HEAD: #1 CX-S9-1 (runtime-detail S10-L3-5.5, S10-L4-7.6); #2 drawio page 2 violet error flow + legend; #3–#5 output-gate 1.2, 1.13, 2.6; #6–#7 EC-4 — `gen_evidence_manifest.py` now leaves out `checklist-audit/` (audit briefs are instructions, not design; so this brief edit does not stale it) and `check_locks.py` re-builds the manifest, so a stale one fails; be-lock BE-GO-4 re-cuts the baseline. Also HO-S9-01 (your stale-nonce note → frontend lane). Run `check_locks.py` and every `--check`.
Reply: one line per finding (CLOSED / OPEN) + anything new; last line exactly `TAG: BE-CHECKLIST-AGY-RECHECK <PASS|FAIL>`; send to t29f, then stop.
