# Checklist audit · Contract design batch 9a — Stage 6 Component Contract (S9) groups 1–4 (31 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). AGENTS.md "Checklist Audit Loop" applies. Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 9` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only groups 1–4 (S9-L1-1.1 … S9-L2-4.11).
**Scope rule (Developer 2026-12-16):** the front-end design is locked — `design/frontend/stitch/confirmed/` and `design/frontend/` are never edited by this lane. The component contract `design/frontend/components_contract.json` lives there, so this batch is READ-ONLY on it: gaps are recorded as hand-offs HO-FE-01…04 (`contracts/catalog.json` › handoffs) and the rows stay partial / pending. Judge whether each verdict is honest and whether every gap has a hand-off — not whether the rows are closed.

## 1. What to audit
Author's verdicts: `docs/reviews/contract-design/batch09a-stage-6.json` (pass 9, partial 19, pending 3). Sources: `design/frontend/components_contract.json`, `docs/planning/component-inventory.html`, `design/frontend/stitch/confirmed/essentials/app_components.html`, `design/frontend/stitch/confirmed/STITCH_LOCK_REGISTRY.json`, `contracts/stage_selection.json`.
Look hardest at: rows marked pass (are they really met?); 1.3 / 4.11 stale path; 2.5 page-local count; 4.2 cap 8 vs checklist 9; 3.1 walkthrough evidence; any gap without a hand-off.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 31). 5. Last line exactly: `TAG: CT-CHECKLIST-B9A <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B9A-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Round 2 — re-check of the round 1 findings
Round 1 (`284768a1`): AGY FAIL (3.1 re-walkthrough hand-off REAL; 4.6 themes path; 2.4 / 2.10 pointers; 4.1 and 4.2 → partial); OpenCode FAIL (4.3 → partial: stale paths in 1_6 / 1_7 / 1_9 without hand-off, REAL). Dispositions: record › round_1; HO-FE-01 lists all five stale paths, HO-FE-03 source, HO-FE-04 extended (controlled inputs, cap-by-ADR), new HO-FE-05 (re-walkthrough → lock). Note 4.2: you split (AGY partial, OpenCode pass) — kept partial because the checklist's "change only by ADR" is not written; say whether you accept.
Re-check rows **S9-L1-2.4, 2.10, 3.1, S9-L2-4.1, 4.2, 4.3, 4.4, 4.6** and HO-FE-01…05 at the round-2 commit (`git diff 284768a1 <commit>`). Reply as in §3 (counts out of 8). Last line: `TAG: CT-CHECKLIST-B9AR2 <…>` (AGY) or `TAG: CT-CHECKLIST-B9AR2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
