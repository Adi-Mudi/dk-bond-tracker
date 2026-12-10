# Seed data plan

| Data | Rows | How | When |
|---|---|---|---|
| `data_source` | 11 (NSDL, RBI, NSE, BSE, CDSL, CRISIL, ICRA, CARE, India Ratings, Acuite, SEBI) with priority 1–11 | changeset `v001/040_seed_reference.sql`, fixed ids `01JFDKBTSRC…` | first install |
| `app_settings`, `update_check` | 1 each | **not seeded**: the engine creates them on first start, because `install_key` must be unique per install | first start |
| Everything else | 0 | user actions and fetches | — |

The 11 `data_source` rows are **reference data the product needs in production**, not dev-only test data. There is no dev-only seed: tests build their own rows (`physical/tests/test_p8*`, edge rows and spec examples) and never ship them.

Planned at P0/P6 (2026-12-10). Source of the website list: `contracts/third_party_contract.json` 1.2.

**Approved:** Developer (data owner), 2026-12-10. The seed list was presented in the P6 report (the 11 websites and their priority) and accepted when the developer ordered P7. It is re-confirmed in the signed inputs baseline (`inputs/inputs_baseline.md` §20).
