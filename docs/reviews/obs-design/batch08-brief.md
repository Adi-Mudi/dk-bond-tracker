# Checklist audit · Observability design batch 8 — Response Readiness (S8, 66 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09) and deployment (10) checklists are closed. Now the observability design checklist `tools/checklists/design/11_observability.json` is audited in 10 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/obs-design/show_batch.py 8` (md5 `0e2ad91a76a1f58605ca47216fe1e80a`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies.
Observability home: `observability/observability-design.json` — new in this batch: `response_2026_12`, and NEW FILES: `observability/runbooks/*.md` (9, one per alert rule in observability/alerts/*.yaml) and `observability/templates/{runbook-template,incident-note,postmortem,problem-record}.md`. Masters: errors-detail S9-L6-8.3 / 8.4 / 8.7 / 8.10 / 8.11, design/backend/auth-security/incident-runbook.json, design/backend/integrations/integration-runbook.json, security design regulation_check. One-person project (accepted limit S9-L6-8.7). Batches 1–7 are closed.

## 1. What to audit
All 66 checkpoints S8-L1-1.1 … S8-L4-7.3. Author's verdicts and evidence: `docs/reviews/obs-design/batch08-response.json`.
Look hardest at: every runbook — do its jq queries use real event and field names (errors-detail event_catalog, semconv.json)? do its steps contradict the back-end runbooks or the roll-forward rule? is any step unsafe for data (uninstall, clear data)?; every alert rule has exactly one runbook; n/a vs adapted for the one-person rows; regulatory row vs security design regulation_check; "by design" vs present tense.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 66). 5. Last line exactly: `TAG: OBS-CHECKLIST-B8 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OBS-CHECKLIST-B8-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
