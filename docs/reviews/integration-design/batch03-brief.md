# Checklist audit · Integration design batch 3 — Per integration (S3, 36 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone; the engine pulls from 11 public market / rating / regulator sites, GitHub Releases and (opt-in) the Gmail API; Google Drive held behind SEC-P7. The contract (04) and security (07) checklists are closed. Now the integration design checklist `tools/checklists/design/08_integration.json` is audited in 5 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/integration-design/show_batch.py 3` (md5 `4c9c37ae11f2f7498ef8158bea1647a8`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end. AGENTS.md "Checklist Audit Loop" applies.
Integration home: `design/integration/` — `integration-design.json` (new: charter + standards register; it points to, never copies, the masters), `catalog.json` (new: one row per seam, generated from the vendor table), `fixtures/`. Masters: `contracts/third_party_contract.json` (vendor table, buy-vs-build, sandbox policy, webhooks), `design/backend/integrations/` (integration-outline.json pass 1 S8-L1-*, integration-detail.json pass 2 S8-L2…L5, integration-runbook.json — all audited earlier in the back-end stage), `design/backend/adr/0004`, `0005`, `0007`.

## 1. What to audit
All 36 checkpoints S3-L1-1.1 … S3-L3-4.4. Author's verdicts and evidence: `docs/reviews/integration-design/batch03-per-integration.json`. New in this batch: `per_integration_2026_12` + HO-INT-02 / HO-INT-03 in integration-design.json (cross-walk to S8-L4 / L5 / L6, third-party vendor rows — every cited S8 id must exist and say what the row claims).
Look hardest at: every seam covered (11 sources, Google, GitHub — Drive held); 1.10 / 1.12 partials and their handoffs; 1.11 expected peak numbers; 2.4 uncertain write (Gmail Message-ID, CX-S4-4); 2.7 timeouts not from p99; 2.8 compensation claim (check auth-outline correction (d)); 3.2 / 3.6 no trace header to vendors; 3.7 n/a; 3.8 partial; pending vs partial.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 36). 5. Last line exactly: `TAG: INT-CHECKLIST-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: INT-CHECKLIST-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
