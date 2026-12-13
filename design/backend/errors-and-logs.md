# Errors and logs

Low-level design. Version `1.0.0+first-errors-and-logs`.

## One error shape

Every error is a Problem (`contracts/shared-conventions.json` `$defs/Problem`, RFC 9457 style), media type `application/problem+json`:
`code` (required), `title` (required), `status` (required), `type`, `instance`, `detail`, `errors[]` (`field`, `message`), `correlationId`.

Never in an error body (SEC-09): stack traces, SQL, file paths, ISINs or amounts.

## Error codes (closed list)

| code | HTTP | When | Raised by |
|---|---|---|---|
| `validationError` | 400 (and 405) | Body or query fails the contract | Schema check |
| `authRequired` | 401 | Nonce missing or wrong | Nonce guard |
| `notFound` | 404 | ID does not exist | Service |
| `conflict` | 409 | Same ISIN + same broker (FEAT-011), or delete of a held bond refused | Service / database trigger |
| `rateLimited` | 429 | Rate-group cooldown active (SEC-18) | Route rate group / fetch policy |
| `fetchFailed` | 502 | A gateway failed; last-known data kept, retry offered (IF-EXT-001) | Gateway, passed up by the service |
| `internalError` | 500 | Anything unexpected; safe shape only | Response mapper (catch-all) |

## How errors travel

1. Repositories and gateways raise typed errors (for example `NotFoundError`, `ConflictError`, `UpstreamError`).
2. Services raise or pass them up; they never build HTTP answers.
3. The Response mapper turns each typed error into its Problem; anything else becomes `internalError`, and the full detail goes only to the log.
4. A database trigger refusal (for example a delete of a held bond) maps to `conflict`.

## Logs

- One JSON line per event (Logger, shared by all layers), written to the app's private storage.
- Fields: `ts` (RFC 3339 UTC), `level`, `requestId`, `layer`, `feature`, `event`, `durationMs`, `code` (for errors).
- Never logged: amounts, ISINs, the Loopback nonce, Google tokens, email addresses.
- Fetches log the source, the result and the wait applied (backoff, Retry-After, cooldown).
- Job runs log the start, the end and the counts; the midnight run also writes a `job_run` row.
