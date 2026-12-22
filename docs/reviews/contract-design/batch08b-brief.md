# Checklist audit · Contract design batch 8b — Stage 5 Third-party Contract (S8) groups 5–7 (33 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). Batch 8a (groups 1–4) passed with both auditors. AGENTS.md "Checklist Audit Loop" applies.
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 8` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only rows with group number 5, 6 and 7.

## 1. What to audit
**33 checkpoints S8-L2-5.1 … S8-L3-7.16.** Author's verdicts: `docs/reviews/contract-design/batch08b-stage-5.json` (pass 28, partial 2, pending 1, n/a 2). Contract: `contracts/third_party_contract.json` 1.0.2-dev.4 (`git diff <commit>~1 <commit> -- contracts/third_party_contract.json` shows this batch's additions). The mechanics live in the locked backend design `design/backend/integrations/integration-detail.json` (and `integration-outline.json`, `design/backend/auth-security/auth-detail.json`) — the contract must point at them and never contradict them (batch 8a found three such contradictions; please hunt for more).
Look hardest at: per-row `sla_support`, `supplier_assessment`, `quota`, `vendor_references` (true? the GitHub limit, the Gmail limits); level-2 `6_10_sdk_and_libraries` (is SEC-07 really not wired in `.github/workflows/`?), `7_reliability_source` numbers, `7_12_unknown_outcome`, `7_13_reconciliation`; TP3-P2 reopened, new TP3-P9 / TP3-P10; the n/a rows 6.8 (ID token) and 7.16 (SMS).
Out of scope: groups 1–4 (closed) and 8–10 (batch 8c).

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 33). 5. Last line exactly: `TAG: CT-CHECKLIST-B8B <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B8B-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Round 2 — re-check of the round 1 findings
Round 1 (commit `92c1e1ca`): AGY PASS-WITH-MINORS (5.6 Drive copy, 6.7 operation / drill, residual 6.10 lock file / SBOM); OpenCode FAIL (7.3 REAL alert copy marker that does not exist; 5.6 MINOR Gmail message id). Dispositions: `batch08b-stage-5.json` › round_1; new catalog handoff HO-CT-09. Diff: `git diff 92c1e1ca <round-2 commit> -- contracts/ docs/reviews/contract-design/batch08b-stage-5.json`.
Re-check rows **S8-L2-5.6, S8-L2-6.7, S8-L2-6.10, S8-L3-7.3, S8-L3-7.12** and scan the whole of `contracts/third_party_contract.json` once more for any statement that contradicts the backend design. Run `python3 tools/versioning/check_versions.py --base origin/feat`. Read files with `git show <round-2 commit>:<path>`.
Reply as in §3 (counts out of 5). Last line exactly: `TAG: CT-CHECKLIST-B8BR2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B8BR2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
