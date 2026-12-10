# Batch 11 (Schema Lock, S13) — merged findings list with dispositions (S13-4.7)

Rounds: AGY round 1 `reports/batch11_v2_agy.txt` (PASS-WITH-MINORS 28/15/0/0). OpenCode round 1 `reports/batch11_v2_opencode.txt` (PASS-WITH-MINORS 28/15/0/0) — same 15 open ids as AGY; merged below.

| id | finding (short) | disposition |
|---|---|---|
| S13-1.2, 1.4, 4.3 | Requirements Coverage + Conceptual gate signatures, CR-006 approval, lock decision | **waiting for the developer** (`schema-lock.md` §8, `gates.md`) |
| S13-3.1, 8.7 | baseline tag (schema version + changelog tip + ERD together) | **waiting**: the tag is created when the developer signs the lock decision |
| S13-3.6 | glossary.csv rows are draft | **waiting** for the Requirements owner's approval (developer) |
| S13-3.5, 6.1, 6.2, 8.10 | phone restore drill, engine tests, staging checksum | **deferred by phase** → build step 8 / backend (`verification/handover.md`) |
| S13-4.1, 4.6, 4.7 | second independent reviewer | **waiting** for OpenCode's batch 11 report |
| S13-4.4 | lock communicated | **after** the lock decision (`schema-lock.md` §6) |
| S13-8.1 | code owners / branch protection | **deferred by the developer** to merge time (outside the design) |
| — | secret-scan hit on a quoted test marker in batch10_dispositions.md | **fixed** (rephrased; local scan PASS) |
| S13-8.7 (OpenCode) | the existing physical tag does not hold the SVGs and dictionary.md | **fixed at the lock**: the `db-baseline-1.0.0` tag is cut on the commit that holds every artefact listed in `verification/config-audit.md` (JSON, SVG, schema.sql, changelog, dictionary) |
| — (OpenCode note) | updated master checker: B16 System-area rule | **in progress**: master `tools/` synced into the branch; `app_settings` and `update_check` move from `singleton:` to `system:` through DrawDB MCP (server down — waiting for it) |

