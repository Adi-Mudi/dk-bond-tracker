# DK Bond Tracker — Conceptual Data Model (CDM) v0.2.7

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
| A · Bond reference | Data Source, Issuer Company, Bond Instrument, Instrument Change | The fetcher only (never the user); Issuer Company may be created by Save from the ISIN (DBC-39) |
| B · Investor positions | Bond Position (Watchlist Entry, Holding), Goal, Monthly Payment, Change Log | The user, through the app rules |
| C · Notifications | Alert | The app |

Many-to-many kept as a note: Bond Instrument *is supplied by* Data Source / Data Source *supplies* Bond Instrument
(resolved in Logical as Source Snapshot).

## 3. Entity catalogue

Data category per DAMA: **reference** · **master** · **transaction** · **history** · **foundation** (app state).

### A · Bond reference

#### 3.1 Data Source — reference
- Purpose: one of the 17 websites the bond details are fetched from.
- Identity: one per website.
- Business attributes: source name, website address, priority rank (who wins when sources disagree), fields it supplies, active flag.
- States: active / disabled.

#### 3.1a Issuer Company — reference
- Purpose: the company that issued a bond; anchor of the company rule (BR2) and the company limit (BR9).
- Identity: one per NSDL issuer code (ISIN characters 4-7, e.g. 601U in INE601U07238).
- Business attributes: issuer code, company name (may be empty until the first fetch; a failed fetch never blocks Save — AF-02).
- Retention: with its last bond (DBC-32, CR-041).

#### 3.2 Bond Instrument — reference (master data of the instrument)
- Purpose: the merged, trusted facts for one ISIN, shared by every Watchlist entry and Holding of that ISIN.
- Identity: one per ISIN.
- Business attributes: ISIN, issuer company, bond name, series, exchange, issuer type, secured flag, face value, coupon percent,
  payout cycle, credit rating, rating agency, start date, maturity date, tenure months, listing status,
  liquidity grade, field sources (which website gave each value), last refreshed at.
- States: listing status {listed, unlisted, unknown}; liquidity grade {liquid, active, thin, no trades}.
- Rule: read-only for the user; only fetch merges change it (Fetch Run, Logical).
- Retention: Only What the Owner Keeps (DBC-32, CR-041). In the Portfolio for good; on the Watchlist until its last entry is removed; only looked up 24 hours. Then it goes with its ratings and history. Until then the refresh updates it in place and each changed value is kept as an Instrument Change.

#### 3.3 Instrument Change — history
- Purpose: one value of a Bond Instrument that changed at a refresh.
- Identity: one per changed value.
- Business attributes: ISIN, changed field, old value, new value, changed at, source that reported it.
- States: none (append-only).
- Use: rating up/down, maturity or coupon correction → Alert.

### B · Investor positions

#### 3.4 Bond Position — master (supertype)
- Purpose: the user's interest in one ISIN at one broker, from the day it is saved until it is closed or matures.
- Identity: one per save (a new position each time an ISIN is saved; at most one bought and unfinished per company; before that one per broker for the same ISIN, BR2).
- Business attributes (shared by both subtypes): ISIN, broker (free text, WL-C13), offered yield at that broker, amount considered, goal (optional, fill-once), saved on, source note.
- Subtypes: Watchlist Entry (considering phase) and Holding (owned phase). Complete — every position starts as a Watchlist Entry;
  sequential — Move adds the Holding and closes the Watchlist Entry as moved. One bought bond per Issuer Company (BR2). Business attributes include the broker and the offered (expected) yield, which belong to the position, not the bond.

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
  moved on, exit date, exit reason (ISIN, broker and goal come from Bond Position). *Derived at read time, not stored:* interest payout per cycle (L3 F3, DBC-27).
- States: holding status {danger, maturing, on-going, matured} — *derived at read time, not stored* (L3 F4, DBC-29).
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
  maturity redemption, early exit}, principal part, TDS, credited amount, credit date, remarks, exit proceeds (early exit only).
  *Derived at read time, not stored:* scheduled gross, expected net, interest part (L3 F1, DBC-25/27/31).
