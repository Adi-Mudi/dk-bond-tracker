# DK Bond Tracker — Conceptual Data Model (CDM) v0.2.3

- Date: 2026-12-10 · Status: AUDITED (L6 dual audit with the logical model; v0.2.3 = text clean-up from the audit, no entity or relationship change)
- Diagram: `design/db/erd/conceptual_erd.json` (live in DrawDB MCP; `check_levels.py conceptual --glossary` = 0 errors)
- Glossary: `design/db/conceptual/glossary.json` (every box name is a defined business term)
- v0.2.0 upgrade: business entities only (system entities moved to Logical, §8); Bond Position supertype with Watchlist Entry + Holding subtypes; two-way relationship verbs; business names with spaces; glossary added.
- Standard: DAMA-DMBOK2 ch. 5 · Elmasri & Navathe database design life cycle (Requirements → **Conceptual** → Logical → Physical → Implementation → Test → Operate)
- Scope: single-owner local Android app. One install = one user. No tenants, no sharing.

The diagram carries one identity line and the link lines per box (project checker rule). This document carries the full
conceptual content: business attributes, states, rules and flows. Types, keys, sizes and constraints come in Logical.

---

## 1. Data requirements (what the business says)

| ID | Requirement |
|---|---|
| DR-01 | The user enters an ISIN on the Watchlist. The app fetches the bond's details from the 11 configured websites. |
| DR-02 | The fetched details are merged into one trusted view of the bond and shown before saving. |
| DR-03 | Save stores the bond on the Watchlist with its broker. A goal may be attached now or later; it is optional. |
| DR-04 | A Watchlist entry is deleted only by the human (guarded Remove). Automatic expiry with human approval is coming soon. |
| DR-05 | Every midnight the raw scraped data (one day, full fixed field set) is cleared. No automatic re-fetch and no automatic watchlist deletion in MVP (fetch is manual; deletion only by the human). |
| DR-06 | The user enters purchase details (quantity, date, price, broker ref). This moves the bond to the Portfolio. |
| DR-07 | A Portfolio holding can never be deleted. It ends only by maturity or early exit, and stays on record. |
| DR-08 | Entered data is never edited. A field left empty may be filled once (e.g. goal), then it locks. |
| DR-09 | Payouts are credited monthly. Each holding has one payment record per month. |
| DR-10 | Lists can be filtered and sorted (state, status, goal, broker, maturity, rating, payout). |
| DR-11 | Changes in fetched values (e.g. rating) are recorded and raise alerts. |
| DR-12 | App settings, update checks and feedback messages are kept on the device. |

## 2. Subject areas

| Area | Entities | Who writes |
|---|---|---|
| A · Bond reference | Data Source, Bond Instrument, Instrument Change | The fetcher only (never the user) |
| B · Investor positions | Bond Position (Watchlist Entry, Holding), Goal, Monthly Payment, Change Log | The user, through the app rules |
| C · Notifications | Alert | The app |

Many-to-many kept as a note: Bond Instrument *is supplied by* Data Source / Data Source *supplies* Bond Instrument
(resolved in Logical as Source Snapshot).

## 3. Entity catalogue

Data category per DAMA: **reference** · **master** · **transaction** · **history** · **foundation** (app state).

### A · Bond reference

#### 3.1 Data Source — reference
- Purpose: one of the 11 websites the bond details are fetched from.
- Identity: one per website.
- Business attributes: source name, website address, priority rank (who wins when sources disagree), fields it supplies, active flag.
- States: active / disabled.

#### 3.1a Issuer Company — reference
- Purpose: the company that issued a bond; anchor of the one-active-ISIN rule (BR2) and the company limit (BR9).
- Identity: one per NSDL issuer code (ISIN characters 4-7, e.g. 601U in INE601U07238).
- Business attributes: issuer code, company name (may be empty until the first fetch; a failed fetch never blocks Save — AF-02).
- Retention: permanent.

#### 3.2 Bond Instrument — reference (master data of the instrument)
- Purpose: the merged, trusted facts for one ISIN, shared by every Watchlist entry and Holding of that ISIN.
- Identity: one per ISIN.
- Business attributes: ISIN, issuer company, bond name, series, exchange, issuer type, secured flag, face value, coupon percent,
  payout cycle, credit rating, rating agency, start date, maturity date, tenure months, listing status,
  liquidity grade, field sources (which website gave each value), last refreshed at.
