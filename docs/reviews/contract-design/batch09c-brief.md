# Checklist audit · Contract design batch 9c — Stage 6 Component Contract (S9) groups 7–10 (36 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). AGENTS.md "Checklist Audit Loop" applies. Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 9` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only groups 7–10 (S9-L3-7.1 … S9-L4-10.3); groups 1–6 closed in batches 9a, 9b.
**Scope rule (Developer 2026-12-16):** the front-end design is locked — `frontend/confirmed/` and `design/frontend/` are never edited by this lane. The component contract `design/frontend/components_contract.json` lives there, so this batch is READ-ONLY on it: gaps are recorded as hand-offs HO-FE-01…07 (`contracts/catalog.json` › handoffs) and the rows stay partial / pending. Judge whether each verdict is honest and whether every gap has a hand-off — not whether the rows are closed.

## 1. What to audit
Author's verdicts: `docs/reviews/contract-design/batch09c-stage-6.json` (see counts). Sources: `design/frontend/components_contract.json`, `docs/planning/component-inventory.html`, `frontend/confirmed/essentials/app_components.html`, `frontend/confirmed/STITCH_LOCK_REGISTRY.json`, `contracts/stage_selection.json`.
Look hardest at: the n/a rows 7.9 (one theme, Q12) and 8.9 (no catalog tool); 8.5 (the Flutter CI workflow claimed by the contract was retired — verify with git log); the group 9 "prevented by a written rule" passes; 10.1–10.3 freeze gate. Extra sources: frontend/confirmed/essentials/app_essentials.html, .github/workflows/, config/scripts/check_flutter_imports.sh.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 36). 5. Last line exactly: `TAG: CT-CHECKLIST-B9C <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B9C-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.


