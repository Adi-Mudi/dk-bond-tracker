# API route plan

Low-level design, Communication layer. Version `1.0.0+first-route-plan`.

Source: `contracts/openapi.yaml` v0.2.9 — 41 paths, 50 operations, one section per feature (structure.json pointer "api-route-plan.md, one section per feature"). Generated from the contract, so the plan and the contract cannot drift: a contract change means regenerating this file.

## Rules every route follows

1. **Request ID** middleware tags the request; every log line carries it (see `errors-and-logs.md`).
2. **Loopback nonce guard**: header `X-DKBT-Nonce` (security scheme `LoopbackNonce`), single-use per run; missing or wrong → `401 authRequired`. Exempt only on the two OAuth browser redirects (`/gmail/connect`, `/auth/google/callback`). Mechanics live in the Security Plan (SEC-15/SEC-18), never restated here.
3. **Idempotency-Key** (UUID v4) required on every POST and PATCH write; same key + same body replays the first answer; same key + different body is refused (shared-conventions `idempotency_key`).
4. **Schema check**: the body and query are validated against the contract models before the controller runs; failure → `400 validationError` with field errors.
5. **Rate group**: an operation that lists `429` checks its rate-group cooldown (SEC-18) before calling the service.
6. The controller only maps HTTP ↔ service call; no business rule and no SQL in a controller. Answers go through the **Response mapper** (JSON camelCase; errors as `application/problem+json`).

Columns: **Checks** = N nonce · I Idempotency-Key · V schema check · RL rate group. **Service** = the service-layer function called (see `service-layer-plan.md`). **Gateway** = outside call made by that service, if any.

## dashboard · `backend/src/features/dashboard/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/` | `getDashboard` | N V RL | `dashboard_service.get_dashboard` | — | 200, 401, 429, 500 |

## watchlist · `backend/src/features/watchlist/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/bonds` | `getBonds` | N V RL | `watchlist_service.get_bonds` | — | 200, 400, 401, 429, 500 |
| POST | `/bonds` | `createBond` | N I V | `watchlist_service.create_bond` | — | 201, 400, 401, 409, 500 |
| DELETE | `/bonds/{bondId}` | `deleteWatchBond` | N V | `watchlist_service.delete_watch_bond` | — | 204, 401, 404, 409, 500 |
| POST | `/bonds/{bondId}/move` | `moveBond` | N I V RL | `watchlist_service.move_bond` | Source gateways (Data Sources, DS-03..05) | 200, 400, 401, 404, 409, 429, 500, 502 |
| GET | `/facts/{isin}` | `getBondFacts` | N V RL | `watchlist_service.get_bond_facts` | — | 200, 401, 404, 429, 500 |
| GET | `/facts` | `browseFacts` | N V RL | `watchlist_service.browse_facts` | — | 200, 400, 401, 429, 500 |
| GET | `/watch/lookup` | `lookupIsin` | N V RL | `watchlist_service.lookup_isin` | Source gateways (Data Sources, DS-03..05) | 200, 400, 401, 429, 500, 502 |
| POST | `/watch/lookup/applied` | `applyLookup` | N I V RL | `watchlist_service.apply_lookup` | Source gateways (Data Sources, DS-03..05) | 200, 400, 401, 404, 429, 500, 502 |
| GET | `/watch/months` | `getWatchMonths` | N V | `watchlist_service.get_watch_months` | — | 200, 401, 500 |
| POST | `/watch/refresh` | `refreshWatchlist` | N I V RL | `watchlist_service.refresh_watchlist` | Source gateways (Data Sources, DS-03..05) | 200, 401, 429, 500, 502 |

## portfolio · `backend/src/features/portfolio/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/bonds/{bondId}` | `getBond` | N V | `portfolio_service.get_bond` | — | 200, 401, 404, 500 |
| PATCH | `/bonds/{bondId}` | `updateBond` | N I V | `portfolio_service.update_bond` | — | 200, 400, 401, 404, 500 |
| GET | `/bonds/{bondId}/detail` | `getBondDetail` | N V | `portfolio_service.get_bond_detail` | — | 200, 401, 404, 500 |
| GET | `/bonds/{bondId}/history` | `getBondHistory` | N V | `portfolio_service.get_bond_history` | — | 200, 400, 401, 404, 500 |
| POST | `/bonds/{bondId}/refresh` | `refreshBondFacts` | N I V RL | `portfolio_service.refresh_bond_facts` | Source gateways (Data Sources, DS-03..05) | 200, 401, 404, 429, 500, 502 |
| POST | `/bonds/{bondId}/listing-status` | `setListingStatus` | N I V | `portfolio_service.set_listing_status` | — | 200, 400, 401, 404, 500 |
| POST | `/bonds/{bondId}/remove-invalid` | `removeInvalidBond` | N I V | `portfolio_service.remove_invalid_bond` | — | 204, 401, 404, 500 |
| GET | `/bonds/{bondId}/payments` | `getPayments` | N V | `portfolio_service.get_payments` | — | 200, 400, 401, 404, 500 |
| POST | `/bonds/{bondId}/payments` | `createPayment` | N I V | `portfolio_service.create_payment` | — | 201, 400, 401, 409, 500 |
| PATCH | `/payments/{paymentId}` | `updatePayment` | N I V | `portfolio_service.update_payment` | — | 200, 400, 401, 404, 409, 500 |
| GET | `/portfolio/cashflow` | `getCashflowMatrix` | N V RL | `portfolio_service.get_cashflow_matrix` | — | 200, 400, 401, 429, 500 |
| GET | `/portfolio/schedule` | `getPayoutSchedule` | N V RL | `portfolio_service.get_payout_schedule` | — | 200, 400, 401, 429, 500 |