- States: listing status {listed, unlisted, unknown}; liquidity grade {liquid, active, thin, no trades}.
- Rule: read-only for the user; only fetch merges change it (Fetch Run, Logical).
- Retention: PERMANENT. Never deleted, never cleared at midnight; the refresh updates it in place and each changed value is kept as an Instrument Change.

#### 3.3 Instrument Change — history
- Purpose: one value of a Bond Instrument that changed at a refresh.
- Identity: one per changed value.
- Business attributes: ISIN, changed field, old value, new value, changed at, source that reported it.
- States: none (append-only).
- Use: rating up/down, maturity or coupon correction → Alert.

### B · Investor positions

#### 3.4 Bond Position — master (supertype)
- Purpose: the user's interest in one ISIN at one broker, from the day it is saved until it is closed or matures.
- Identity: one per save (a new position each time an ISIN is saved; at most one active per company, BR2).
- Business attributes (shared by both subtypes): ISIN, broker (free text, WL-C13), offered yield at that broker, amount considered, goal (optional, fill-once), saved on, source note.
- Subtypes: Watchlist Entry (considering phase) and Holding (owned phase). Complete — every position starts as a Watchlist Entry;
  sequential — Move adds the Holding and closes the Watchlist Entry as moved. One active ISIN per Issuer Company (BR2). Business attributes include the broker and the offered (expected) yield, which belong to the position, not the bond.

#### 3.5 Watchlist Entry — subtype of Bond Position
- Purpose: the considering phase of a Bond Position.
- Identity: one per position while considered.
- Business attributes: closed on, close reason (moved).
- States: watching → moved | deleted by the human (final). No automatic expiry in MVP.
- Rules: only the human removes it (guarded: type full ISIN + hold 2 s, WL-F1..F4); Move closes it as moved.

#### 3.6 Holding — subtype of Bond Position
- Purpose: a purchased bond in the Portfolio.
- Identity: one per purchase.
- Business attributes: broker reference, purchase date, quantity, purchase amount (invested), credit day,
  interest payout mode, moved on, exit date, exit reason (ISIN, broker and goal come from Bond Position).
- States: holding status {on-going, maturing, matured, settled, danger, delayed}.
- Rules: created only by Move; never deleted; entered purchase details never edited; empty fields fill once.

#### 3.7 Goal — master
- Purpose: a savings target the user tracks bonds against.
- Identity: one per name + date window.
- Business attributes: goal name, monthly amount, start date, end date, note.
- States: active → achieved | archived. Health {behind, on track, safe, achieved} is derived, not stored.
- Derived at read time (not stored): total months, target amount, saved amount, completed months, missed months, pace text.

#### 3.8 Monthly Payment — transaction
- Purpose: the payout of one holding for one month.
- Identity: one per holding + month.
- Business attributes: month, cycle number, payment type {interest after TDS, gross interest, interest + principal, principal only,
  maturity redemption, early exit}, scheduled gross, expected net, interest part, principal part, TDS, credited amount,
  credit date, remarks, exit proceeds (early exit only).
- States: due → scheduled → paid → settled.
- Rules: generated as expected when the holding is created (assumption ⓒ); the user confirms the credit; an exit payout
  replaces the regular row for that month.

#### 3.9 Change Log — history
- Purpose: audit trail of every user or job action on a Bond Position.
- Identity: one per user action.
- Business attributes: action {saved, removed, moved, field filled, payment confirmed},
  changed field, old value, new value, changed at, by {user, midnight job}.
- States: none (append-only, never edited). Its rows are deleted only together with their Bond Position when the human Removes a watching-only entry — Remove leaves no trace (DBC-22).

### C · Notifications

#### 3.10 Alert — transaction
- Purpose: one notification shown to the user.
- Identity: one per raised event.
- Business attributes: payout month (for payment reminders), alert type {rating change, payment due, payment delayed, maturity near, fetch failed}, severity {Danger, Mismatch, Reminder} (contract AlertSeverity),
  direction (up/down for rating), title, message, ISIN (optional), raised at, read, dismissed at.
- States: unread → read → dismissed.

## 4. Relationships

Verbs read both ways: child *verb* parent / parent *verb* child.