- States: scheduled → recorded (the page shows Due or Paid).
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
| R11 | Bond Instrument | is issued by / issues | Issuer Company | many : 1 | Yes (issuer code is part of the ISIN) |
| R12 | Instrument Rating | rates / is rated by | Bond Instrument | many : 1 | Yes (CR-031) |
| R13 | Instrument Rating | is said by / says | Data Source | many : 1 | No (a rating of the old app names no website) |
| R14 | Market Trade | belongs to / holds | Market Day | many : 1 | Yes (FEAT-248) |
| M:N | Bond Instrument | is supplied by / supplies | Data Source | many : many | note only; Logical resolves as Source Snapshot |

## 5. Business rules

| ID | Rule |
|---|---|
| BR1 | New ISIN → fetch across all 17 Data Sources → merged Bond Instrument → shown → Save creates Bond Position + Watchlist Entry. |
| BR2 | One bought bond per Issuer Company (CR-016): while nothing of the company is bought, the Watchlist takes the same ISIN once per broker and blocks any other ISIN of the company; while a bought bond is not finished, every bond of the company is blocked at Watchlist entry. A Move keeps only the bought entry and removes the other brokers' entries. Re-buy of the same ISIN is on hold (coming soon). |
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
- **Holding:** on-going → maturing → matured; side state danger with its reason, missed payout or rating lowered. No delete.
- **Monthly Payment:** scheduled → recorded.
- **Fetch Run (Logical):** running → succeeded | partly succeeded | failed.
- **Job Run (Logical):** running → done | failed (one per job type and date).
- **Alert:** unread → read → dismissed.
- **Goal:** active → achieved | archived.

## 7. Key flows

1. **Add to Watchlist:** enter ISIN → fetch from 17 Data Sources → Bond Instrument created/updated → user picks broker (+ optional goal) → Save → Bond Position + Watchlist Entry (watching) + Change Log (saved).
2. **Move to Portfolio:** purchase details → Holding added to the Bond Position → Watchlist Entry = moved → Monthly Payment schedule generated → Change Log (moved).
3. **Fill an empty field:** allowed only when empty → value saved → locks → Change Log (field filled).
4. **Midnight:** Job Run (raw data clear) deletes the Source Snapshots older than today. The small Fetch Run log is kept, so the last-synced time and the failure state survive (DBC-14). Nothing else changes.
5. **Monthly payout:** payment due → user confirms credit → recorded; a missed payout raises an Alert.

## 7a. Design decisions (v0.2.1)

- **Bond Instrument stays while the bond is on the Watchlist or in the Portfolio** (changed 2026-12-26, DBC-32, CR-041; before: permanent); raw per-source scraped data is cleared at midnight.
- **Payment reminders link to Holding**, not Monthly Payment, so they work before that month's payment row exists and also cover maturity-near reminders; the payout month is an Alert attribute.
- **Broker is an attribute of Bond Position**, not an entity: it is free text in MVP (WL-C13) with no facts of its own. Promote to a Broker entity when v1.1 suggestion chips or multi-broker compare need a managed list.

## 8. Deferred to Logical (not in this stage)

System entities (how the app runs, not business concepts) — designed in Logical:
Fetch Run (one fetch attempt), Job Run (one midnight job per date), Source Snapshot (one source + ISIN + run; resolves the M:N),
Settings (single row: expiry days (coming soon, unused in MVP), auto fetch, locks, alert switches, backup), Feedback Outbox, Update Check.

Also deferred: Data types and sizes · primary/foreign keys · unique and check constraints · indexes for filtering/sorting (DR-10) ·
money as integer paise (contract `shared-conventions.json`) · ID style · audit timestamps · derived Goal values as views ·
storage of snapshot values (structured vs document) · engine (SQLite) specifics.

Target level of each deferred item (S6-3.15):

