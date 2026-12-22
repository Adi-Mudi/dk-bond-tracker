# Checklist audit · System architecture design batch 6 — Architecture Lock (S6, 41 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android shell + embedded Python 3.13 engine on `127.0.0.1:5000`, SQLite `bonds.db`; one owner, one phone. Contract (04), security (07), integration (08), non-functional (09), deployment (10) and observability (11) checklists are closed. Now the system architecture checklist `tools/checklists/design/02_system-architecture.json` is audited in 6 batches, one per subtab. Print the checkpoints: `python3 -B docs/reviews/arch-design/show_batch.py 6` (md5 `56d1ed75709b1413092ff2354a95dc90`). Approvals are PROVISIONAL (Developer's delegation); the Developer signs once at the end; rows that need the final signature stay pending. AGENTS.md "Checklist Audit Loop" applies. The front-end design (design/frontend/stitch/confirmed, design/frontend) is LOCKED and read-only.
Architecture home: `design/architecture/` — new in this batch: commit 9e8d9bb6 (CR-ARCH-03 and CR-ARCH-04: model fixed after the first run of the Structurizr CLI, flows corrected against contract 0.4.0, overview page aligned, context lock v0.4.0, containers lock v0.2.0), and in the commit under audit (NEW `tools/versioning/check_locks.py`: checksums on the released form of a file; stale checksums in contract, observability and quality lock records refreshed), then `lock` in architecture-design.json and NEW `design/architecture/lock-record.json`. The CLI is installed at `~/tools/structurizr/structurizr.sh`; run `validate` and `inspect` on a COPY of design/architecture outside the repository (it needs README.md and adr/ beside the .dsl files; redirect stdin from /dev/null). Batches 1–5 are closed. NOTE: batches 2 and 3 were passed with factual errors that are corrected here — check facts against the masters, do not rely on earlier passes.

## 1. What to audit
All 41 checkpoints S6-L1-1.1 … S6-L4-6.2, and the two change requests. Author's verdicts and evidence: `docs/reviews/arch-design/batch06-lock.json`.
Look hardest at: (1) run check_locks.py, then try to find a way it would miss a real content change; (2) confirm from git history that the refreshed checksums in contracts/locks, observability/lock-record.json and the quality lock changed only for the version line (catalog.json is the one stated exception); (3) run the Structurizr CLI yourself if you can; (4) every step of the 4 dynamic views against contracts/openapi.yaml; (5) system-architecture-overview.html: all 42 flows against contract 0.4.0 and the rulings DBC-11, DBC-12, DBC-24, DBC-28, OD-1…OD-4 — report any other stale statement; (6) the alignment table: is a conflict with a sibling lock missing?; (7) glossary terms.

## 2. How to judge
PASS = the verdict is right for this system and the evidence exists and says what the row claims. PARTIAL = something missing or a claim wrong. FAIL = not answered or verdict wrong. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 41). 5. Last line exactly: `TAG: ARCH-CHECKLIST-B6 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: ARCH-CHECKLIST-B6-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
