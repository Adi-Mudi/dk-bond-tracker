# Retention and erasure — bonds.db

| Data class | Kept | Basis (law / rule) | Erasure method |
|---|---|---|---|
| Raw snapshots (`source_snapshot`) | 1 day; cleared at midnight; until the midnight job exists after each Fetch and at each start | DBC-14 (product rule); no legal minimum (IN-08 ROPA) | DELETE + secure_delete + WAL checkpoint |
| Fetch / job log | permanent (small) | DBC-14 (last-synced state) | with the file |
| Data websites (`data_source`) | permanent | DBC-15 | with the file |
| Bond in the Portfolio: facts, company, ratings, history (`bond_instrument`, `issuer_company`, `instrument_rating`, `instrument_change`) | for good | DBC-32 (core rule "Only What the Owner Keeps") | with the file |
| Bond on the Watchlist: the same | until its last entry is removed | DBC-32 | in the transaction of Remove: every row of the bond, its company with its last bond; then the WAL checkpoint (DBC-43) |
| Bond only looked up: the same | 24 hours after its last Fetch, then at the next Fetch or start | DBC-32 | the same delete; secure_delete + WAL checkpoint |
| Watchlist positions | until the owner removes them | DBC-11, DBC-22 | Remove: no trace (DBC-22/43) |
| Holdings, payments, their change log | permanent | DBC-23 (owner ruling); the owner's own tax records | with the file |
| Alerts | `notification_retention_days` (1–365) or never; an alert about a bond goes with the bond | DBC-36, DBC-32, settings | midnight purge; with the bond. "Please add it by hand" names an old bond that never came in and stays until the owner's retention ends |
| Feedback | until sent; the owner's own words can name a bond, and a row that could not be sent stays | product rule | DELETE after send |
| Settings | permanent (1 row) | — | with the file |
| Whole database | while the app is installed | — | uninstall / clear data; device reset = cryptographic erase (file-based encryption) |
| Safety copy before an update of the database (`bonds.before-vN.db`, with `bonds.before-vN.since`) | 30 days, then deleted at the next start when the present database is healthy; until then it can hold bonds that were removed later | DBC-49 (Developer 2026-12-26) | the file is deleted; its bytes are protected by the encryption of the phone (DBC-42) |
| File of the old app (`legacy-bonds.db`) | while the app is installed; it holds all old rows, not only those that could not be brought over | the owner's data of the old app (FEAT-236); an end is an open question for the Developer | with the app: uninstall / clear data |
| Drive backup | until the owner deletes it | owner-controlled | owner deletes the file; encrypted → deleting the key = cryptographic erase |

- Legal minimums: **none** (IN-08 ROPA 2026-12-06). Law: DPDP Act 2023 personal-use exemption; GDPR Art. 5(1)(e) storage limitation applied as practice.
- Restore guard: after erasure, an older backup is never restored automatically (IN-08 erasure_map).

## Privacy decisions and record of processing (checklist batch 7, 2026-12-10)

**DPIA trigger decision (S9-1.2):** not required — signed by the Developer in `inputs/inputs_baseline.md` §9 and §20 (no special-category data, no monitoring or profiling, one user, on-device processing, nothing sent to the developer except feedback the owner chooses to send).

**Record of processing (S9-2.2, GDPR Art. 30 practice):**

| Table · data | Purpose | Basis | Data category | Recipients | Retention |
|---|---|---|---|---|---|
| `app_settings.email_address` | send the owner's own alerts by email | consent, by entering it | contact (personal) | the owner's mail provider, only when email alerts are on | until the owner clears it or uninstalls |
| `feedback_outbox.message_body`, `route` | support request | consent, by pressing Send | free text the owner writes (may identify the owner) | the developer's support channel the owner picks (`email` or `github`) | deleted from the database after a successful send |
| none yet · report of a failed Fetch (later, FEAT-241: only on a tap, content shown first, no amounts and no holdings (proposal, to be discussed)) | find out which bond website failed and why | consent, by submitting it | ISIN, time, app version, name and error of each website | to be decided with FEAT-241 (issue 534) | to be decided with FEAT-241 |
| all other tables | personal finance tracking | the owner's own use | own financial records (internal) · public market data | none | see the table above |
| encrypted Drive backup | recovery | consent (Google sign-in) | the whole file, encrypted on the phone | the owner's own Google Drive (stores ciphertext only) | until the owner deletes it |

**Residency and cross-border transfer (S9-2.3):** the database lives only on the owner's phone in India. The backup goes to the owner's own Google Drive in that Google account's region, encrypted on the phone before upload (DBC-44), so its content is not readable abroad; the owner starts it with Google sign-in. Feedback goes to the developer's support only when the owner sends it. No other transfer. Because the processing is personal/domestic (DPDP s. 3(c)(i)), no transfer mechanism (GDPR Art. 44–49) is needed; the encrypted-upload rule is kept as good practice.

**Consent and withdrawal (S9-4.5):** consent is given by an action and withdrawn by the reverse action, and the current choice is the stored value: email — enter the address / clear it or switch email alerts off (`email_address`, `is_email_alert_on`); Drive backup — connect / disconnect (`is_drive_connected`); feedback — press Send (nothing is kept after sending). The time of the last change is `app_settings.updated_at`. No consent text version or history is stored: there is one owner, no third party to prove consent to, and the screens show the purpose next to each control.

**Processors (S9-13.4):** no processor acts for the developer — there is no server. The services the owner chooses act for the owner: Google Drive (ciphertext backup), the owner's mail provider (email alerts), and the email or GitHub channel the owner picks for feedback. No Art. 28 processor contract is needed under the personal-use exemption; this list is reviewed when a new outbound channel is added (later, FEAT-241: only on a tap, content shown first, no amounts and no holdings (proposal, to be discussed)).

**Breach response (S9-13.3):** scope = the database file on the phone, the WAL file, and the encrypted Drive backup. A lost or stolen phone is covered by Android file-based encryption + the app lock (DBC-42); a leaked backup is ciphertext. The owner is the only data subject and the controller, so there is no authority or third-party notice (GDPR Art. 33/34 and DPDP do not apply to personal use). If the developer learns of a defect that could expose data, the Developer decides within 72 hours to ship a fix and an in-app notice (`operations/runbooks.md`).

**Rights not offered, with reason:** portability — no export in MVP (ST-D1, owner ruling; the backup is the only copy-out; future scope if the owner asks) (S9-7.5); rectification of recorded holdings and payments — fill-once by design (DBC-24, DBC-23), a wrong watchlist entry is removed and re-entered; Art. 18 restriction — N/A, one owner controls all processing (S9-7.6).

**Backups and erasure (S9-7.3):** a Drive backup made before a Remove still holds the removed rows. It has no automatic expiry because it is the owner's own file; restore is never automatic, and the backup feature shows the backup date before a restore so the owner knows older data comes back. Recorded for the backup feature (`handover.md` G4).
