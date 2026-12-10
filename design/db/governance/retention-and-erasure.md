# Retention and erasure — bonds.db

| Data class | Kept | Basis (law / rule) | Erasure method |
|---|---|---|---|
| Raw snapshots (`source_snapshot`) | 1 day; cleared at midnight | DBC-14 (product rule); no legal minimum (IN-08 ROPA) | DELETE + secure_delete + WAL checkpoint |
| Fetch / job log | permanent (small) | DBC-14 (last-synced state) | with the file |
| Bond reference (`issuer_company`, `bond_instrument`, `instrument_change`, `data_source`) | permanent | DBC-15, DBC-32 | with the file |
| Watchlist positions | until the owner removes them | DBC-11, DBC-22 | Remove: no trace (DBC-22/43) |
| Holdings, payments, their change log | permanent | DBC-23 (owner ruling); the owner's own tax records | with the file |
| Alerts | `notification_retention_days` (1–365) or never | DBC-36, settings | midnight purge |
| Feedback | until sent | product rule | DELETE after send |
| Settings | permanent (1 row) | — | with the file |
| Whole database | while the app is installed | — | uninstall / clear data; device reset = cryptographic erase (file-based encryption) |
| Drive backup | until the owner deletes it | owner-controlled | owner deletes the file; encrypted → deleting the key = cryptographic erase |

- Legal minimums: **none** (IN-08 ROPA 2026-12-06). Law: DPDP Act 2023 personal-use exemption; GDPR Art. 5(1)(e) storage limitation applied as practice.
- Restore guard: after erasure, an older backup is never restored automatically (IN-08 erasure_map).
