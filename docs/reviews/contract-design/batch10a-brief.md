# Checklist audit · Contract design batch 10a — Governance & Evolution (S10) groups 1–2 (18 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). AGENTS.md "Checklist Audit Loop" applies. Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 10` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only groups 1–2 (S10-L1-1.1 … S10-L2-2.8). Batches 1–9 are closed.

## 1. What to audit
Author's verdicts: `docs/reviews/contract-design/batch10a-governance.json`. Gaps fixed in this batch: `contracts/catalog.json` › `governance` (new block) and `owner` / `docs` / `style_guide` on every `contracts[]` entry; hand-off HO-CT-13. Sources: `contracts/catalog.json`, `contracts/.spectral.yaml` + `tools/spectral-rules/`, `contracts/shared-conventions.json` (versioning), `contracts/api_style_selection.json`, `design/backend/api/api-outline.json` S4-L1-1.8, `CODEOWNERS`, `.github/workflows/contract-lint.yml`, `contracts/oasdiff-levels.txt`.
Look hardest at: 1.1 (is "central review" with one team honest?); 1.2 / 1.3 (do the guide and the ruleset agree?); 1.10 (no running code yet — is pass right?); 2.3 (partial because of HO-CT-12 — the Developer must approve the CI rule); 2.6 review SLA (decided PROVISIONAL here).

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 18). 5. Last line exactly: `TAG: CT-CHECKLIST-B10A <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B10A-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Round 2 — re-check of the round 1 findings
Round 1 (`ebbceca7`): AGY FAIL and OpenCode FAIL, same two rows (1.3 → partial: guide list vs ruleset; 1.10 → pending: no running code, parity job starts with the walking skeleton), plus minors (1.8 evidence; 2.5 security-review homes; 2.6 PROVISIONAL). Dispositions: record › round_1; HO-CT-14 (api-outline style_guide alignment, locked back-end file); catalog reviewers + governance review_tiers / review_sla.
Re-check rows **S10-L1-1.2, 1.3, 1.8, 1.10, S10-L2-2.5, 2.6** and HO-CT-14 at the round-2 commit (`git diff ebbceca7 <commit>`). Counts out of 6. Last line: `TAG: CT-CHECKLIST-B10AR2 <…>` (AGY) or `TAG: CT-CHECKLIST-B10AR2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
