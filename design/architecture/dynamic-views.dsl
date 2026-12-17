/*
 * DK Bond Tracker — dynamic views (C4 runtime), extending the one model in workspace.dsl without editing it.
 * version: 0.1.0-dev.1+first-dynamic-views · 2026-12-17 · owner: the Developer · PROVISIONAL
 * By design (built in Implementation): the calls are the designed flows of the back-end design and contract 0.4.0.
 */
workspace extends workspace.dsl {
    views {
        dynamic dkbt "SaveOnePayment" "Record a monthly payment (critical write journey)" {
            owner -> dkbt.shell "1. Enters the payment and taps Save"
            dkbt.shell -> dkbt.engine "2. POST payment with nonce, Idempotency-Key, If-Match (save timeout 10 s)"
            dkbt.engine -> dkbt.db "3. One short transaction: insert payment, change_log row (triggers check the rules)"
            dkbt.engine -> dkbt.logs "4. request_summary line (requestId, operationId, status, durationMs)"
            dkbt.engine -> dkbt.shell "5. 201 with ETag, or a Problem (RFC 9457) with correlationId"
            autoLayout lr
        }
        dynamic dkbt "OpenPortfolio" "Open the portfolio screen (critical read journey)" {
            owner -> dkbt.shell "1. Opens Portfolio"
            dkbt.shell -> dkbt.engine "2. GET holdings and payout matrix (read timeout 5 s)"
            dkbt.engine -> dkbt.db "3. Reads in WAL mode (no network on the read path)"
            dkbt.engine -> dkbt.shell "4. 200 JSON with ETag (warm screen ≤ 2.0 s p95)"
            autoLayout lr
        }
        dynamic dkbt "LookUpABond" "Type an ISIN and fetch its facts (critical lookup journey)" {
            owner -> dkbt.shell "1. Types an ISIN and taps Look up"
            dkbt.shell -> dkbt.engine "2. POST lookup (fetch timeout 30 s)"
            dkbt.engine -> sources "3. GETs the identity and fact pages (deadline 30 s, per-call timeouts, breaker)"
            dkbt.engine -> dkbt.db "4. Saves merged facts with provenance in one short transaction (after the network work)"
            dkbt.engine -> dkbt.shell "5. 200 facts, or a clear 502 Problem when sources fail"
            autoLayout lr
        }
        dynamic dkbt "AppStart" "Start-up: engine up, health check" {
            owner -> dkbt.shell "1. Opens the app and unlocks it"
            dkbt.shell -> dkbt.engine "2. Starts the engine (serious_python) and polls getHealth with the nonce"
            dkbt.engine -> dkbt.db "3. Opens bonds.db; runs migrations only after an update (port opens after migrations)"
            dkbt.engine -> dkbt.shell "4. getHealth 200 — the shell sends no other request before this"
            autoLayout lr
        }
    }
}
