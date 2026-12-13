# Feature order (build order)

The feature order of the app is the `Build Order` column of `docs/planning/feature-component-map.csv` (FEAT-001..226; 1 = build first).

Database consequences, recorded by the db-claude lane on 2026-12-10:

| Order | Features | Entities they introduce (data-category order) |
|---|---|---|
| 1 | app shell, watchlist add / save, portfolio, payments, dashboard, goals, alerts, settings, search, about (190 features) | reference (Data Source, Issuer Company) → master (Bond Instrument, Goal, Bond Position) → transaction (Watchlist Entry, Holding, Monthly Payment, Alert) → history (Instrument Change, Change Log) |
| 2–9 | follow-up features (36) | no new entities. They read or write the order-1 entities (`design/db/coverage/crud-matrix.csv`) |

Gaps are closed in this order before the next feature starts (`design/db/coverage/gap-log.csv`).

The owner of this file is the PM / build lane. The db-claude lane wrote this first version because the database checklist needs the order; the build lane may replace it.
