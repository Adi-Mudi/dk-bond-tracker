# Checklist audit · System architecture design batch 1 — Overview (S1, 52 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09), deployment (10) and observability (11) checklists are closed. Now the system architecture checklist `tools/checklists/design/02_system-architecture.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/arch-design/show_batch.py 1` (md5 `56d1ed75709b1413092ff2354a95dc90`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies. The front-end design (design/frontend/stitch/confirmed, design/frontend) is LOCKED and read-only.
Architecture home: NEW `design/architecture/architecture-design.json` (overview, inputs, orientation, principles, quality_goals, essential_points, strategy, problem_value, style, evolvability, gap_transition, constraints, key_terms, formats, governance) and NEW `design/architecture/workspace.dsl` (Structurizr DSL — one model; context, container and two deployment views). Sibling designs are cited, not copied: design/backend, contracts/, design/db, design/security, design/integration, design/nfr, design/deployment, observability/.

## 1. What to audit
All 52 checkpoints S1-L1-1.1 … S1-L4-9.2. Author's verdicts and evidence: `docs/reviews/arch-design/batch01-overview.json`.
Look hardest at: every version and number cited for the inputs (NFR ids and thresholds, sibling lock versions, PRD version, capacity) — does the source say it?; is workspace.dsl a valid, consistent Structurizr model (each element once, views, technology on every element) and does it agree with the back-end and deployment designs?; principles and quality goals vs the back-end inputs (design/backend/inputs/inputs.json quality_goals); the adapted two-pass rule; scope-out vs the owner rulings (no export, no server); "by design" vs present-tense claims.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 52). 5. Last line exactly: `TAG: ARCH-CHECKLIST-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: ARCH-CHECKLIST-B1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