| Item | Level |
|---|---|
| System entities, keys, constraints, ID style, audit timestamps, derived values as views, snapshot storage | **Logical** |
| Data types and sizes, indexes (DR-10), money as INTEGER paise, SQLite specifics | **Physical** |

## 9. Assumptions (all resolved at the L0 gate — see design/db/logical/L0_entry_gate.md)

| ID | Assumption | If wrong |
|---|---|---|
| ⓐ | RESOLVED: one purchase per position; re-buy of the same ISIN is on hold (DBC-10, DBC-H1). | — |
| ⓑ | RESOLVED: no automatic expiry in MVP; deletion only by the human (DBC-11); approval-based expiry is coming soon (DBC-H2). | — |
| ⓒ | RESOLVED: schedule rows are generated at Move; the user records each credit once (DBC-16, DBC-25). | — |
| ⓓ | CONFIRMED 2026-12-09: raw scraped data is cleared at midnight; Bond Instrument is permanent; history lives in Instrument Change. Changed 2026-12-26 (DBC-32, CR-041): it stays while the owner keeps the bond. | — |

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
- v0.2.6 (2026-12-10): checklist batch 4 additions (§12):
  - subject-area definitions; Issuer Company listed in area A;
  - R11 row (Bond Instrument is issued by Issuer Company);
  - entity definition table; relationship detail with min..max and reading sentences;
  - fan-trap and chasm-trap checks; EER semantics; aggregates;
  - rule sources and owners; privacy tiers; sample rows; query walk-through;
  - layer and feature order; the deferred list tagged by level; the gate record.
  - ERD v0.2.4: the Bond Position identity label now reads "one per save". No entity or relationship changed.
- v0.2.7 (2026-12-11, CR-006): sweep after the L3 rulings — scheduled gross, expected net, interest part, interest payout and holding status are marked *derived at read time, not stored* in §3 (they were removed as stored columns at L3 F1–F4). No entity, relationship or ERD change.

## 12. Conceptual completeness (checklist batch 4, S6)

### 12.1 Subject areas — one line each (S6-1.9)

| Area | Definition |
|---|---|
| A · Bond reference | The public facts about bonds and their issuers, and where they came from. Written only by the fetch, read-only to the owner. |
| B · Investor positions | The owner's own decisions and money: what is watched, bought and received, and the goals it serves. |
| C · Notifications | The events the app tells the owner about. |
| D · Market days | How often each bond was traded on NSE in the latest trading days. It names any bond of the exchange, so it says nothing about the owner's bonds. |

### 12.2 Entity definitions (S6-6.8, 1.3, 1.15, 4.5)
Owner of every entity: **Developer (data owner)**. Kind: **main** = stands alone; **junction** = resolves a many-to-many; **lookup** = small reference list.

