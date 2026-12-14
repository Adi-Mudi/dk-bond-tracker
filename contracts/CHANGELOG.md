# Changelog

Contract changes are recorded here per contract-lock.

## 0.3.2 — 2026-12-15 (CR-API-03, additive)

Backend design Stage 3 data access: 409 Conflict on removeInvalidBond (the position is held or moved). Fetch merges get no 409: a provider record the database refuses is skipped and logged. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending.

## 0.3.1 — 2026-12-15 (CR-API-02, additive)

Backend design Stage 3 data access: 409 Conflict on updateBond (fill-once rule refused), createGoal and updateGoal (same name and dates exist). Stale If-Match stays 412; without If-Match a stale write cannot happen. A replayed sendFeedback returns 202 from the stored outbox row. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending.

## 0.3.0 — 2026-12-14 (CR-API-01, additive)

Backend design Stage 2 API: jsonSchemaDialect; Location + ETag on 201s; ETag + optional If-Match (412) on the four PATCH operations; 413 / 415 / 422 on writes with a body; rate-limit headers on the shared 429 response; Allow on 405; 406 defined; an example on every error response; x-feature-ids on updateBond and getBondHistory. Every response object now lists all its properties (unknown = null); five inline response schemas moved to contracts/schemas/; examples on the six older shared error responses; X-RateLimit-Reset is seconds until reset, not Unix time; PATCH semantics written; maxItems on bounded lists; api_style_selection §1.9/§1.10 wording updated. Inline list responses follow the same field rule; Problem uses the RFC 9457 omit rule (type/instance not nullable); bond.qty is an integer; retry guidance, request bounds and the 405/406 note added to the description. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending. getHealth checks the database for real (500 when not ready). CI: 7 Spectral house rules; oasdiff now fails the build on a breaking change.
