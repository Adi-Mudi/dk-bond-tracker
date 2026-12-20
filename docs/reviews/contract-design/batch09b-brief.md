# Checklist audit · Contract design batch 9b — Stage 6 Component Contract (S9) groups 5–6 (26 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). AGENTS.md "Checklist Audit Loop" applies. Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 9` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only groups 5–6 (S9-L2-5.1 … S9-L3-6.12); groups 1–4 closed in batch 9a.
**Scope rule (Developer 2026-12-16):** the front-end design is locked — `design/frontend/stitch/confirmed/` and `design/frontend/` are never edited by this lane. The component contract `design/frontend/components_contract.json` lives there, so this batch is READ-ONLY on it: gaps are recorded as hand-offs HO-FE-01…06 (`contracts/catalog.json` › handoffs) and the rows stay partial / pending. Judge whether each verdict is honest and whether every gap has a hand-off — not whether the rows are closed.

## 1. What to audit
Author's verdicts: `docs/reviews/contract-design/batch09b-stage-6.json` (see counts). Sources: `design/frontend/components_contract.json`, `docs/planning/component-inventory.html`, `design/frontend/stitch/confirmed/essentials/app_components.html`, `design/frontend/stitch/confirmed/STITCH_LOCK_REGISTRY.json`, `contracts/stage_selection.json`.
Look hardest at: the "pending" verdicts (is the rule really written, with only the per-component table deferred?); the pass rows 5.6, 6.2–6.6; whether every partial row has a hand-off (HO-FE-02 / 04 / 06).

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 26). 5. Last line exactly: `TAG: CT-CHECKLIST-B9B <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B9B-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.


## 4. Round 2 — re-check of the round 1 findings
Round 1 (`35e1ad21`): AGY PASS-WITH-MINORS (6.2 → partial; 6.4 script scope; 5.14 HO-FE-06 halves; 6.6 path + hand-off sources); OpenCode PASS-WITH-MINORS (HO-FE-02 / 04 source lines). Dispositions: record › round_1. Re-check rows **S9-L3-6.2, 6.4, 6.6, S9-L2-5.14** and the HO-FE-01 / 02 / 04 / 06 text and sources at the round-2 commit (`git diff 35e1ad21 <commit>`). Counts out of 4. Last line: `TAG: CT-CHECKLIST-B9BR2 <…>` (AGY) or `TAG: CT-CHECKLIST-B9BR2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
