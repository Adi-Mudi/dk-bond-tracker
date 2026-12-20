# Checklist audit · Contract design batch 8a — Stage 5 Third-party Contract (S8) groups 1–4 (29 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>` (the working tree may hold the PM's prepared next-batch edits — ignore them).

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). Batches 1–7 passed with both auditors. AGENTS.md "Checklist Audit Loop": every finding (REAL and MINOR) is fixed and re-audited until both auditors PASS. Subtab 8 (92 checkpoints) is split: 8a = groups 1–4, 8b = groups 5–7, 8c = groups 8–10.
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 8` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only rows with group number 1–4.

## 1. What to audit
**29 checkpoints S8-L1-1.1 … S8-L2-4.12.** Author's verdicts: `docs/reviews/contract-design/batch08a-stage-5.json` (pass 26, partial 2, pending 1). Contract under audit: `contracts/third_party_contract.json` 1.0.2-dev.2 (diff against the signed 1.0.x: `git diff <commit>~1 <commit> -- contracts/third_party_contract.json`). The mechanics are designed once in the locked backend Stage 6: `design/backend/integrations/integration-outline.json`, `integration-detail.json` — the contract points at them, it must not contradict them.
Look hardest at:
- vendor rows: new `wrapper` paths (match integration-outline S8-L1-1.13 and `design/backend/service-layer-plan.json`?), `operations_used` (complete and true? compare with the legacy wrapper constants under `legacy/src/bond_master/`, `legacy/src/gmail_oauth.py`, read-only reference, and the allow-list integration-detail S8-L2-3.17), `criticality`, `fallback`, `legal_basis`;
- level-2 4_1 (Google scopes / client type vs `design/backend/auth-security/auth-detail.json` S7-L2-4.19 and integration-outline D6-3) and 4_9 (client-side keys);
- new open items TP3-P7, TP3-P8 and catalog handoffs HO-CT-07, HO-CT-08 — real problems, correctly routed?
- group 3 verdicts (contract-side lock deferred to batch 11, as in batches 4 and 5).
Out of scope: groups 5–10 (batches 8b, 8c).

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 29). 5. Last line exactly: `TAG: CT-CHECKLIST-B8A <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B8A-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Round 2 — re-check of the round 1 findings
Round 1: AGY FAIL (4.1 REAL GitHub token; 4.4 MINOR retry text); OpenCode FAIL (3.4 REAL version raised twice) + 3 residual notes. The round-1 commit 078bf21b was amended (unpushed) to **e8712346** to keep the version number (1.0.2-dev.2); the round-2 commit builds on it. Dispositions: `batch08a-stage-5.json` › round_1. Diff: `git diff e8712346 <round-2 commit> -- contracts/third_party_contract.json docs/reviews/contract-design/batch08a-stage-5.json`.
Re-check rows **S8-L1-1.4, S8-L1-2.6, S8-L1-3.4, S8-L2-4.1, S8-L2-4.4, S8-L2-4.12** and run `python3 tools/versioning/check_versions.py --base origin/feat`. Read files with `git show <round-2 commit>:<path>`.
Reply as in §3 (counts out of 6). Last line exactly: `TAG: CT-CHECKLIST-B8AR2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B8AR2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
