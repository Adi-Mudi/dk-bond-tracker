# Batch 7 (Governance & Security, S9) — one merged findings list with dispositions (S9-13.6, S9-13.7)

Rounds: old checklist batch 7 (`reports/batch07_agy.txt`) · updated checklist (1,222 checkpoints): AGY round 1 `reports/batch07_v2_agy.txt` (FAIL 37/21/4/11). OpenCode came back on 2026-12-10 (new account); its batch 7 report is added here when it arrives.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1 | S9-13.3 | breach response | **fixed**: scope, decider, 72-hour defect decision, why no authority notice | governance/retention-and-erasure.md, operations/runbooks.md |
| 2 | S9-13.4 | processors register | **fixed**: no developer processor; owner-chosen services listed; Art. 28 N/A reason | governance/retention-and-erasure.md |
| 3 | S9-13.10 | hand-over list | **fixed**: G1–G8 | governance/handover.md |
| 4 | S9-13.7 | dispositions | **fixed**: this file | — |
| 5 | S9-1.2 | DPIA decision not linked | **fixed** | governance/retention-and-erasure.md |
| 7 | S9-2.2 | record of processing | **fixed** (purpose, basis, category, recipients, retention) | governance/retention-and-erasure.md |
| 8 | S9-2.3 | residency / transfer basis | **fixed** | governance/retention-and-erasure.md |
| 9 | S9-4.5 | consent / withdrawal | **fixed**: action-based consent, reverse action withdraws; no text version, with reason | governance/retention-and-erasure.md |
| 11 | S9-6.4 | retention + lineage per table | **fixed**: Retention and Lineage lines per table | dictionary.md (gen_docs.py) |
| 12 | S9-7.3 | backups vs erasure | **fixed** (recorded) + hand-over G4 | governance/retention-and-erasure.md, handover.md |
| 13, 14 | S9-7.5, 7.6 | portability, rectification, Art. 18 | **fixed** (recorded reasons: ST-D1, DBC-23/24, one owner) | governance/retention-and-erasure.md |
| 15 | S9-9.8 | parameterised SQL rule | **fixed**: control row + hand-over G1 | governance/control-map.md, handover.md |
| 16–18 | S9-10.3, 10.4, 10.5 | failed-rule path, first-load profile, scorecard | **fixed** | governance/quality-rules.md, handover.md G6 |
| 19 | S9-11.3 | request_id | **fixed**: single-user exclusion recorded | coverage/history-and-audit.md |
| 20 | S9-11.4 | audit integrity limits | **fixed**: limits and SHA-256 boundary recorded | governance/control-map.md |
| 22 | S9-13.5 | GDPR rows, SoA | **fixed** | governance/control-map.md |
| 24 | S9-13.8 | stale "73 tests" | **fixed** | governance/quality-rules.md |
| 6, 10, 21, 23, 25 | S9-1.3, 5.1, 13.2, 13.6, 13.11 | Physical gate, pass-1 walkthrough, S9 sign-off, second reviewer, gate | **waiting for the developer** (sign-offs, CR-002) and for OpenCode's report | locks/, physical/P7 §4 |

Locked files changed by these fixes are recorded as change request CR-002 (`design/db/locks/`).
