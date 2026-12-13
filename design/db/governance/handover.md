# Hand-over list — decided in Governance & Security, built or proved later (checklist S9-13.10)

Items dropped without a target: 0.

| # | Item decided here | Target subtab / lane | Proof expected | Status |
|---|---|---|---|---|
| G1 | Parameterised SQL only; sort/filter names from an allow-list | Back End (repository layer) | code review + engine test with a hostile sort value | open — backend lane |
| G2 | Android `allowBackup` off / backup rules exclude `bonds.db` (only the encrypted Drive backup leaves the phone) | Back End (Android manifest) + Verification | manifest check at build step 8 | open — backend lane |
| G3 | Backup-key recovery on a new phone (inputs §17 O2) | Back End (backup feature) | feature design + restore test | open — backend lane |
| G4 | Restore shows the backup date and never restores automatically; removed rows in an older backup are explained to the owner | Operations & Resilience + Back End | restore runbook; UI test | open — backup feature |
| G5 | Role access (owner via app, engine jobs, install) enforced by the engine as the only file user | Back End | `coverage/handover.md` H6 | open — backend lane |
| G6 | First real-data quality profile = baseline | Verification (build step 8) | profile report saved with the release | open by phase |
| G7 | 72-hour defect decision and in-app notice | Operations & Resilience | `operations/runbooks.md` entry | recorded (batch 8) |
| G8 | Feedback leaves the database only when sent, then the row is deleted | Back End (outbox) | engine test (`coverage/handover.md` H3) | open — backend lane |
