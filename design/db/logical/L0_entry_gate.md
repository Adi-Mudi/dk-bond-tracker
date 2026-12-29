# L0 — Logical Design Entry Gate (db-claude lane)

- Date: 2026-12-09 · Status: **CLOSED — all rulings recorded 2026-12-09** (P1 settled 2026-12-10: audited together at L6)
- Input baseline: conceptual model v0.2.1 (`design/db/erd/conceptual_erd.json`, tag `v0.2.1-db-claude-draft`)
- Purpose: close every open conceptual question and fix the cross-cutting conventions **before** L1 (Outline) starts,
  so logical work never builds on an assumption. Method: Connolly & Begg Step 2 entry · DAMA-DMBOK2 ch. 5.
- Evidence sources: `docs/planning/watchlist_psrs_20261126.json`, `portfolio_psrs_20261129.json`,
  `contracts/shared-conventions.json`, `contracts/schemas/prefs.json` (signed contract v0.2.9).

## 1. Open conceptual decisions

| # | Question | Evidence | Recommendation |
|---|---|---|---|
| D1 (BR2) | One active position per ISIN, or per ISIN + broker? | WL-C4 (MVP): "A duplicate active ISIN SHALL be blocked with guidance naming the existing broker." Multi-broker compare card is **post-MVP (v1.1)**. | **MVP: one active Bond Position per ISIN.** Keep broker as a column so v1.1 only widens the rule to ISIN + broker — no restructure. |
| D2 (ⓐ) | Can the same ISIN be bought again (top-up / second purchase)? | No top-up or second-purchase requirement exists. With D1, a held ISIN stays active, so a second position is blocked. | **No re-buy in MVP. One Holding per Bond Position.** Re-buy after a position is fully settled = a new Bond Position (allowed, because the old one is no longer active). |
| D3 (ⓑ) | Can a watchlist item be pinned so it never expires? | No pin requirement. Contract `watchlistAutoDeleteDays`: integer 0–90, default 3, **0 disables**, holdings never auto-deleted. | **No per-item pin.** Expiry is one global setting (0–90 days, default 3; 0 = never). "expires on" is fixed at save (BR10). |
| D4 (ⓒ) | Are monthly payments generated automatically? | Portfolio PSRS: mini-ledger "scheduled-first"; Payment Edit sheet shows "Cycle #N · Scheduled Gross (Expected Net)". | **Yes.** The schedule is generated at Move (one row per payout cycle); the user records the actual credit on the scheduled row (fill-once). |
| D5 | Raw scraped data retention | Developer ruling 2026-12-09. | **Confirmed:** Bond Instrument permanent; raw per-source data cleared at midnight after merge. Changed 2026-12-26 (DBC-32, CR-041): a bond stays only while it is on the Watchlist or in the Portfolio. |

## 2. Cross-cutting conventions (fixed by the signed contract — confirm, not decide)

| # | Convention | Source | Logical rule |
|---|---|---|---|
| C1 | Money | `shared-conventions.json#/$defs/Money` — integer minor units, never float | Every amount = whole number of **paise** (`*_minor`), currency INR. |
| C2 | Identifiers | Contract exposes `id`, `bondId`, `goalId` as strings; API never exposes storage keys | Opaque text IDs, time-sortable (ULID). ISIN is the natural key of Bond Instrument. |
| C3 | Dates / times | `DateUtc`, `DateTimeUtc` | Dates `YYYY-MM-DD`; payout month `YYYY-MM`; timestamps RFC 3339 UTC. |
| C4 | ISIN | `$defs/Isin` — 12 chars, `^[A-Z]{2}[A-Z0-9]{9}\d$`, normalised to uppercase | Same pattern as a domain rule. |
| C5 | Value lists | Contract enums (`WatchState`, `BondStatus`, `PayoutType`, `PayoutCycle`, `GoalStatus`, `AlertSeverity`, …) | Logical domains reuse the contract enum values exactly. |
| C6 | Engine target | Single-file local store on Android (Python engine, HTTP loopback) | Logical stays engine-neutral; SQLite specifics wait for Physical. |
| C7 | Naming | Project convention | Tables and columns `snake_case`; booleans `is_` / `has_`. |

## 3. Process decision

| # | Question | Options | Recommendation |
|---|---|---|---|
| P1 | When does the conceptual model get its dual audit (AGY + OpenCode, Q11)? | (a) now, in parallel with L1 · (b) together with logical at L6 | **(a) now** — findings on the conceptual base are cheaper to fix before L1–L5 build on it. |

