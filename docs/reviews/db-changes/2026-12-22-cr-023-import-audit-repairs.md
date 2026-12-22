# CR-023 — import of the old app's data: repairs from the FEAT-236 audit

**Date:** 2026-12-22 · **By:** Claude, for the Developer (PROVISIONAL) · **Found by:** AGY, audit S7A round 1 of FEAT-236 First start · **Lock:** `design/db/locks/08_operations-resilience_pass1_lock.md` (change request recorded with `gen_locks.py --change-request`)

No table, column, trigger, view or index changed. The schema is untouched.

| # | Change | Why |
|---|---|---|
| 1 | `design/db/operations/legacy-import.md` §2 step 6 and §3: every `alert_prefs` row whose key starts with `gmail_` is removed, with or without a value — six keys, `gmail_client_id` and `gmail_client_secret` included | the old app also stores the Google client id and client secret (`legacy/src/views/gmail_auth.py` lines 25–26, 54–55); the design named only four token keys, and the proof skipped keys with an empty value |
| 2 | `legacy-import.md` §4: a value that is there but cannot be read (date, amount, quantity) is unreadable, not missing; such a bond stays in `legacy-bonds.db` with an alert | the proof turned the date "31-02-2026" into "missing", so the bond went to the Watchlist as if the owner had left the date empty |
| 3 | `legacy-import.md` §2 steps 3–5: the old file is not written before the commit (the checkpoint of the old file moved after the commit); a failed count check deletes `bonds.new.db` | the old file must keep its exact bytes when the check fails (FEAT-236 AC-6) |
| 4 | `legacy-import.md` §4: the alert texts are those of FEAT-236 AC-4 and AC-5; the message names the ISIN or the goal name, never a row number | the proof wrote row numbers the owner cannot use |
| 5 | Audit round 2 (Kimi): an amount of 0 is a value; a value below 0 is unreadable; a row that a schema rule refuses names that rule in its alert (not always the company rule); a sixth stop point after the Google keys are removed | 0 was treated as missing, a negative amount got the wrong reason |
| 6 | `design/db/verification/legacy_import_proof.py`: the four repairs, three new cases (an unreadable purchase date, an amount of 0, an amount below 0), the sixth stop point and a failed count check that leaves the old file byte for byte and no `bonds.new.db` | proof of 1–4; run 2026-12-22: `legacy import proof: OK` |

**Open:** nothing. The spec `docs/specs/FEAT-236.md` 0.6.0 and its tests follow the same rules.
