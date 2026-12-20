# Checklist audit · System architecture design batch 5 — Quality & risks (S5, 44 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09), deployment (10) and observability (11) checklists are closed. Now the system architecture checklist `tools/checklists/design/02_system-architecture.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/arch-design/show_batch.py 5` (md5 `56d1ed75709b1413092ff2354a95dc90`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies. The front-end design (design/frontend/stitch/confirmed, design/frontend) is LOCKED and read-only.
Architecture home: `design/architecture/architecture-design.json` — new in this batch: `quality.pass1` with NEW `design/architecture/quality-scenarios.json` (commit 2040f7b0), the PROVISIONAL lock `design/architecture/locks/quality-pass1-v0.1.0.json` (commit fdb3110c; sha256 of json.dumps(quality.pass1, ensure_ascii=False, sort_keys=True) and of quality-scenarios.json), then `quality.pass2` and NEW `design/architecture/risk-register.json`. Masters: design/nfr/nfr-design.json, design/security/threat-model.json and risks.json, design/deployment, observability/slo and error-budget-policy.md, design/backend/inputs/inputs.json, design/db/operations/topology.md. Batches 1–4 are closed.

## 1. What to audit
All 44 checkpoints S5-L1-1.1 … S5-L5-9.2. Author's verdicts and evidence: `docs/reviews/arch-design/batch05-quality.json`.
Look hardest at: the git order and lock sha256 (recompute); every number and measure against its master — any invented?; STRIDE per boundary vs the threat model; risk scores and whether each score ≥ 9 has a treatment with a due point; missing system-level risks; non-risks (is the evidence real?); is the error-budget conflict (HO-AR-03) described correctly; claims of testing or measurement that has not happened.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 44). 5. Last line exactly: `TAG: ARCH-CHECKLIST-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: ARCH-CHECKLIST-B5-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
