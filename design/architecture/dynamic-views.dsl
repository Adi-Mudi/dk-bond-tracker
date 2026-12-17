/*
 * DK Bond Tracker — dynamic views (C4 runtime), extending the one model in workspace.dsl without editing it.
 * version: 0.2.0-dev.1+reply-protocol-and-numbering · 2026-12-17 · owner: the Developer · PROVISIONAL
 * By design (built in Implementation): the calls are the designed flows of the back-end design and contract 0.4.0.
 */
workspace extends workspace.dsl {
    views {
        dynamic dkbt "SaveOnePayment" "Record a monthly payment (critical write journey)" {
            owner -> dkbt.shell "Enters the payment and taps Save"
            dkbt.shell -> dkbt.engine "POST /bonds/{bondId}/payments with nonce and Idempotency-Key (save timeout 10 s)"
            dkbt.engine -> dkbt.db "One short transaction: insert payment, change_log row (triggers check the rules)"
            dkbt.engine -> dkbt.logs "request_summary line (requestId, operationId, status, durationMs)"
            dkbt.engine -> dkbt.shell "201 with Location and ETag, or a Problem (RFC 9457) with correlationId" "JSON over HTTP, loopback"
            autoLayout lr
        }
        dynamic dkbt "OpenPortfolio" "Open the portfolio screen (critical read journey)" {
            owner -> dkbt.shell "Opens Portfolio"
            dkbt.shell -> dkbt.engine "GET /bonds with the nonce (read timeout 5 s)"
            dkbt.engine -> dkbt.db "Reads in WAL mode (no network on the read path)"
            dkbt.engine -> dkbt.shell "200 JSON list (warm screen ≤ 2.0 s p95)" "JSON over HTTP, loopback"
            autoLayout lr
        }
        dynamic dkbt "LookUpABond" "Type an ISIN and fetch its facts (critical lookup journey)" {
            owner -> dkbt.shell "Types an ISIN and taps Look up"
            dkbt.shell -> dkbt.engine "GET /watch/lookup?isin=… with the nonce (fetch timeout 30 s)"
            dkbt.engine -> dkbt.db "Reads facts already known for this ISIN"
            dkbt.engine -> sources "GETs the identity and fact pages (deadline 30 s, per-call timeouts, breaker)"
            dkbt.engine -> dkbt.shell "200 preview (nothing is saved), or a clear 502 Problem when sources fail" "JSON over HTTP, loopback"
            autoLayout lr
        }
        dynamic dkbt "AppStart" "Start-up: engine up, health check" {
            owner -> dkbt.shell "Opens the app and unlocks it"
            dkbt.shell -> dkbt.engine "Starts the engine (serious_python) and polls getHealth with the nonce"
            dkbt.engine -> dkbt.db "Opens bonds.db; runs migrations only after an update (port opens after migrations)"
            dkbt.engine -> dkbt.shell "getHealth 200 — the shell sends no other request before this" "JSON over HTTP, loopback"
            autoLayout lr
        }
    }
}