| # | Child | Verb (child → parent / parent → child) | Parent | Cardinality | Child must have parent? |
|---|---|---|---|---|---|
| R1 | Instrument Change | changes / is changed by | Bond Instrument | many : 1 | Yes |
| R2 | Instrument Change | is reported by / reports | Data Source | many : 1 | Yes |
| R3 | Bond Position | tracks / is tracked as | Bond Instrument | many : 1 | Yes |
| R4 | Bond Position | is assigned to / groups | Goal | many : 1 | No (goal optional, fill-once) |
| R5 | Watchlist Entry | is a kind of / is specialised as | Bond Position | 1 : 1 | Yes (subtype) |
| R6 | Holding | is a kind of / is specialised as | Bond Position | 1 : 1 | Yes (subtype) |
| R7 | Monthly Payment | is paid on / receives | Holding | many : 1 | Yes |
| R8 | Change Log | records change of / is recorded by | Bond Position | many : 1 | Yes |
| R9 | Alert | warns about / is warned by | Bond Instrument | many : 1 | No (fetch alerts name no bond) |
| R10 | Alert | reminds about / triggers | Holding | many : 1 | No (works before the month's payment row exists; payout month is an Alert attribute) |
| M:N | Bond Instrument | is supplied by / supplies | Data Source | many : many | note only; Logical resolves as Source Snapshot |

## 5. Business rules

| ID | Rule |
|---|---|
| BR1 | New ISIN → fetch across all 11 Data Sources → merged Bond Instrument → shown → Save creates Bond Position + Watchlist Entry. |
| BR2 | One active ISIN per Issuer Company: while a company has an active Bond Position (watching or holding), any other ISIN of that company is blocked at Watchlist entry with an error. Re-buy of the same ISIN is on hold (coming soon). |
| BR3 | Watchlist Entry is deleted ONLY by the human via the guarded Remove (WL-F1..F4). No automatic deletion in MVP; approval-based expiry is coming soon (DBC-H2). |
| BR4 | Move is one-way: purchase details create a Holding; the Watchlist Entry closes as moved. No path back. |
| BR5 | Holding is permanent: no delete anywhere. It ends by maturity redemption or early exit payment; the row stays. |
| BR6 | Fill-once: entered values never change; an empty field may be filled one time, then locks. Each fill writes a Change Log row. |
| BR7 | One Monthly Payment per holding per month; exit payout replaces that month's regular row. |
| BR8 | Fetched values are read-only to the user; every change is an Instrument Change; rating changes raise an Alert. |
| BR9 (company limit) | Invested amount per Issuer Company <= default limit (App Settings, ₹1,00,000) + fixed ₹5,000 buffer. Above it Move is blocked until the user acknowledges an override for that company only; stored on its Bond Position, logged, never carried over. No monthly limit. |
| BR10 (money) | Whole paise; typed amounts exact; calculated amounts rounded once (half-up, paisa); totals = sum of stored rows; display ₹ with 2 decimals. |
| BR11 | When sources disagree, the higher-priority Data Source wins; the winning source is recorded per field. |
| BR12 (fetch) | Fetching is fully manual (ISIN entry or refresh icon). Midnight only clears raw scraped data (no Watchlist expiry in MVP — DBC-11). Auto-fetch is coming soon. |
| BR13 | Each midnight job runs once per date; missed nights catch up on next app open. |
| BR14 | (Coming soon with DBC-H2) expiry days apply to new saves only. |

## 6. Lifecycles

- **Watchlist Entry:** watching → moved (Move) · watching → deleted (human Remove only). No automatic expiry in MVP.
- **Holding:** on-going → maturing → matured → settled; side states danger / delayed (from payments or alerts). No delete.
- **Monthly Payment:** due → scheduled → paid → settled.
- **Fetch Run (Logical):** running → succeeded | partly succeeded | failed.
- **Job Run (Logical):** running → done | failed (one per job type and date).
- **Alert:** unread → read → dismissed.
- **Goal:** active → achieved | archived.

## 7. Key flows

1. **Add to Watchlist:** enter ISIN → fetch from 11 Data Sources → Bond Instrument created/updated → user picks broker (+ optional goal) → Save → Bond Position + Watchlist Entry (watching) + Change Log (saved).
2. **Move to Portfolio:** purchase details → Holding added to the Bond Position → Watchlist Entry = moved → Monthly Payment schedule generated → Change Log (moved).
3. **Fill an empty field:** allowed only when empty → value saved → locks → Change Log (field filled).
4. **Midnight:** Job Run (raw data clear) deletes the Source Snapshots older than today. The small Fetch Run log is kept, so the last-synced time and the failure state survive (DBC-14). Nothing else changes.
5. **Monthly payout:** payment due → user confirms credit → paid → settled; delays raise Alerts.

## 7a. Design decisions (v0.2.1)

- **Bond Instrument is permanent**; only raw per-source scraped data is cleared at midnight.
- **Payment reminders link to Holding**, not Monthly Payment, so they work before that month's payment row exists and also cover maturity-near reminders; the payout month is an Alert attribute.
- **Broker is an attribute of Bond Position**, not an entity: it is free text in MVP (WL-C13) with no facts of its own. Promote to a Broker entity when v1.1 suggestion chips or multi-broker compare need a managed list.

## 8. Deferred to Logical (not in this stage)

System entities (how the app runs, not business concepts) — designed in Logical:
Fetch Run (one fetch attempt), Job Run (one midnight job per date), Source Snapshot (one source + ISIN + run; resolves the M:N),
Settings (single row: expiry days (coming soon, unused in MVP), auto fetch, locks, alert switches, backup), Feedback Outbox, Update Check.

Also deferred: Data types and sizes · primary/foreign keys · unique and check constraints · indexes for filtering/sorting (DR-10) ·
money as integer paise (contract `shared-conventions.json`) · ID style · audit timestamps · derived Goal values as views ·
storage of snapshot values (structured vs document) · engine (SQLite) specifics.

## 9. Assumptions (all resolved at the L0 gate — see design/db/logical/L0_entry_gate.md)

| ID | Assumption | If wrong |
|---|---|---|
| ⓐ | RESOLVED: one purchase per position; re-buy of the same ISIN is on hold (DBC-10, DBC-H1). | — |
| ⓑ | RESOLVED: no automatic expiry in MVP; deletion only by the human (DBC-11); approval-based expiry is coming soon (DBC-H2). | — |
| ⓒ | RESOLVED: schedule rows are generated at Move; the user records each credit once (DBC-16, DBC-25). | — |
| ⓓ | CONFIRMED 2026-12-09: raw scraped data is cleared at midnight; Bond Instrument is permanent; history lives in Instrument Change. | — |

## 10. Traceability to the signed contract (`contracts/schemas/`)

| Contract schema | Conceptual entity |
|---|---|
| bond.json (watchState = watching) | Bond Position + Watchlist Entry (+ Bond Instrument facts) |
| bond.json (watchState = holding) | Bond Position + Holding (+ Bond Instrument facts) |
| bond-master.json | Bond Instrument (`source`, `fetchedAt` → Source Snapshot in Logical) |
| payment.json | Monthly Payment |
| goal.json | Goal (derived fields not stored) |
| alert.json | Alert |
| prefs.json | Settings (Logical) |
| sync-result.json | Fetch Run / Job Run (Logical) |
| about.json | Update Check (Logical) |

Note: the contract exposes Watchlist and Portfolio as one `bond` resource with `watchState`. The Bond Position supertype is
exactly that resource; its two subtypes carry the phase-specific facts. The signed contract does not change.

## 11. Change record

- v0.2.3 (2026-12-10): text clean-up after the L6 dual audit. Fixed:
  - Change Log removal now matches DBC-22;
  - the BR2 wording;
  - BR numbering (the midnight-job rule is BR13 and the expiry rule is BR14);
  - attribute placement (issuer type and expected yield);
  - severity casing;
  - the resolved assumptions ⓐ–ⓒ.

  No entity, relationship or ERD change.

- v0.2.4 (2026-12-10): one text fix found at P7. Flow 4 now says midnight deletes only the Source Snapshots and keeps the Fetch Runs, matching DBC-14 and L4 B12. No entity, relationship or ERD change.
- v0.2.5 (2026-12-10): one text fix found at checklist batch 2. The Job Run lifecycle is running → done | failed, matching the physical CHECK; 'pending' was never a stored state. No entity, relationship or ERD change.
