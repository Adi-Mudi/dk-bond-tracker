# Checklist audit · Observability design batch 4 — Logs & Events (S4, 70 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 4` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home: `observability/observability-design.json` — new in this batch: `logs_events_2026_12` + HO-OBS-02, and a correction (`corrections_2026_12`): there is no log export — the Developer reads logs from a debug build over USB (errors-detail S9-L5-7.1, 7.13); fixed in the overview consumers, inputs AS-02 / residency and collector.yaml. Batches 1–3 are closed or closing.

## 1. What to audit
All 70 checkpoints S4-L1-1.1 … S4-L4-7.3. Author's verdicts and evidence: `docs/reviews/obs-design/batch04-logs.json`.
Look hardest at: every S9 checkpoint cited (errors-detail S9-L3 / L4 / L5) — does it say what the row claims?; 1.8 streams (audit in the database, the rest in one file — partial right?); 1.6 one timestamp adapted; 4.8 log-write failure (HO-OBS-02); the retention table vs NFR-OBS-001, DBC-23 and integration S8-L5-12.5; the export correction; avoided rows by design.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 70). 5. Last line exactly: `TAG: OBS-CHECKLIST-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B4-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
