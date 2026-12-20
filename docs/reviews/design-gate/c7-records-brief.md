# Audit brief — condition C7: the records before the signature (2026-12-20)

Read-only. Never run rm. Fresh clone of the commit named in the message. Reply: (1) commit, (2) findings `# | REAL / MINOR | what | evidence file:line | fix`, (3) each part checked or not, TAG line.

| Part | Record | Check |
|---|---|---|
| A | `docs/reviews/design-gate/design-gate.json` | ten areas, each link is the current lock record |
| B | `docs/planning/locks/requirements-baseline-v0.1.0.json` | every valid requirements document is in it, none superseded; numbers match the PRD and RTM |
| C | `docs/planning/design-status.html`, `docs/planning/implementation-readiness.html` | numbers and states are true today; nothing is called done that is not |
| D | `docs/README.md`, `docs/INDEX.json` | every folder of the repository is named, every named path exists |
| E | `docs/restructure/2026-12-08/README.md`, ADR-0001 › Updates | true against the git history (issue #348) and the folders; the checker's rule key equals the manifest's |
| F | `design/security/security-design.json` › `dependency_health` | covers LIB-4.3, 5.5, 5.6, 6.4; `security-requirements-v0.4.0.json` |
| G | `design/architecture/diagrams/*.svg` | one picture per diagram, equal to its source; CR-ARCH-05: Google Drive connection and backup key in the model, partner list and edge list agree with `design/security/backup-encryption.md`; contract 0.5.0 |
| H | reopen triggers in the security and integration lock records | same text as in their design files |
| I | `docs/reviews/design-gate/findings-register.json` | all findings of `docs/reviews/**` with owner, date and a true status (D15-F-01 is open) |
| J | whole repository | check_versions, check_locks, contract lock, back-end locks, all `--check` generators, database tests, structure check |

Decided, not a finding: the back-end design has no separate SVG files. The project rule allows one back-end design file only, and `backend_design_overview.html` already holds its pictures as SVG.

The database is unchanged; only a version text in `design/db/coverage/README.md` was regenerated after the release, and one sentence of the CR-018 report now says that the Developer confirmed the 90 days.

## Round 2

Round 1 (`a345e3ec`): AGY FAIL, OpenCode FAIL. All points fixed:
- the ten requirement suites of 2026-11-09 to 2026-11-23 are marked superseded by the PRD (only status, version and pointer changed); the baseline says what is not included, `requirements-plan.md` §4 explains it;
- `docs/INDEX.json` database entry; `.devcontainer/` in `docs/README.md`;
- security requirements document and generator at 0.4.0, like the lock;
- design-gate wording for Security and Integration; C7 shown as "in audit"; the Drive cipher wording in the readiness document;
- findings register: date raised per finding.

Check: (1) each point closed, (2) no new mistake (`git diff a345e3ec <commit>`), (3) part J. C7 is shown as closed only after both pass. Never run rm.

## Result

Round 2 (`9080b911`): AGY PASS, OpenCode PASS-WITH-MINORS; its two wording points in the readiness document are fixed. C7 closed 2026-12-20.