## goals · `backend/src/features/goals/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/goals` | `getGoals` | N V RL | `goals_service.get_goals` | — | 200, 400, 401, 429, 500 |
| POST | `/goals` | `createGoal` | N I V | `goals_service.create_goal` | — | 201, 400, 401, 500 |
| GET | `/goals/{goalId}` | `getGoalDetail` | N V | `goals_service.get_goal_detail` | — | 200, 401, 404, 500 |
| PATCH | `/goals/{goalId}` | `updateGoal` | N I V | `goals_service.update_goal` | — | 200, 400, 401, 404, 500 |
| POST | `/goals/{goalId}/archive` | `archiveGoal` | N I V | `goals_service.archive_goal` | — | 200, 401, 404, 500 |

## alerts · `backend/src/features/alerts/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/alerts` | `getAlerts` | N V RL | `alerts_service.get_alerts` | — | 200, 400, 401, 429, 500 |
| GET | `/alerts/{alertId}` | `getAlert` | N V | `alerts_service.get_alert` | — | 200, 401, 404, 500 |
| POST | `/alerts/{alertId}` | `dismissAlert` | N I V | `alerts_service.dismiss_alert` | — | 204, 401, 404, 500 |
| POST | `/alerts/read-all` | `markAllAlertsRead` | N I V | `alerts_service.mark_all_alerts_read` | — | 204, 401, 500 |
| POST | `/alerts/clear` | `clearAlerts` | N I V | `alerts_service.clear_alerts` | — | 204, 401, 500 |

## search · `backend/src/features/search/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/search` | `searchEntities` | N V RL | `search_service.search_entities` | Source gateways (Data Sources, DS-03..05) | 200, 400, 401, 429, 500, 502 |

## settings · `backend/src/features/settings/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/prefs` | `getPrefs` | N V RL | `settings_service.get_prefs` | — | 200, 401, 429, 500 |
| PATCH | `/prefs` | `updatePrefs` | N I V | `settings_service.update_prefs` | — | 200, 400, 401, 500 |
| POST | `/prefs/auto-fetch/consent` | `autoFetchConsent` | N I V | `settings_service.auto_fetch_consent` | — | 200, 400, 401, 500 |
| POST | `/prefs/auto-fetch/sync` | `autoFetchSync` | N I V RL | `settings_service.auto_fetch_sync` | Source gateways (Data Sources, DS-03..05) | 200, 401, 429, 500, 502 |
| POST | `/prefs/email/test` | `testEmailAlert` | N I V RL | `settings_service.test_email_alert` | Google gateway (Gmail send) | 200, 400, 401, 429, 500, 502 |

## about · `backend/src/features/about/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/about` | `getAbout` | N V RL | `about_service.get_about` | — | 200, 401, 429, 500 |
| POST | `/about/update/dismiss` | `dismissUpdate` | N I V | `about_service.dismiss_update` | — | 204, 400, 401, 500 |
| GET | `/updates` | `checkUpdates` | N V RL | `about_service.check_updates` | GitHub Releases gateway | 200, 401, 429, 500, 502 |

## sync · `backend/src/features/sync/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/sync` | `getSyncState` | N V | `sync_service.get_sync_state` | — | 200, 401, 500 |
| POST | `/sync` | `triggerSync` | N I V RL | `sync_service.trigger_sync` | Source gateways (Data Sources, DS-03..05) | 200, 401, 429, 500, 502 |

## oauth · `backend/src/features/oauth/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/gmail/connect` | `startGmailConnect` | V | `oauth_service.start_gmail_connect` | — | 302, 500 |
| GET | `/auth/google/callback` | `oauthCallback` | V | `oauth_service.oauth_callback` | — | 302, 400, 500 |
| POST | `/gmail/disconnect` | `disconnectGmail` | N I V | `oauth_service.disconnect_gmail` | Google gateway (token revoke) | 204, 401, 500, 502 |

## feedback · `backend/src/features/feedback/controller.py`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| POST | `/feedback` | `sendFeedback` | N I V | `feedback_service.send_feedback` | — | 202, 400, 401, 500 |
| POST | `/feedback/retry` | `retryFeedback` | N I V | `feedback_service.retry_feedback` | Feedback desk gateway | 204, 401, 500, 502 |

## system · `backend/src/shared/health/`

| Method | Path | operationId | Checks | Service | Gateway | Answers |
|---|---|---|---|---|---|---|
| GET | `/health` | `getHealth` | N V | `health_service.get_health` | — | 200, 401, 500 |
