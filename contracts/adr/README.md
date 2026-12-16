# adr

Part of the repository folder standard (tools/structure/structure.json).

Contract style decisions (options considered, choice, reason, signature) are kept in the frozen decision records, not copied here:

| Decision | Record |
|---|---|
| Which contract stages the app needs (Stage 0) | `contracts/stage_selection.json` |
| External API style: REST, OpenAPI 3.1, loopback nonce, cursor pagination, errors, versioning, caching, latency | `contracts/api_style_selection.json` |
| Internal layer interface style | `contracts/internal_api_selection.json` |
| Back-end decisions that shape the contract (feature folders, Gmail API only, fetch timing, …) | `design/backend/adr/` |
| Waived rules (exceptions EX-n) and open decisions (OD-n) | `contracts/catalog.json` |
