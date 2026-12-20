# Requirements audit · design-constraints checklist batch 2 (step 4.2 batch 29) — groups 5–8, 28 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/05_design-constraints.json`, groups 5–8 (5.1–8.5). `docs/planning/design-constraints.md` gains DC-022…027 (tools, stack, security level, licence allow-list, conventions, two auditors), two columns on every row (Cost of compliance; Linked decisions and requirements), §4b internal forces, §6 boundary rule and §7 governance. The checker covers the new columns and categories. Record: `docs/reviews/requirements/design-constraints-batch02.json` (28 pass — challenge any).

## 1. What to audit
- For each of the 28 rows: is the verdict right and the evidence real? All 28 are marked pass; say where a partial is truer.
- Are the new rows real constraints (no free choice now, named source) — especially DC-023 (a stack chosen by ADR is now obeyed) and DC-027 — and are their sources, costs and links true (`design/backend/runtime-config/runtime-detail.json` S10-L4-8.3, `design/security/security-design.json`, `design/security/risks.json` W-01, AGENTS.md, ADR files)?
- §6: is the boundary applied right (every decision named is an ADR or decision record, not a constraint)? §7: is the conflict list complete, and are the waiver and renewal rules true?
- Are the cost and linked-decision values true for DC-001…021?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `check_design_constraints.py` (also on a broken scratch copy), `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 28. Last line exactly: `TAG: RQ-DC-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DC-B2-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: OpenCode PASS; AGY FAIL — fixed (record › `round_1` › dispositions): DC-026 wording (folders kebab-case, language standards, CI commit check), the OQ-10 conflict in §7, the 12-month cap on event-bound review dates (now enforced by the checker). Check these, that nothing else changed (`git diff 27fed654 <commit>`), try the new date cap on a broken scratch copy, and re-run the checks. Never run rm.
