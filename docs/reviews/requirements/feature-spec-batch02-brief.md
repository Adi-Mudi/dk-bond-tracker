# Requirements audit · feature-spec checklist batch 2 (step 4.2 batch 39) — Functional subtab groups 1–3, 49 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/08_feature-spec.json`, subtab 2 Functional, groups 1 (entry), 2 (acceptance criteria) and 3 (edge cases). The checklist runs once per project: rules go into the template and the lint, and the pilot spec shows them. This commit adds README §5 (how to write §2) and §6 (how to write §3), lint 1.1.0 (§2 parts, 3–8 Given / When / Then criteria, a cross-cutting row for every header security ID, the 27 edge kinds in order with marks), and the pilot `docs/specs/FEAT-009.md` 0.3.0 with §2 (terms, FEAT-009.FR-001…006, AC-1…7, XC-1…14, criteria that do not apply) and §3 (27 edge rows). Record: `docs/reviews/requirements/feature-spec-batch02.json` (48 pass, 1 partial). Locked front-end design and contract are read-only.

## 1. What to audit
- For each of the 49 rows: is the verdict right and the evidence real?
- FEAT-009 §2: is each criterion true against its sources — PRD WL-C2, WL-C3, WL-C5, WL-C7, WL-X1, WL-X4 (`docs/planning/dk_bond_tracker_global_prd_20261130.json`), the contract (`lookupIsin`, `createBond`, `contracts/schemas/lookup.json`, `contracts/shared-conventions.json` Isin, the 429 / 502 responses), the integration design (`design/backend/integrations/integration-detail.json` S8-L2-3.1–3.4, 3.10, 3.11), ADR-BE-0004 (30 s), the security requirements of the header, the NFR ids? Is any criterion vague, design-not-outcome, dependent on another, untestable, or missing an unhappy path? Is any copy contradicting the locked watchlist board (`design/frontend/stitch/confirmed/watchlist/`)?
- FEAT-009 §3: is each scene testable and its expected result consistent with the designs; is each mark right?
- The lint: does it enforce README §5 and §6 as claimed (try mentally: 2 criteria, a criterion without "then", a missing security ID, a missing or reordered edge kind)?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_feature_spec.py --check`, `check_feature_specs.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 49. Last line exactly: `TAG: RQ-FS-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-FS-B2-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY FAIL (REAL: XC-7 put Company among the facts createBond refuses; REAL: "Found (NSDL)" / "Found (BSE)" has no contract field and differs from the board; MINOR: record §3 pointers off by one; MINOR: XC-13 missed outbound_call, IR-011 not in the header, "Checking..." vs board "Checking"), OpenCode PASS. Fixes (3286566b): FEAT-009 0.3.1 — Terms split fetched facts from official bond facts (DBC-28 list from createBond), used in FR-002, XC-7, the user story and §1 (outline re-approved PROVISIONAL); labels "Found (NSDL/BSE)" and "Checking" as the board; XC-13 names outbound_call; the scaffold adds IR-011 to every screen feature; record pointers 3.8–3.27 corrected. Check each fix, that nothing else changed (`git diff 1d5aab28 <commit>`), and re-run the checks. Never run rm.