| Entity | Purpose (This stores …) | Kind · data category | Identity rule | Lifecycle states | Source requirements |
|---|---|---|---|---|---|
| Data Source | This stores one data website that bond facts are fetched from. | lookup · reference | one per website | active / disabled | DBC-13, DBC-15, BR11 |
| Issuer Company | This stores one company that issues bonds. | main · reference | one per NSDL issuer code | — (goes with its last bond) | DBC-01..03, DBC-39 |
| Bond Instrument | This stores the merged, trusted facts of one bond (ISIN). | main · master | one per ISIN | listing / liquidity values; kept while on the Watchlist or in the Portfolio | DBC-28, DBC-32 |
| Instrument Rating | This stores what one website said about one rating of one bond. | main · master | one per sentence of a website in one unbroken run | said (first to last time) → no longer said; removed only with its bond | DBC-28, DBC-41 |
| Instrument Change | This stores one change of a bond fact found by a fetch. | main · history | one per changed value | — (append-only) | DBC-28, DBC-41 |
| Bond Position | This stores the owner's interest in one bond at one broker. | main · master (supertype) | one per save; ≤ 1 bought and unfinished per company (CR-016) | watching → holding → finished | DBC-01, DBC-07, DBC-35 |
| Watchlist Entry | This stores the considering phase of a position. | main · master (subtype) | one per position | watching → moved / removed | DBC-11, DBC-22 |
| Holding | This stores the purchase of a bond. | main · transaction (subtype) | one per position | on-going → maturing → matured; danger with its reason (derived) | DBC-10, DBC-23 |
| Goal | This stores a savings target of the owner. | main · master | one per goal | active → achieved / archived | GL-13..36 |
| Monthly Payment | This stores one payout of one holding for one month. | main · transaction | one per holding and month | scheduled → recorded | DBC-16, DBC-25, DBC-40 |
| Change Log | This stores one action on a position. | main · history | one per action | — (append-only) | DBC-24 |
| Alert | This stores one event the app tells the owner about. | main · transaction | one per raised event | raised → read → dismissed | DBC-30, DBC-36 |
| Market Day | This stores one weekday that NSE was asked for. | main · history | one per weekday asked | read or no file; the latest 30 trading days are kept | FEAT-248, DBC-14 |
| Market Trade | This stores how often one bond was traded on one day. | main · history | one per day and ISIN | — (never edited; goes with its day) | FEAT-248, DBC-32 |
| (Bond Instrument × Data Source) | This stores what one website reported for one bond (resolved in Logical as Source Snapshot). | junction · transaction | one per fetch, bond and website | — (kept 1 day) | DBC-13, DBC-14 |

### 12.3 Relationship detail (S6-2.2, 2.3, 2.9, 2.11, 2.16, 6.9)
Notation (min..max) is written at each end: how many of the other side one row of this side has.

| # | Reading, child → parent | Reading, parent → child | Child end | Parent end | Time-variant? | Source |
|---|---|---|---|---|---|---|
| R1 | Each Instrument Change must change exactly one Bond Instrument. | Each Bond Instrument may be changed by many Instrument Changes. | 0..N | 1..1 | no (event) | DBC-28 |
| R2 | Each Instrument Change must be reported by exactly one Data Source. | Each Data Source may report many Instrument Changes. | 0..N | 1..1 | no (event) | BR11 |
| R3 | Each Bond Position must track exactly one Bond Instrument. | Each Bond Instrument may be tracked as many Bond Positions. | 0..N | 1..1 | no (fixed, B10) | DBC-01 |
| R4 | Each Bond Position may be assigned to one Goal. | Each Goal may group many Bond Positions. | 0..N | 0..1 | **yes**: filled once later (fill-once, logged in Change Log) | WL-E2, DBC-24 |
| R5 | Each Watchlist Entry must be exactly one Bond Position. | Each Bond Position must be specialised as exactly one Watchlist Entry. | 1..1 | 1..1 | no | DBC-11 |
| R6 | Each Holding must be exactly one Bond Position. | Each Bond Position may be specialised as one Holding. | 0..1 | 1..1 | **yes**: added at Move | WL-E4 |
| R7 | Each Monthly Payment must be paid on exactly one Holding. | Each Holding may receive many Monthly Payments. | 0..N | 1..1 | no | DBC-16 |
| R8 | Each Change Log row must record a change of exactly one Bond Position. | Each Bond Position may be recorded by many Change Log rows. | 0..N | 1..1 | no (event) | DBC-24 |
| R9 | Each Alert may warn about one Bond Instrument. | Each Bond Instrument may be warned about by many Alerts. | 0..N | 0..1 | no (event) | DBC-41 |
| R10 | Each Alert may remind about one Holding. | Each Holding may trigger many Alerts. | 0..N | 0..1 | no (event) | AL-L6 |
| R11 | Each Bond Instrument must be issued by exactly one Issuer Company. | Each Issuer Company may issue many Bond Instruments. | 0..N | 1..1 | no (from the ISIN) | DBC-03 |
| R12 | Each Instrument Rating must rate exactly one Bond Instrument. | Each Bond Instrument may be rated by many Instrument Ratings. | 0..N | 1..1 | no | DBC-41 |
| R13 | Each Instrument Rating may be said by one Data Source. | Each Data Source may say many Instrument Ratings. | 0..N | 0..1 | yes (the website that said it) | DBC-41 |
| R14 | Each Market Trade must belong to exactly one Market Day. | Each Market Day may hold many Market Trades. | 0..N | 1..1 | no (goes with its day) | FEAT-248 |
| M:N | Each Bond Instrument may be supplied by many Data Sources. | Each Data Source may supply many Bond Instruments. | 0..N | 0..N | yes (per fetch, 1 day) | DBC-13 |