## 3a. Developer answers (2026-12-09) and resulting rulings

| # | Developer answer | Ruling (as understood — confirm items marked ❓) |
|---|---|---|
| D1 | Single company: only one ISIN active at a time; when that ISIN completes, another ISIN of the company may become active. | **BR2 changes: one active ISIN per issuer company** (not per ISIN + broker). ❓ Does a *watchlist* item count as "active", or only holdings? |
| D2 | Same ISIN can be bought again. NEW: monthly investment limit setting — e.g. limit 50,000 → max 55,000; limit 1,00,000 → max 1,05,000 (fixed +5,000 buffer). | **Re-buy (top-up) allowed: one Bond Position, many purchases.** NEW requirement REQ-NEW-01 "monthly investment limit + ₹5,000 buffer" — needs requirement doc + front-end design. ❓ Limit counts purchases per calendar month? |
| D3 | Expiry: show a pop-up asking the user to reset (restart the countdown) or keep — needs requirement + front-end design; mark **coming soon**. | **MVP: no pin; expiry as per setting (0–90, default 3).** NEW coming-soon requirement REQ-NEW-02 "expiry pop-up: reset or keep". |
| D4 | Scheduled rows show; the user either accepts the suggested amount or enters the amount actually received in the bank (already in front-end design). | **Confirmed:** schedule generated with a suggested (expected) amount; the user records actual = suggestion or bank amount, once. |
| D5 | Raw scraped data cleared every midnight; no alert. Fetch happens when the user enters an ISIN or taps the dedicated refresh icon. | **Confirmed clear at midnight, no alert for it.** ❓ Is there still an automatic midnight re-fetch of tracked bonds, or only on-demand fetch? (Rating-change alerts depend on this.) |
| C1 | Amounts shown as 0.00. | Store whole paise; show rupees with 2 decimals (₹50,000.00 = 5000000 paise). |
| C3 | App shows date first, month second, year last. | **Store `YYYY-MM-DD`, display `DD-MM-YYYY`.** Storage format sorts and compares correctly; the app formats it for display. |


## 3b. Developer answers — round 2 (2026-12-09)

| # | Ruling | Evidence |
|---|---|---|
| D1 | **CONFIRMED: one active ISIN per issuer company.** Once a company has an active ISIN, entering any other ISIN of that company into the Watchlist is blocked with an error (not only the Move). | `isin_autofetch_psrs_20261112`: "fetch returns a company that already has an active position → save returns the standard duplicate error". |
| D2 | **ON HOLD (coming soon): re-buy of the same ISIN.** MVP = one purchase per Bond Position. Reason: heavy calculation logic. | Developer ruling. |
| D2b | **MVP NEW: per-company investment cap.** Invested amount for a company's active ISIN may not exceed the user's limit + ₹5,000 buffer (e.g. limit 1,00,000 → max 1,05,000). Limit is a user setting chosen from the user's investing capacity; may be raised in future. Needs requirement entry + front-end design (Settings field, Move-form error). See §3c. | Developer ruling. |
| D3 | **CONFIRMED:** expiry pop-up (reset or keep) = coming soon; MVP expiry per setting. | — |
| D5 | **CONFIRMED: fetch is fully manual** (ISIN entry or refresh icon). No automatic or midnight re-fetch. Midnight only clears raw scraped data and expires Watchlist entries. Older 12-hour auto-fetch PSRS (2026-11-16) is superseded. | Contract `prefs.autoFetchComingSoon = true`, `autoFetch` always false (ST-D2). |
| C3 | **CONFIRMED:** store `YYYY-MM-DD`, display `DD-MM-YYYY`. | — |
| C5 | **CONFIRMED:** value lists follow the signed contract + glossary exactly (front end, back end, database in sync). | — |
| C1, C6, C7 | Recommendations given to developer 2026-12-09 — awaiting confirmation. | — |

### On-hold / coming-soon register (not in MVP schema)
- H1 Re-buy (top-up) of the same ISIN — many purchases per Bond Position.
- H2 Expiry pop-up: reset countdown or keep.
- H3 Automatic fetch (ST-D2).
- H4 Multi-broker compare (v1.1).

## 3c. Developer answers — round 3 (2026-12-09): company concentration limit (D2b)

Purpose: personal safety guard against putting too much money into one company. No monthly total limit — any amount per month is fine.

