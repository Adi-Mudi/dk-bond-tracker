# Checklist audit · System architecture design batch 2 — System context (S2, 36 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09), deployment (10) and observability (11) checklists are closed. Now the system architecture checklist `tools/checklists/design/02_system-architecture.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/arch-design/show_batch.py 2` (md5 `56d1ed75709b1413092ff2354a95dc90`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies. The front-end design (design/frontend/stitch/confirmed, design/frontend) is LOCKED and read-only.
Architecture home: `design/architecture/architecture-design.json` — new in this batch: `context.pass1` (commit 9103313d), its PROVISIONAL lock `design/architecture/locks/context-pass1-v0.1.0.json` (commit 070dffe5, sha256 of the canonical JSON of context.pass1 and of workspace.dsl), then `context.pass2` (data flows with classes, zones, environments, residency, regulation, diagram rules); NEW `design/architecture/context-partners.json`. The Context view is `systemContext` in `design/architecture/workspace.dsl`. Batch 1 is closed.

## 1. What to audit
All 36 checkpoints S2-L1-1.1 … S2-L4-8.2. Author's verdicts and evidence: `docs/reviews/arch-design/batch02-context.json`.
Look hardest at: the pass-1 / lock / pass-2 order in git (git log --oneline 9103313d^..HEAD) and the lock sha256 (recompute: sha256 of json.dumps(context.pass1, ensure_ascii=False, sort_keys=True) at 070dffe5, and of workspace.dsl); externals vs design/integration/catalog.json (IF-EXT-001…004) and the integration design — criticality, interface, failure behaviour; data classes vs the contract data-class tags and the security design; any hidden external (crash SDK, analytics) or missing actor; "by design" vs present tense.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 36). 5. Last line exactly: `TAG: ARCH-CHECKLIST-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: ARCH-CHECKLIST-B2-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