### 12.4 Fan-trap and chasm-trap checks (S6-2.12, 2.13)
- **Fan traps.** A fan trap is two 1:N lines leaving one entity, with a question that needs the two children related to each other.
  - Bond Instrument fans to Bond Position (R3), Instrument Change (R1) and Alert (R9).
  - Bond Position fans to Change Log (R8) and Holding (R6).
  - Data Source fans to Instrument Change (R2) and the M:N.
  - Every question that joins two children goes through a direct link: "which alert is about this holding" uses R10, not R9 + R3. "Which source changed the rating of my holding" uses R1 + R2 on the same Instrument Change row.
  - **No fan trap.**
- **Chasm traps.** A chasm trap is a path through an optional link that loses rows.
  - Payment reminders link straight to Holding (R10), so they exist before a Monthly Payment row does (§7a).
  - A Bond Position without a Goal (R4 optional) is still reached from Bond Instrument through R3.
  - Alerts without a bond (fetch failed) are read on their own.
  - **No chasm trap.**

### 12.5 Subtype semantics, EER (S6-5.3)
Bond Position → {Watchlist Entry, Holding} is **total** (every position is a Watchlist Entry from its first save) and **overlapping in sequence**. After Move a position has both a Watchlist Entry (marked moved) and a Holding. Holding is never created without a Watchlist Entry (BR4).

### 12.6 Aggregates and transaction boundaries (S6-5.7)

| Aggregate root | Members changed in the same transaction | Transaction |
|---|---|---|
| Bond Position | Watchlist Entry, Holding, Monthly Payment, Change Log | Save · Move · record payment · fill field · Remove |
| Bond Instrument | Instrument Change (and its Issuer Company name) | fetch merge |
| Goal | — | create / edit / archive |
| Alert | — | raise / read / dismiss |
| Data Source | — | reference data (install) |

### 12.7 Business rules — source and owner (S6-5.8)
Owner of every rule: **Developer (data owner)**.

| Rule | Source |
|---|---|
| BR1 | DBC-12, DBC-13, WL-C2 |
| BR2 | DBC-01..03 |
| BR3 | DBC-11, DBC-22 |
| BR4 | WL-E4 |
| BR5 | DBC-23 |
| BR6 | DBC-24 |
| BR7 | DBC-16, DBC-38 |
| BR8 | DBC-28, DBC-41 |
| BR9 | DBC-04..08 |
| BR10 | DBC-17 |
| BR11 | DBC-28 (L0) |
| BR12 | DBC-12, DBC-14 |
| BR13 | DBC-14 |
| BR14 | DBC-H2 |

Each rule in §5 is one rule. Where a row reads as two sentences, the second only explains the first.

### 12.8 Privacy tiers (S6-5.9)

| Tier | Entities |
|---|---|
| Public market data | Data Source, Issuer Company, Bond Instrument, Instrument Change, the M:N |
| The owner's own financial records (internal) | Bond Position, Watchlist Entry, Holding, Monthly Payment, Change Log, Goal, Alert |
| Personal data (confidential, logical level) | the owner's email address (App Settings) and the feedback text (Feedback Outbox) |

There is no special-category data. Per-column classification: `design/db/governance/classification.csv`.

### 12.9 Sample-row check across every relationship (S6-2.7)
Imaginary rows. Every line holds both ways, with 0 orphans, 0 duplicates and 0 ambiguous joins:

| Rows | Relationships exercised |
|---|---|
| Issuer Company *601U Tata Capital*; Bond Instruments *INE601U07238*, *INE601U07246* (R11: one company, two bonds) | R11 |
| Data Sources *NSDL*, *CRISIL*; NSDL and CRISIL both supply INE601U07238 (M:N); CRISIL reports a rating change AA+ → AA (R2, R1) | M:N, R1, R2 |
| Bond Position P1 tracks INE601U07238 (R3), in Goal *Car fund* (R4); Watchlist Entry W1 = P1 (R5); Move → Holding H1 = P1 (R6) | R3–R6 |
| H1 receives Monthly Payments Jan, Feb, Mar 2027 (R7); Change Log rows *saved*, *moved*, *paymentRecorded* (R8) | R7, R8 |
| Alert A1 *rating downgrade* about INE601U07238 (R9); Alert A2 *payment due Feb* about H1 (R10); Alert A3 *fetch failed* with no bond (R9/R10 optional) | R9, R10 |
| A second position on INE601U07246 while P1 is active → **refused** (BR2): the sample confirms the rule | BR2 |

The same rows are loaded as real data by `tests/integration/test_p8_examples.py`.

### 12.10 Query walk-through on the conceptual model (S6-4.9)

| Query (inputs §7) | Path across named relationships |
|---|---|
| Q1 company already active? | Issuer Company ←R11 Bond Instrument ←R3 Bond Position → (R5 Watchlist Entry not moved, or R6 Holding without a recorded final exit) |
| Q2 cashflow matrix | Monthly Payment →R7 Holding →R6 Bond Position →R3 Bond Instrument →R11 Issuer Company |
| Q3 next payouts | Monthly Payment (not recorded) →R7 Holding |
| Q4 returns ledger | Monthly Payment (recorded), grouped by month |
| Q5 payments of one bond | Holding ←R7 Monthly Payment |
| Q6 alert feed | Alert →R9 Bond Instrument / →R10 Holding |
| Q7 alert purge | Alert (raised before the retention date) |
| Q8 history | Bond Position ←R8 Change Log; Bond Instrument ←R1 Instrument Change →R2 Data Source |
| Q9 bond by ISIN | Bond Instrument (identity) |
| Q10 last sync | the M:N fetch record (Logical: Fetch Run) |
| Q11 goal detail | Goal ←R4 Bond Position →R6 Holding ←R7 Monthly Payment |
| Q12 watchlist | Bond Position →R5 Watchlist Entry (not moved) →R3 Bond Instrument |

Every query is answered by named relationships. None needs a missing line.

### 12.11 Layer and feature order (S6-1.14, 1.17)
- **Layer order:** reference (Data Source, Issuer Company) → master (Bond Instrument, Goal, Bond Position) → transaction (Holding, Monthly Payment, Alert) → history (Instrument Change, Change Log). The foundation and system entities (settings, fetch and job runs, feedback, update check) are **not business concepts**, so they were added at the Logical level (§8). This is a recorded choice for an app-state layer with no business meaning.
- **Feature order:** the transaction and event entities follow the feature build order in `docs/planning/feature-component-map.csv` (`Build Order` column):
  - Save (Bond Position) → Move (Holding) → payments (Monthly Payment) → alerts (Alert).
  - All MVP features were specified before design started (Path B), so they were modelled in one pass in that dependency order. Later features re-enter at Requirements Coverage (checklist S1-1.8).

### 12.12 Conceptual gate (S6-8.1)

| Item | Status |
|---|---|
| Groups 1–7 | closed by the batch 4 fixes; to be confirmed by the batch 4 re-audit |
| Earlier exits | the conceptual review was the L6 dual audit (2026-12-10), held together with Logical, and the freeze tag `v0.2.3-db-claude-conceptual`. Recorded as the actual sequence |
| Data modeller | db-claude lane — signed 2026-12-10 |
| Product owner / tech lead | Developer — **PENDING** (signs after the batch 4 re-audit) |