| Rule | Ruling — **CONFIRMED by developer 2026-12-09** (default limit ₹1,00,000 + ₹5,000 buffer) |
|---|---|
| L-1 | **Settings: default per-company limit** (example ₹1,00,000), editable by the user. |
| L-2 | **Fixed buffer ₹5,000** on top of the limit, for broker charges. Hard maximum per company = limit + ₹5,000. |
| L-3 | At Move, if the invested amount for the company exceeds limit + ₹5,000 → **blocked with an error the user must acknowledge**. |
| L-4 | The user may raise the limit **for that one company only** (explicit, acknowledged override). The override is stored with that company's Bond Position and logged in the Change Log. |
| L-5 | An override **never carries over**: the next company is checked against the default again (protects against "set and forget"). Example: default 1,00,000; company A overridden to 2,00,000; company B at 1,50,000 → blocked until the user overrides again for B. |
| L-6 | No monthly / portfolio-wide total limit in MVP. |

## 3d. Money handling rule (C1 — developer example ₹100.09, 2026-12-09)

| Rule | Behaviour | Example |
|---|---|---|
| M-1 | Store every amount as a whole number of paise — exact, no decimals inside the database. | ₹100.09 → `10009` |
| M-2 | Amounts the user types (bank credit, invested amount) are stored **exactly as typed**; input accepts at most 2 decimals. | `100.09` ✓ · `100.095` ✗ (error) |
| M-3 | Amounts the app calculates (suggested interest) are rounded **once, to the paisa, half-up**, then stored. | 125.41666… → `12542` (₹125.42) |
| M-4 | Totals are the **sum of the stored row values** — never recalculated from unrounded numbers — so a total always equals the rows on screen. | 10009 + 20005 = `30014` → ₹300.14 |
| M-5 | Display: always ₹ with 2 decimals and Indian grouping; the front end only formats, never rounds. | `10500000` → ₹1,05,000.00 |
| M-6 | Suggested and actual are kept as two values; the actual (bank) amount drives every total once entered. | suggested ₹125.42, actual ₹125.40 |

## 3e. Closing rulings (2026-12-09)

- **M-1..M-6 CONFIRMED** — follow the industry standard (whole paise, exact input, round once, totals = sum of stored rows).
- **C6 — standard practice, no decision needed.** "Database engine" = the storage software (SQLite), not the Python backend engine. Layers: Flutter app (screens, formatting) → Python backend engine (rules and calculations: interest suggestion, company limit, expiry) → SQLite (storage). The logical model describes data in plain terms; SQLite-specific syntax is written in the Physical stage.
- **C7 — industry naming standard adopted:** lowercase `snake_case`; no spaces, quotes or SQL keywords; singular table names (match glossary and contract schema names: `bond`, `goal`, `payment`); primary key `id`; foreign key `<table>_id`; booleans `is_`/`has_`; suffixes `_at` (timestamp), `_on` (date), `_minor` (paise), `_e4` (percent × 10,000).

## 3f. Raw scraped data (developer ruling 2026-12-09)
- Each fetch stores the FULL raw result per website (company name, ISIN, coupon rate and every other fetched field) with a FIXED, constant field set — same columns for every source and every run (structured columns, not a free-form blob). Kept one day, cleared at midnight. Applied in L2 to `source_snapshot`.
- All rulings are tracked as requirements in `docs/planning/db_claude_core_rules_psrs_20261209.json` (DBC-01..24, DBC-H1..H4).

## 3g. Watchlist deletion (developer ruling 2026-12-09 — supersedes D3 expiry and DBC-22 'close and hide')
- Watchlist entries are deleted ONLY by the human, via the confirmed guarded Remove (WL-F1..F4: type full ISIN + hold 2 s). Remove really deletes the watching-only entry and its own rows.
- Automatic deletion needs human approval, otherwise the entry is kept. MVP builds nothing new: **no automatic deletion in MVP**; approval-based expiry = coming soon (DBC-H2).
- Superseded: WL-X7 (silent auto-delete sweep), ST-X5 (Settings auto-delete row). Contract field `prefs.watchlistAutoDeleteDays` unused in MVP — flagged for the contract owner.

## 4. Gate exit criteria

- [x] D1–D4 ruled by the developer (D5 already confirmed)
- [x] C1–C7 confirmed
- [x] P1 chosen — conceptual + logical audited together at L6 (2026-12-10)
- [x] Conceptual model updated to v0.2.2 if any ruling changes it (BR2 text, assumptions marked confirmed)

When all boxes are ticked, L1 (Outline) starts in this worktree.
