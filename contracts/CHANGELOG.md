# Changelog

Contract changes are recorded here per contract-lock.

## 0.4.0 — 2026-12-16 (CR-API-04, additive)

Company limit on Move: optional limitOverride (the acknowledged override for that one company, DBC-07/08); 409 also covers the company maximum = limit + Rs 5,000 with the new error code companyLimitExceeded (DBC-05/06). SMTP wording replaced by the Gmail API (testEmailAlert, email-test-result, third-party Gmail row; ADR-BE-0007). Whole units (DBC-33) and the required Move date (WL-E1) written as 422 checks; createBond duplicate text follows DBC-01 (other broker = v1.1, DBC-H4). Held for the next MAJOR version (breaking): prefs.companyLimit and bond.limitOverride in responses, integer qty / quantity, non-null executionDate. oasdiff: no breaking changes (231 warnings = the new error code value, allowed). Approval PROVISIONAL (Developer's delegation), final sign-off pending.

Contract checklist batch 1 (Overview), same version: every operation and field described (45 operation descriptions added; all 481 API schema properties now carry their own description; wrong texts fixed: prefs.driveConnected = Gmail grant, watchlistAutoDeleteDays coming soon per DBC-11, bond.creditDay fallback, bond.amount zero Money, official facts read-only DBC-28, setListingStatus unused); default UnexpectedProblem response on all 50 operations; ErrorCode x-catalog (status, type URI, retryable, client action); x-data-class on personal and financial fields; x-conventions null_vs_absent, unknown_fields, data_classes; new contracts/catalog.json (inventory, owners, consumers, lifecycle, exceptions EX-1…EX-8, open decisions OD-1…OD-4). oasdiff: still no breaking changes. Audit round 1 (AGY + OpenCode): official facts in createBond / updateBond described read-only (DBC-28, removal in the MAJOR, EX-10); Problem.errors[].field = RFC 6901 JSON Pointer with query:/path:/header: prefixes, maxItems 50; x-extensible-enum on 14 growable enums; server port variable; Cache-Control no-store on the 2 OAuth redirects; catalog EX-9…EX-12, files index, hand-off HO-CT-01. oasdiff: still no breaking changes.

Contract checklist batch 4 (Stage 1 External API), same version: every 401 declares WWW-Authenticate: DKBT-Nonce (RFC 9110 11.6.1); info.description records the transport and response headers (no HTTPS on loopback, no-store, nosniff, X-Frame-Options DENY, no CORS), the status codes not used on purpose (403, 428, 503, 426) and 414 / 431, and the in-flight Idempotency-Key rule (waits, then stored answer); the 9 identical 502 bodies now reference components.responses.UpstreamFailed. oasdiff: still no breaking changes.

Batch 4 auditor minors: format: email on the prefs response (the request side waits for the MAJOR); info.x-audience / x-consumers; oauthCallback documents its protocol side effect (EX-13); the dismissUpdate example moved to the media type; IF-P1 marked closed in info.description; CI example step also validates shared response examples (212). oasdiff: still no breaking changes.

## 0.3.2 — 2026-12-15 (CR-API-03, additive)

Backend design Stage 3 data access: 409 Conflict on removeInvalidBond (the position is held or moved). Fetch merges get no 409: a provider record the database refuses is skipped and logged. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending.

## 0.3.1 — 2026-12-15 (CR-API-02, additive)

Backend design Stage 3 data access: 409 Conflict on updateBond (fill-once rule refused), createGoal and updateGoal (same name and dates exist). Stale If-Match stays 412; without If-Match a stale write cannot happen. A replayed sendFeedback returns 202 from the stored outbox row. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending.

## 0.3.0 — 2026-12-14 (CR-API-01, additive)

Backend design Stage 2 API: jsonSchemaDialect; Location + ETag on 201s; ETag + optional If-Match (412) on the four PATCH operations; 413 / 415 / 422 on writes with a body; rate-limit headers on the shared 429 response; Allow on 405; 406 defined; an example on every error response; x-feature-ids on updateBond and getBondHistory. Every response object now lists all its properties (unknown = null); five inline response schemas moved to contracts/schemas/; examples on the six older shared error responses; X-RateLimit-Reset is seconds until reset, not Unix time; PATCH semantics written; maxItems on bounded lists; api_style_selection §1.9/§1.10 wording updated. Inline list responses follow the same field rule; Problem uses the RFC 9457 omit rule (type/instance not nullable); bond.qty is an integer; retry guidance, request bounds and the 405/406 note added to the description. oasdiff: no breaking changes. Approval PROVISIONAL (Developer's delegation), final sign-off pending. getHealth checks the database for real (500 when not ready). CI: 7 Spectral house rules; oasdiff now fails the build on a breaking change.
