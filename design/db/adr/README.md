# Database decision records (ADR)

Format: context → options → decision → consequences. Numbered `NNNN-topic.md`; never rewritten. A change gets a new ADR that supersedes the old one.

- [ADR-0001](0001-engine-sqlite.md) — Engine: SQLite (STRICT) on the device
- [ADR-0002](0002-ulid-keys.md) — Keys: ULID surrogate keys + business keys
- [ADR-0003](0003-delete-policy.md) — Delete policy: hard delete through guarded flows; permanent tables
- [ADR-0004](0004-no-tenancy.md) — Tenancy: none (single user)
- [ADR-0005](0005-changelog-naming-on-device.md) — Change-file naming for the on-device store
- [ADR-0006](0006-erd-svg-generated.md) — ERD pictures: SVG generated from the DrawDB snapshots
- [ADR-0007](0007-audit-columns-single-user.md) — Audit columns for a single-user store
- [ADR-0008](0008-row-version-concurrency.md) — Optimistic concurrency with a row version number (supersedes the concurrency part of ADR-0007)
- [ADR-0009](0009-fetch-limits-error-detail-backup-check.md) — Per-source fetch limits, fetch error detail, backup check and retry counters (CR-009, accepted)
- [ADR-0010](0010-watchlist-expiry-job-and-data-sources.md) — Watchlist expiry job type and the Data Sources requirements in scope (CR-010)
- [ADR-0011](0011-final-audit-fixes.md) — Fixes from the AGY + OpenCode final audit: DS-03 merge priority, final-exit rule B17, payment fields empty until recorded, JSON object (CR-011)
- [ADR-0012](0012-company-rule-same-isin-per-broker.md) — The same ISIN once per broker on the Watchlist; a Move keeps only the bought entry (CR-016)

Other decisions are recorded with date and decider in the stage records (L0 D1–D5, C1–C7; P0–P7).
- [ADR-0013](0013-twelve-websites-and-payment-cycles.md) — Twelve websites, two more payment cycles, database version 2 (CR-024)
- [ADR-0014](0014-bond-central-backup-website.md) — Bond Central, the backup of NSDL India Bond Info (CR-025)
- [ADR-0015](0015-four-more-websites.md) — India Bonds, Grip, EZBond and GoldenPi (CR-026)
- [ADR-0016](0016-the-rating-of-every-agency.md) — The rating of every agency in a table of its own, database version 3 (CR-031)
- [ADR-0017](0017-the-order-of-the-watchlist-and-deep-discount.md) — The order of the Watchlist and deep discount bonds, database version 4 (CR-045)
- [ADR-0018](0018-sync-shows-what-changed.md) — Sync shows what changed, database version 5 (CR-046)
- [ADR-0019](0019-a-save-is-remembered.md) — A save is remembered with its answer, database version 6 (CR-047); its limit of 500 rows is dropped by ADR-0020
- [ADR-0020](0020-a-failed-job-is-kept.md) — A job that was given up is kept, database version 7 (CR-049)
