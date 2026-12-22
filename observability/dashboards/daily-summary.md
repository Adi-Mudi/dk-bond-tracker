# Daily summary view — the one "is it healthy?" page

Version 0.1.0-dev.4+security-deep-dive · 2026-12-17 · owner: the Developer · by design (built in Implementation)

There is no dashboard service (ADR-OBS-0001). The primary health view is this table, built from the 7-day local log taken from a debug build over USB (errors-detail S9-L5-7.13, S9-L6-8.1). One canonical page; the other views below are deep-dives that link from it.

## How to build it

```sh
# on the Developer's computer, from the pulled files/logs/ folder (non-development builds only)
jq -s '[.[] | select(.event=="metrics_summary" and .buildType != "debug")] | sort_by(.ts)' engine*.jsonl > summary.json
jq -r '.[] | [.ts[0:10], .appVersion, .requests.total.all,
  .requests.errors.criticalPathInternalError, .requests.total.criticalPath,
  .requests.duration.reads.p95, .requests.duration.writes.p95,
  .db.pool.waiting, ([.jobs.state[].oldestAgeS] | max), .process.memory.rssMb, .log.pipeline.drops, .log.pipeline.bytes] | @tsv' summary.json
# Status per row: BREACH when criticalPathInternalError / criticalPath > 0.001, read p95 > 200 or write p95 > 300; days with no line = NO DATA
```
appVersion and buildType on metrics_summary are HO-OBS-03; jobs.state is per job type, so the oldest age is the maximum over types. Key paths follow `observability/telemetry-plan.json`; the exact layout is fixed with shared/logging (HO-OBS-05).

## Layout (golden signals, one row per day, target in the header, status as text — never colour alone)

| Day | Traffic: requests | Errors: internalError (critical path) — target ≤ 0.1 % | Latency: read p95 — target ≤ 200 ms | Latency: write p95 — target ≤ 300 ms | Saturation: pool waiting / job oldest age / RSS MB | Log drops / bytes | Release | Status |
|---|---|---|---|---|---|---|---|---|
| (date) | n | n (x %) | ms | ms | n / s / MB | n / bytes | appVersion (HO-OBS-03; until then by date from GitHub Releases) | OK / BREACH / NO DATA |

A day without a metrics_summary line shows **NO DATA**, never OK.

## Deep-dives (hierarchy: overview → service → dependency → security → debug)

1. **Service:** per operationId — requests, errors by code, p50 / p95 (`.requests.*` by operationId).
2. **Dependency:** per vendor — calls, timeouts, retries, 429s, breaker state, latency p95 (`.vendor.*`); per named query — calls, total ms, max ms (`.db.queries`).
3. **Security:** per day — auth_failed, oauth_callback_rejected, malicious_host_refused counts and the auth_anomaly flag (`.security.events`, errors-detail S9-L6-8.13): `jq -r '.[] | [.ts[0:10], .security.events.authFailed, .security.events.oauthCallbackRejected, .security.events.maliciousHostRefused, .security.events.authAnomaly] | @tsv' summary.json`; any non-zero value is read with auth-anomaly.md.
4. **Debug:** raw lines of one request — `jq 'select(.requestId=="<id>")' engine*.jsonl shell*.jsonl` (the shell joins on correlationId for failed calls).

Units: ms for time, MB for memory, counts for the rest — the same in every view. Variables: the jq takes the date range and the build type (release / debug) as arguments; one service and one environment, so no other variables.
