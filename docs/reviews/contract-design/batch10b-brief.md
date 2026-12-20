# Checklist audit · Contract design batch 10b — Governance & Evolution (S10) groups 3–7 (30 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). AGENTS.md "Checklist Audit Loop" applies. Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 10` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only groups 3–7 (S10-L2-3.1 … S10-L4-7.4). Batches 1–9 and 10a are closed.

## 1. What to audit
Author's verdicts: `docs/reviews/contract-design/batch10b-governance.json`. Gaps fixed in this batch: `contracts/catalog.json` › `governance` (lifecycle_mapping … gate_proof), exceptions EX-3 / 6 / 7 / 11 / 13 re-open triggers, `contracts/CHANGELOG.md` Migration (CR-API-05) paragraph; hand-off HO-CT-15. Sources: `contracts/catalog.json`, `contracts/.spectral.yaml` + `tools/spectral-rules/`, `contracts/shared-conventions.json` (versioning), `contracts/api_style_selection.json`, `design/backend/api/api-outline.json` S4-L1-1.8, `CODEOWNERS`, `.github/workflows/contract-lint.yml`, `contracts/oasdiff-levels.txt`.
Look hardest at: the n/a rows 3.4, 3.7, 6.6 (EX-8: app and engine in one APK, one client); 3.5 deprecation without headers; 4.2 migration note; 6.8 exception expiries; 7.1–7.4 gate.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 30). 5. Last line exactly: `TAG: CT-CHECKLIST-B10B <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B10B-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.


## 4. Round 2 — re-check of the round 1 findings
Round 1 (`b5b67624`): AGY FAIL and OpenCode FAIL on the same row 5.3 (only 3 of 5 health metrics — REAL), plus 4.1 changelog homes overstated and 4.2 no before / after example. Dispositions: record › round_1 — catalog health_metrics gains review wait time, deprecated-API usage, catalog coverage; governance.communication.changelog states each home; CHANGELOG.md migration paragraph gains a before / after body + pointer to the openapi examples; 3.1 cites api_style_selection 1.3_base_url_version.
Re-check rows **S10-L2-3.1, S10-L3-4.1, 4.2, 5.3** at the round-2 commit (`git diff b5b67624 <commit>`). Counts out of 4. Last line: `TAG: CT-CHECKLIST-B10BR2 <…>` (AGY) or `TAG: CT-CHECKLIST-B10BR2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
