# Checklist audit · System architecture design batch 4 — Architecture decisions (S4, 44 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09), deployment (10) and observability (11) checklists are closed. Now the system architecture checklist `tools/checklists/design/02_system-architecture.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/arch-design/show_batch.py 4` (md5 `56d1ed75709b1413092ff2354a95dc90`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies. The front-end design (design/frontend/stitch/confirmed, design/frontend) is LOCKED and read-only.
Architecture home: `design/architecture/architecture-design.json` — new in this batch: `decisions.pass1` (commit 09e6c3a3), its PROVISIONAL lock `design/architecture/locks/decisions-pass1-v0.1.0.json` (commit fab6129e; sha256 of json.dumps(decisions.pass1, ensure_ascii=False, sort_keys=True)), then `decisions.pass2`; NEW `design/architecture/adr/0001…0008-*.md` (MADR 4.0, status proposed until both auditors pass) and `design/architecture/adr/check_adrs.py`. Masters: design/backend/adr, service-layer-plan.json, feature-folder-map.json, design/backend/async, design/integration, design/deployment, .github/workflows. Batches 1–3 are closed.

## 1. What to audit
All 44 checkpoints S4-L1-1.1 … S4-L4-9.2. Author's verdicts and evidence: `docs/reviews/arch-design/batch04-decisions.json`.
Look hardest at: the git order and lock sha256 (recompute); every ADR claim against its master — above all the context map in 0004 (service-layer-plan.json calls_services), what CI really does today (0002, 0004, 0007) and the sync / async split in 0003; recompute every weighted total; are the options fair or is one a straw man?; one-way / two-way classes; do the ADRs contradict ADR-BE-0001…0009, ADR-OBS-0001 or the deployment ADR?; "by design" vs present tense.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 44). 5. Last line exactly: `TAG: ARCH-CHECKLIST-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: ARCH-CHECKLIST-B4-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
