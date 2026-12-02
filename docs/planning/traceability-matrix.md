# Traceability Matrix (RTM) — Level 3B

Living document · whole app · updated in place (ADR-003) · 2026-11-29
Feature → requirement (shall) → acceptance check. Phase = release target (MVP · v1.1 · split). Feature IDs resolve in `feature-inventory.html`; component impact reads via the FCM.

## App shell + Watchlist (FEAT-001 – FEAT-047)

| FEAT | Legacy | Feature | Phase | Requirement (shall) | Acceptance |
|---|---|---|---|---|---|
| FEAT-001 | A1 | Top app bar | MVP | Every screen SHALL show brand, sync, bell+badge, avatar | Open any screen → all 4 controls visible |
| FEAT-002 | A2 | Sticky tabs | MVP | Watchlist SHALL show sticky ADD FORM \| LEDGER tabs with live counts | Scroll content → tabs stay pinned; counts match data |
| FEAT-003 | A3 | Stat strip | MVP | Strip SHALL show WATCHING + ALERTS counts above content | Stats equal ledger/alert totals |
| FEAT-004 | A4 | Bottom navigation | MVP | 5-tab nav SHALL mark Watchlist active and navigate on tap | Each tab navigates; Watchlist highlighted |
| FEAT-005 | A5 | FAB + | MVP | FAB SHALL open Add Bond on Watchlist (page-specific route) | Tap + → form opens; on Goals → Goal form |
| FEAT-006 | B1 | Rating Watch card | v1.1 | App SHALL surface critical rating-watch alerts as a card | Alert exists → card with severity + advisory text shown |
| FEAT-007 | B2 | Alert actions | v1.1 | Card SHALL offer Read Advisory + Dismiss | Tap each → advisory opens / card dismissed |
| FEAT-008 | C1 | Hidden-on-open form | MVP | Form SHALL stay hidden until FAB or ADD FORM tab tap | First open → no form; tap + → form appears |
| FEAT-009 | C2 | ISIN lookup + Fetch | MVP | Lookup SHALL accept a 12-char ISIN and run Fetch | Valid ISIN → fetch starts; result shown |
| FEAT-010 | C3 | Fetch states ×4 | MVP | Lookup SHALL indicate Found / Checking / Offline / Not Found | Trigger each state → correct indicator renders |
| FEAT-011 | C4 | Duplicate-ISIN banner | MVP | Duplicate active ISIN SHALL be blocked with guidance + existing broker | Add existing ISIN → red banner, broker named, no save |
| FEAT-012 | C5 | Identity fields | MVP | Identity SHALL auto-fill from fetch; ISIN locked immutable | Fetch success → fields filled; ISIN chip shows lock |
| FEAT-013 | C6 | Economics fields | MVP | Economics SHALL mark auto vs user-entered fields | Render → chips correct; Yield empty for user |
| FEAT-014 | C7 | Terms fields | MVP | Issuer, listing, maturity SHALL auto-fill from fetch | Fetch → three fields populated + auto chips |
| FEAT-015 | C8 | Interest Credit Day | MVP | Add Bond SHALL show Interest Credit Day as readonly AUTO (never user-entered; the separate Move credit-day 1–31 stays a Move-form field) | Open Add form → day field readonly with auto chip; no numeric entry possible |
| FEAT-016 | C9 | Default History | v1.1 | Field SHALL be disabled with COMING SOON until automation | Render → disabled + chip; no edit possible |
| FEAT-017 | C10 | Secured NCD | MVP | Secured flag SHALL display with helper text | Render → value + "senior claim" helper visible |
| FEAT-018 | C11 | Target fields | MVP | Targets SHALL accept user amounts, empty by default | Open → empty; typing → accepted |
| FEAT-019 | C12 | Value per unit math | MVP | Value/unit SHALL compute Target ÷ Quantity | Both entered → value; one missing → em-dash |
| FEAT-020 | C13 | Broker typeahead | split | Broker SHALL accept free text (MVP); suggestion chips later | Type any broker → accepted; chips = v1.1 |
| FEAT-021 | C14 | Source Note + Save | split | Save SHALL persist the watch entry; Source Note optional (v1.1) | Save → appears in ledger; note field optional |
| FEAT-022 | D1 | Company-first card | MVP | Ledger SHALL group held + watch by company (no separate tabs) | Render → one card per company with nested rows |
| FEAT-023 | D2 | 4-tier status pill | MVP | Card SHALL show status: Danger &gt; Maturing &gt; On-going &gt; Matured | Each status → correct tier color pill |
| FEAT-024 | D3 | Header counts | MVP | Header SHALL show total invested + bond/completed/ongoing counts | Data change → counts update to match |
| FEAT-025 | D4 | [HELD] rows | MVP | Held ISINs SHALL show units, settled amount, countdown | Held data → row renders all four fields |
| FEAT-026 | D5 | [WATCH] rows | MVP | Watch rows SHALL show broker, meta, yield, Move + Details | Row renders; Move opens form; Details opens detail |
| FEAT-027 | D6 | Multi-broker compare card | v1.1 | Same ISIN at multiple brokers SHALL show a compare card | 3 brokers → card lists yields + Best Yield + Select |
| FEAT-028 | D7 | Buy-step line | v1.1 | Compare card SHALL instruct: buy at broker first, then return | Card visible → buy-step line under Select |
| FEAT-029 | D8 | Browse NSDL list | v1.1 | Page SHALL offer browsing the NSDL depository list | Tap button → list opens |
| FEAT-030 | E1 | Conversion form | MVP | Move SHALL capture quantity, amount, date, broker ref | Open move → 4 inputs empty and editable |
| FEAT-031 | E2 | Link to Goal | v1.1 | Move SHALL optionally attach an existing goal | Pick goal → attached to the new position |
| FEAT-032 | E3 | Update-goals detour | v1.1 | Goal detour SHALL return with form entries intact | Leave + return → all entered values preserved |
| FEAT-033 | E4 | Confirm Move | MVP | Confirm SHALL create held position + broker record note | Confirm → row becomes HELD/On-going with note |
| FEAT-034 | F1 | 4-step buried delete | MVP | Delete SHALL be buried: Details → ⋮ → sheet → dialog (never on-card) | No on-card delete; full chain reachable |
| FEAT-035 | F2 | Bottom sheet actions | MVP | Sheet SHALL list 4 actions with Remove styled destructive | Open ⋮ → history/edit/share/remove shown |
| FEAT-036 | F3 | Type-ISIN guard | MVP | Remove SHALL require typed full ISIN + 2s hold; held never deleted | Wrong ISIN → blocked; correct + hold → entry removed |
| FEAT-037 | F4 | Guarded note | MVP | Dialog SHALL state held positions are never deleted here | Dialog shows the note line |
| FEAT-038 | G1 | First-open behavior | MVP | First open SHALL default to LEDGER, form hidden, zeroed stats | Fresh state → LEDGER active, 0 / 0 shown |
| FEAT-039 | G2 | Empty state | MVP | Empty ledger SHALL show placeholder + Add-first-bond CTA | No data → icon + CTA; tap → form opens |
| FEAT-040 | G3 | FAB page semantics | MVP | FAB route SHALL differ per page (Add Bond vs Goal form) | Each page's + opens the correct form |
| FEAT-041 | H1 | Ledger skeleton loading | MVP | Ledger SHALL show card-shaped skeletons while loading — never a spinner | Refresh/loading → skeleton matches company-card layout until data lands |
| FEAT-042 | H2 | Error/offline + Retry | MVP | Load/save/move/remove failures SHALL show a persistent strip with Retry and preserve entries | Fail each operation → strip + Retry shown; entered values intact |
| FEAT-043 | H3 | Scroll-to-top (TOP) | MVP | TOP button SHALL appear after more than one screen of content and hide at the top | Long list scrolls down → TOP shows; short list (<1 screen) → never renders |
| FEAT-044 | H4 | Load More | MVP | Ledger SHALL paginate with Load More beyond 100 rows — never infinite scroll | >100 rows → button; tap appends next page; last page hides the button |
| FEAT-045 | H5 | List ordering (4-tier) | MVP | Company cards SHALL sort Danger > Maturing > On-going > Matured | Seeded mixed statuses → render order matches the 4-tier ranking |
| FEAT-046 | H6 | Back/Cancel entry preservation | MVP | Back/Cancel SHALL preserve entered values across form, move and goal-detour | Leave mid-entry → return → all typed values still present |
| FEAT-047 | H7 | Manual sync / refresh | MVP | Sync icon SHALL spin until refresh completes or errors; 429 cooldown respected | Tap sync → spins → done/error; cooldown → wait message, no hammering |

## Goals (FEAT-048 – FEAT-083) — PENDING

Rows intentionally not yet migrated: requirements + acceptance live in `frontend/confirmed/goals/goals_feature_spec.html` §4/§5 (grandfathered, goals checkpoints PASS). Migration is PARKED per Q14 (developer hold) — lift the hold to copy them here as FEAT-048..083 rows.

## Pages pending RTM (Q11 queue)

Dashboard · Portfolio · Settings · Alerts · Search · About — after their FI checkpoint (FEAT-084+).

Coverage: superseded by the global RTM (`docs/requirements/dk_bond_tracker_global_rtm_20261130.json`); this page matrix was the pre-consolidation snapshot (47 rows).
