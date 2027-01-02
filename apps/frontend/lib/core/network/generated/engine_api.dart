// Written by config/scripts/gen_api_client.py from contracts/openapi.yaml: do not edit.
// dart format off
import 'package:app/core/network/api_client.dart';

const contractVersion = '0.10.0-dev.10+portfolio-and-goals';

/// All operations of the engine.
class EngineApi {
  const EngineApi(this._client);

  final ApiClient _client;

  /// Dashboard summary: counts, alerts badge, top holding header, recent alerts
  Future<Answer<DashboardSummary>> getDashboard({String? fy, String? month}) => _client.send('GET', '/', Wait.read, query: {'fy': fy, 'month': month}, operation: 'getDashboard', read: (json, etag) => Answer(DashboardSummary.fromJson(json as Map<String, dynamic>), etag: etag));

  /// List bonds filtered by view/status/text with privacy-aware fields + chip counts
  Future<Answer<GetBondsAnswer>> getBonds({WatchState? view, BondStatus? status, GetBondsGroup? group, WatchSort? sort, String? q, String? cursor, int? limit}) => _client.send('GET', '/bonds', Wait.read, query: {'view': view?.wire, 'status': status?.wire, 'group': group?.wire, 'sort': sort?.wire, 'q': q, 'cursor': cursor, 'limit': limit}, operation: 'getBonds', read: (json, etag) => Answer(GetBondsAnswer.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Add a bond to the Watchlist; 409 with a refusal when the company rule, an ended bond, an empty box or an unconfirmed risk stands in the way (FEAT-011, FEAT-021, DBC-01)
  Future<Answer<Bond>> createBond({required CreateBondRequest body, String? idempotencyKey}) => _client.send('POST', '/bonds', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'createBond', read: (json, etag) => Answer(Bond.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Bond detail (facts + audit line)
  Future<Answer<Bond>> getBond({required String bondId}) => _client.send('GET', '/bonds/${Uri.encodeComponent(bondId)}', Wait.read, operation: 'getBond', read: (json, etag) => Answer(Bond.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Edit target parameters on a bond position (WL-F2 Edit target; partial — send only changed fields)
  Future<Answer<Bond>> updateBond({required String bondId, required String? ifMatch, required UpdateBondRequest body, String? idempotencyKey}) => _client.send('PATCH', '/bonds/${Uri.encodeComponent(bondId)}', Wait.save, ifMatch: ifMatch, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'updateBond', read: (json, etag) => Answer(Bond.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Remove a WATCHING bond via guarded 4-step flow (type-ISIN + hold-2s, FEAT-034..037); held bonds never deleted -> 409 (FEAT-037, SEC-16/Q-DELETE)
  Future<void> deleteWatchBond({required String bondId}) => _client.send('DELETE', '/bonds/${Uri.encodeComponent(bondId)}', Wait.save, operation: 'deleteWatchBond', read: (_, _) {});

  /// Holding detail: bond + facts + returns overview + rating audit + payout + receipts + mini-ledger (FEAT-101..105, PF-D2..D5, DB-D2..D4)
  Future<Answer<BondDetail>> getBondDetail({required String bondId}) => _client.send('GET', '/bonds/${Uri.encodeComponent(bondId)}/detail', Wait.read, operation: 'getBondDetail', read: (json, etag) => Answer(BondDetail.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Change history for a bond position (View history on the locked watchlist/portfolio boards)
  Future<Answer<BondHistoryPage>> getBondHistory({required String bondId, String? cursor, int? limit}) => _client.send('GET', '/bonds/${Uri.encodeComponent(bondId)}/history', Wait.read, query: {'cursor': cursor, 'limit': limit}, operation: 'getBondHistory', read: (json, etag) => Answer(BondHistoryPage.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Depository fetch for one ISIN — keep last-known on failure (FEAT-114 / PF-X1)
  Future<Answer<SyncResult>> refreshBondFacts({required String bondId, String? idempotencyKey}) => _client.send('POST', '/bonds/${Uri.encodeComponent(bondId)}/refresh', Wait.fetch, idempotencyKey: idempotencyKey, operation: 'refreshBondFacts', read: (json, etag) => Answer(SyncResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Update listing status (listed|unlisted|unknown) — deprecated
  Future<Answer<Bond>> setListingStatus({required String bondId, required SetListingStatusRequest body, String? idempotencyKey}) => _client.send('POST', '/bonds/${Uri.encodeComponent(bondId)}/listing-status', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'setListingStatus', read: (json, etag) => Answer(Bond.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Remove an invalid candidate row (portfolio invalid remove)
  Future<void> removeInvalidBond({required String bondId, String? idempotencyKey}) => _client.send('POST', '/bonds/${Uri.encodeComponent(bondId)}/remove-invalid', Wait.save, idempotencyKey: idempotencyKey, operation: 'removeInvalidBond', read: (_, _) {});

  /// Confirm move of a watch candidate to held and save the old payouts in one step
  Future<Answer<Bond>> moveBond({required String bondId, required MoveBondRequest body, String? idempotencyKey}) => _client.send('POST', '/bonds/${Uri.encodeComponent(bondId)}/move', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'moveBond', read: (json, etag) => Answer(Bond.fromJson(json as Map<String, dynamic>), etag: etag));

  /// The payouts that the owner should have got since the purchase, before the Move
  Future<Answer<PlannedPayouts>> getPlannedPayouts({required String bondId, required String purchaseDate, required int quantity, int? creditDay}) => _client.send('GET', '/bonds/${Uri.encodeComponent(bondId)}/planned-payouts', Wait.read, query: {'purchaseDate': purchaseDate, 'quantity': quantity, 'creditDay': creditDay}, operation: 'getPlannedPayouts', read: (json, etag) => Answer(PlannedPayouts.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Link a holding to a goal, once
  Future<Answer<Bond>> linkGoal({required String bondId, required LinkGoalRequest body, String? idempotencyKey}) => _client.send('POST', '/bonds/${Uri.encodeComponent(bondId)}/goal', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'linkGoal', read: (json, etag) => Answer(Bond.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Read-only reference facts for an ISIN (bond_master cache)
  Future<Answer<BondMaster>> getBondFacts({required String isin}) => _client.send('GET', '/facts/${Uri.encodeComponent(isin)}', Wait.read, operation: 'getBondFacts', read: (json, etag) => Answer(BondMaster.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Paginated browse of the local NSDL depository bond-master facts (FEAT-029 Browse NSDL Depository List)
  Future<Answer<BrowseFactsAnswer>> browseFacts({String? q, String? cursor, int? limit}) => _client.send('GET', '/facts', Wait.read, query: {'q': q, 'cursor': cursor, 'limit': limit}, operation: 'browseFacts', read: (json, etag) => Answer(BrowseFactsAnswer.fromJson(json as Map<String, dynamic>), etag: etag));

  /// 12-character ISIN lookup + fetch with four states (FEAT-009/010/012, WL-C2/C3)
  Future<Answer<IsinLookup>> lookupIsin({required String isin}) => _client.send('GET', '/watch/lookup', Wait.fetch, query: {'isin': isin}, operation: 'lookupIsin', read: (json, etag) => Answer(IsinLookup.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Apply fetched identity onto the form — ISIN becomes locked chip (FEAT-012)
  Future<Answer<IsinLookup>> applyLookup({required ApplyLookupRequest body, String? idempotencyKey}) => _client.send('POST', '/watch/lookup/applied', Wait.fetch, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'applyLookup', read: (json, etag) => Answer(IsinLookup.fromJson(json as Map<String, dynamic>), etag: etag));

  /// One watched bond with the stored facts of the websites, for Details and Edit target (FEAT-026, FEAT-035)
  Future<Answer<WatchDetail>> getWatchDetail({required String bondId}) => _client.send('GET', '/watch/bonds/${Uri.encodeComponent(bondId)}', Wait.read, operation: 'getWatchDetail', read: (json, etag) => Answer(WatchDetail.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Months left, interest payments left and next interest of the bond in the form (ILF-10, FEAT-247)
  Future<Answer<PayoutPlan>> getWatchMonths({required String isin, PayoutCycle? payoutCycle, String? maturityDate, bool? noEndDate, int? creditDay, double? couponPercent}) => _client.send('GET', '/watch/months', Wait.read, query: {'isin': isin, 'payoutCycle': payoutCycle?.wire, 'maturityDate': maturityDate, 'noEndDate': noEndDate, 'creditDay': creditDay, 'couponPercent': couponPercent}, operation: 'getWatchMonths', read: (json, etag) => Answer(PayoutPlan.fromJson(json as Map<String, dynamic>), etag: etag));

  /// How often one bond was traded on NSE, and how far the reading of the day files is (LIQ-01 to LIQ-04, FEAT-248)
  Future<Answer<Liquidity>> getLiquidity({required String isin}) => _client.send('GET', '/watch/liquidity', Wait.read, query: {'isin': isin}, operation: 'getLiquidity', read: (json, etag) => Answer(Liquidity.fromJson(json as Map<String, dynamic>), etag: etag));

  /// The owner opened the Details of a bond with new details (FE-D-51)
  Future<void> markChangesSeen({required String bondId, String? idempotencyKey}) => _client.send('POST', '/watch/bonds/${Uri.encodeComponent(bondId)}/seen', Wait.save, idempotencyKey: idempotencyKey, operation: 'markChangesSeen', read: (_, _) {});

  /// Keep the order of the Watchlist that the owner chose (FE-D-42)
  Future<void> setWatchSort({required SetWatchSortRequest body, String? idempotencyKey}) => _client.send('POST', '/watch/sort', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'setWatchSort', read: (_, _) {});

  /// Start a Sync of all watched bonds; getSyncState follows it (FEAT-047)
  Future<Answer<SyncResult>> refreshWatchlist({String? idempotencyKey}) => _client.send('POST', '/watch/refresh', Wait.fetch, idempotencyKey: idempotencyKey, operation: 'refreshWatchlist', read: (json, etag) => Answer(SyncResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Payment ledger rows for a bond
  Future<Answer<GetPaymentsAnswer>> getPayments({required String bondId, String? cursor, int? limit}) => _client.send('GET', '/bonds/${Uri.encodeComponent(bondId)}/payments', Wait.read, query: {'cursor': cursor, 'limit': limit}, operation: 'getPayments', read: (json, etag) => Answer(GetPaymentsAnswer.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Log a payout — one row per (bond, month); double-tap posts exactly one (FEAT-118)
  Future<Answer<Payment>> createPayment({required String bondId, required CreatePaymentRequest body, String? idempotencyKey}) => _client.send('POST', '/bonds/${Uri.encodeComponent(bondId)}/payments', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'createPayment', read: (json, etag) => Answer(Payment.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Edit a ledger row (month unique per bond)
  Future<Answer<Payment>> updatePayment({required String paymentId, required UpdatePaymentRequest body, String? ifMatch, String? idempotencyKey}) => _client.send('PATCH', '/payments/${Uri.encodeComponent(paymentId)}', Wait.save, ifMatch: ifMatch, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'updatePayment', read: (json, etag) => Answer(Payment.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Cashflow Matrix for a calendar year: issuer/ISIN rows × month columns with cell states and TOTAL INFLOW row (PF-P1..P5, FEAT-095/096/098)
  Future<Answer<PortfolioCashflowMatrix>> getCashflowMatrix({String? cy}) => _client.send('GET', '/portfolio/cashflow', Wait.read, query: {'cy': cy}, operation: 'getCashflowMatrix', read: (json, etag) => Answer(PortfolioCashflowMatrix.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Complete payout schedule for the View Complete Schedule link (DB-C5, FEAT-141): every scheduled/paid row across holdings, chronological
  Future<Answer<PayoutSchedulePage>> getPayoutSchedule({String? cy, String? cursor, int? limit}) => _client.send('GET', '/portfolio/schedule', Wait.read, query: {'cy': cy, 'cursor': cursor, 'limit': limit}, operation: 'getPayoutSchedule', read: (json, etag) => Answer(PayoutSchedulePage.fromJson(json as Map<String, dynamic>), etag: etag));

  /// List goals (status-priority order by default)
  Future<Answer<GetGoalsAnswer>> getGoals({GetGoalsSort? sort, String? cursor, int? limit}) => _client.send('GET', '/goals', Wait.read, query: {'sort': sort?.wire, 'cursor': cursor, 'limit': limit}, operation: 'getGoals', read: (json, etag) => Answer(GetGoalsAnswer.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Create goal — client sends dates; server derives totalMonths (GL-14) and targetAmount (GL-15, read-only)
  Future<Answer<Goal>> createGoal({required CreateGoalRequest body, String? idempotencyKey}) => _client.send('POST', '/goals', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'createGoal', read: (json, etag) => Answer(Goal.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Goal detail: month-wise derivation table + totals + linked bonds (GL-06, GL-19..GL-22, FEAT-053)
  Future<Answer<GoalDetail>> getGoalDetail({required String goalId}) => _client.send('GET', '/goals/${Uri.encodeComponent(goalId)}', Wait.read, operation: 'getGoalDetail', read: (json, etag) => Answer(GoalDetail.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Edit goal fields (derived fields ignored server-side)
  Future<Answer<Goal>> updateGoal({required String goalId, required UpdateGoalRequest body, String? ifMatch, String? idempotencyKey}) => _client.send('PATCH', '/goals/${Uri.encodeComponent(goalId)}', Wait.save, ifMatch: ifMatch, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'updateGoal', read: (json, etag) => Answer(Goal.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Archive goal (GL-23: portfolio and linked bonds NEVER affected). Hard-delete endpoint DEFERRED pending Q-DELETE decision.
  Future<Answer<Goal>> archiveGoal({required String goalId, String? idempotencyKey}) => _client.send('POST', '/goals/${Uri.encodeComponent(goalId)}/archive', Wait.save, idempotencyKey: idempotencyKey, operation: 'archiveGoal', read: (json, etag) => Answer(Goal.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Bring an archived goal back (Undo of Archive)
  Future<Answer<Goal>> restoreGoal({required String goalId, String? idempotencyKey}) => _client.send('POST', '/goals/${Uri.encodeComponent(goalId)}/restore', Wait.save, idempotencyKey: idempotencyKey, operation: 'restoreGoal', read: (json, etag) => Answer(Goal.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Alerts feed ordered by severity: Danger > Mismatch > Reminder (AL-L2) with filter chips + counts
  Future<Answer<GetAlertsAnswer>> getAlerts({AlertSeverity? severity, String? cursor, int? limit}) => _client.send('GET', '/alerts', Wait.read, query: {'severity': severity?.wire, 'cursor': cursor, 'limit': limit}, operation: 'getAlerts', read: (json, etag) => Answer(GetAlertsAnswer.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Advisory detail card (FEAT-181)
  Future<Answer<Alert>> getAlert({required String alertId}) => _client.send('GET', '/alerts/${Uri.encodeComponent(alertId)}', Wait.read, operation: 'getAlert', read: (json, etag) => Answer(Alert.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Dismiss this alert card (FEAT-178)
  Future<void> dismissAlert({required String alertId, String? idempotencyKey}) => _client.send('POST', '/alerts/${Uri.encodeComponent(alertId)}', Wait.save, idempotencyKey: idempotencyKey, operation: 'dismissAlert', read: (_, _) {});

  /// Mark all alerts read
  Future<void> markAllAlertsRead({String? idempotencyKey}) => _client.send('POST', '/alerts/read-all', Wait.save, idempotencyKey: idempotencyKey, operation: 'markAllAlertsRead', read: (_, _) {});

  /// Clear feed via watermark — rows kept, cleared-through timestamp advances (legacy semantics)
  Future<void> clearAlerts({String? idempotencyKey}) => _client.send('POST', '/alerts/clear', Wait.save, idempotencyKey: idempotencyKey, operation: 'clearAlerts', read: (_, _) {});

  /// Multi-entity local search; exact 12-character ISIN enables direct fetch (SE-N1/N3)
  Future<Answer<SearchPage>> searchEntities({required String q, SearchEntitiesScope? scope, String? cursor, int? limit}) => _client.send('GET', '/search', Wait.fetch, query: {'q': q, 'scope': scope?.wire, 'cursor': cursor, 'limit': limit}, operation: 'searchEntities', read: (json, etag) => Answer(SearchPage.fromJson(json as Map<String, dynamic>), etag: etag));

  /// App + alert prefs snapshot
  Future<Answer<Prefs>> getPrefs() => _client.send('GET', '/prefs', Wait.read, operation: 'getPrefs', read: (json, etag) => Answer(Prefs.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Update prefs (auto-fetch fields locked while COMING SOON — ST-D2)
  Future<Answer<Prefs>> updatePrefs({required UpdatePrefsRequest body, String? ifMatch, String? idempotencyKey}) => _client.send('PATCH', '/prefs', Wait.save, ifMatch: ifMatch, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'updatePrefs', read: (json, etag) => Answer(Prefs.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Auto-fetch consent — COMING SOON, controls disabled (ST-D2, FEAT-164)
  Future<Answer<Prefs>> autoFetchConsent({required AutoFetchConsentRequest body, String? idempotencyKey}) => _client.send('POST', '/prefs/auto-fetch/consent', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'autoFetchConsent', read: (json, etag) => Answer(Prefs.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Trigger auto-fetch cycle — COMING SOON (ST-D2)
  Future<Answer<SyncResult>> autoFetchSync({String? idempotencyKey}) => _client.send('POST', '/prefs/auto-fetch/sync', Wait.fetch, idempotencyKey: idempotencyKey, operation: 'autoFetchSync', read: (json, etag) => Answer(SyncResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Send test alert email (only when emailAlert configured)
  Future<Answer<EMailTestResult>> testEmailAlert({String? idempotencyKey}) => _client.send('POST', '/prefs/email/test', Wait.fetch, idempotencyKey: idempotencyKey, operation: 'testEmailAlert', read: (json, etag) => Answer(EMailTestResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// About payload: version + update modal data (FEAT-205/213)
  Future<Answer<About>> getAbout() => _client.send('GET', '/about', Wait.read, operation: 'getAbout', read: (json, etag) => Answer(About.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Dismiss update modal — Later or Remind me tomorrow (FEAT-213, AB-U3)
  Future<void> dismissUpdate({String? idempotencyKey, DismissUpdateRequest? body}) => _client.send('POST', '/about/update/dismiss', Wait.save, idempotencyKey: idempotencyKey, body: body?.toJson(), operation: 'dismissUpdate', read: (_, _) {});

  /// Check GitHub Releases for a newer version (IF-EXT-003; 24h cadence SEC-18)
  Future<Answer<About>> checkUpdates() => _client.send('GET', '/updates', Wait.fetch, operation: 'checkUpdates', read: (json, etag) => Answer(About.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Persisted sync state for the top-bar cluster at cold start: last-fetched label + failure red (AF-A3..A5, FEAT-219/220)
  Future<Answer<SyncResult>> getSyncState() => _client.send('GET', '/sync', Wait.read, operation: 'getSyncState', read: (json, etag) => Answer(SyncResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Manual sync — spin until done/error; cooldown wait message; red until next success (FEAT-047/087/123/219/220)
  Future<Answer<SyncResult>> triggerSync({String? idempotencyKey}) => _client.send('POST', '/sync', Wait.fetch, idempotencyKey: idempotencyKey, operation: 'triggerSync', read: (json, etag) => Answer(SyncResult.fromJson(json as Map<String, dynamic>), etag: etag));

  // startGmailConnect is opened in the browser, not called by the app.

  // oauthCallback is opened in the browser, not called by the app.

  /// Disconnect Gmail — revokes token at Google AND clears Keystore copy (SEC-15) (OAuth access token lifetime <=60 min + rotating refresh per SEC-15)
  Future<void> disconnectGmail({String? idempotencyKey}) => _client.send('POST', '/gmail/disconnect', Wait.fetch, idempotencyKey: idempotencyKey, operation: 'disconnectGmail', read: (_, _) {});

  // startDriveConnect is opened in the browser, not called by the app.

  /// Disconnect Google Drive — revokes token at Google AND clears Keystore copy (SEC-15) (OAuth access token lifetime <=60 min + rotating refresh per SEC-15)
  Future<void> disconnectDrive({String? idempotencyKey}) => _client.send('POST', '/drive/disconnect', Wait.fetch, idempotencyKey: idempotencyKey, operation: 'disconnectDrive', read: (_, _) {});

  /// List the backups in the owner's Drive
  Future<Answer<BackupList>> listBackups() => _client.send('GET', '/backups', Wait.fetch, operation: 'listBackups', read: (json, etag) => Answer(BackupList.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Back up now, or the daily automatic backup
  Future<Answer<BackupResult>> createBackup({required CreateBackupRequest body, String? idempotencyKey}) => _client.send('POST', '/backups', Wait.backup, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'createBackup', read: (json, etag) => Answer(BackupResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Restore a backup (only in an empty app, first start after an installation)
  Future<Answer<RestoreResult>> restoreBackup({required String backupId, required RestoreBackupRequest body, String? idempotencyKey}) => _client.send('POST', '/backups/${Uri.encodeComponent(backupId)}/restore', Wait.backup, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'restoreBackup', read: (json, etag) => Answer(RestoreResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Turn the extra lock on, or change its password
  Future<Answer<BackupResult>> setExtraLock({required SetExtraLockRequest body, String? idempotencyKey}) => _client.send('POST', '/backups/extra-lock', Wait.backup, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'setExtraLock', read: (json, etag) => Answer(BackupResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Turn the extra lock off
  Future<Answer<BackupResult>> removeExtraLock({String? idempotencyKey}) => _client.send('POST', '/backups/extra-lock/remove', Wait.backup, idempotencyKey: idempotencyKey, operation: 'removeExtraLock', read: (json, etag) => Answer(BackupResult.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Check that the owner still knows the password
  Future<Answer<ExtraLockCheck>> checkExtraLock({required CheckExtraLockRequest body, String? idempotencyKey}) => _client.send('POST', '/backups/extra-lock/check', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'checkExtraLock', read: (json, etag) => Answer(ExtraLockCheck.fromJson(json as Map<String, dynamic>), etag: etag));

  /// Send feedback (email or github route; outbox holds on failure)
  Future<void> sendFeedback({required SendFeedbackRequest body, String? idempotencyKey}) => _client.send('POST', '/feedback', Wait.save, idempotencyKey: idempotencyKey, body: body.toJson(), operation: 'sendFeedback', read: (_, _) {});

  /// Retry pending outbox feedback
  Future<void> retryFeedback({String? idempotencyKey}) => _client.send('POST', '/feedback/retry', Wait.fetch, idempotencyKey: idempotencyKey, operation: 'retryFeedback', read: (_, _) {});

  /// Liveness probe — process up and serving (infrastructure; no FI feature)
  Future<Answer<GetHealthAnswer>> getHealth() => _client.send('GET', '/health', Wait.read, operation: 'getHealth', read: (json, etag) => Answer(GetHealthAnswer.fromJson(json as Map<String, dynamic>), etag: etag));
}

class About {
  const About({required this.version, required this.tagline, required this.verifiedStable, required this.updateAvailable, required this.checkStatus, required this.lastCheckedAt, required this.latestVersion, required this.releaseNotesLabel, required this.releaseNotesUrl, required this.releaseNotesBody, required this.sourceUrl, required this.feedbackDeskSla, required this.license, required this.updateDismissed, required this.remindTomorrowAt, required this.storageInformation, required this.downloadUrl});

  factory About.fromJson(Map<String, dynamic> json) => About(
        version: json['version'] as String,
        tagline: json['tagline'] == null ? null : json['tagline'] as String,
        verifiedStable: json['verifiedStable'] == null ? null : json['verifiedStable'] as bool,
        updateAvailable: json['updateAvailable'] as bool,
        checkStatus: json['checkStatus'] == null ? null : AboutCheckStatus.parse(json['checkStatus']),
        lastCheckedAt: json['lastCheckedAt'] == null ? null : json['lastCheckedAt'] as String,
        latestVersion: json['latestVersion'] == null ? null : json['latestVersion'] as String,
        releaseNotesLabel: json['releaseNotesLabel'] == null ? null : json['releaseNotesLabel'] as String,
        releaseNotesUrl: json['releaseNotesUrl'] == null ? null : json['releaseNotesUrl'] as String,
        releaseNotesBody: json['releaseNotesBody'] == null ? null : json['releaseNotesBody'] as String,
        sourceUrl: json['sourceUrl'] == null ? null : json['sourceUrl'] as String,
        feedbackDeskSla: json['feedbackDeskSla'] == null ? null : json['feedbackDeskSla'] as String,
        license: json['license'] == null ? null : json['license'] as String,
        updateDismissed: json['updateDismissed'] as bool,
        remindTomorrowAt: json['remindTomorrowAt'] == null ? null : json['remindTomorrowAt'] as String,
        storageInformation: json['storageInformation'] == null ? null : json['storageInformation'] as String,
        downloadUrl: json['downloadUrl'] == null ? null : json['downloadUrl'] as String,
      );

  final String version;
  final String? tagline;
  final bool? verifiedStable;
  final bool updateAvailable;
  final AboutCheckStatus? checkStatus;
  final String? lastCheckedAt;
  final String? latestVersion;
  final String? releaseNotesLabel;
  final String? releaseNotesUrl;
  final String? releaseNotesBody;
  final String? sourceUrl;
  final String? feedbackDeskSla;
  final String? license;
  final bool updateDismissed;
  final String? remindTomorrowAt;
  final String? storageInformation;
  final String? downloadUrl;

  Map<String, dynamic> toJson() => {
        'version': version,
        'tagline': tagline,
        'verifiedStable': verifiedStable,
        'updateAvailable': updateAvailable,
        'checkStatus': checkStatus == null ? null : checkStatus!.wire,
        'lastCheckedAt': lastCheckedAt,
        'latestVersion': latestVersion,
        'releaseNotesLabel': releaseNotesLabel,
        'releaseNotesUrl': releaseNotesUrl,
        'releaseNotesBody': releaseNotesBody,
        'sourceUrl': sourceUrl,
        'feedbackDeskSla': feedbackDeskSla,
        'license': license,
        'updateDismissed': updateDismissed,
        'remindTomorrowAt': remindTomorrowAt,
        'storageInformation': storageInformation,
        'downloadUrl': downloadUrl,
      };
}

enum AboutCheckStatus {
  notChecked('notChecked'),
  upToDate('upToDate'),
  updateAvailable('updateAvailable'),
  error('error'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const AboutCheckStatus(this.wire);
  final String wire;
  static AboutCheckStatus parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class Alert {
  const Alert({required this.id, required this.createdAt, required this.severity, required this.title, required this.body, required this.message, required this.bondId, required this.action, required this.read, required this.direction, required this.ratingChange});

  factory Alert.fromJson(Map<String, dynamic> json) => Alert(
        id: json['id'] as String,
        createdAt: json['createdAt'] as String,
        severity: AlertSeverity.parse(json['severity']),
        title: json['title'] == null ? null : json['title'] as String,
        body: json['body'] == null ? null : json['body'] as String,
        message: json['message'] as String,
        bondId: json['bondId'] == null ? null : json['bondId'] as String,
        action: json['action'] == null ? null : AlertAction.parse(json['action']),
        read: json['read'] as bool,
        direction: json['direction'] == null ? null : AlertDirection.parse(json['direction']),
        ratingChange: json['ratingChange'] == null ? null : AlertRatingChange.fromJson(json['ratingChange'] as Map<String, dynamic>),
      );

  final String id;
  final String createdAt;
  final AlertSeverity severity;
  final String? title;
  final String? body;
  final String message;
  final String? bondId;
  final AlertAction? action;
  final bool read;
  final AlertDirection? direction;
  final AlertRatingChange? ratingChange;

  Map<String, dynamic> toJson() => {
        'id': id,
        'createdAt': createdAt,
        'severity': severity.wire,
        'title': title,
        'body': body,
        'message': message,
        'bondId': bondId,
        'action': action == null ? null : action!.wire,
        'read': read,
        'direction': direction == null ? null : direction!.wire,
        'ratingChange': ratingChange == null ? null : ratingChange!.toJson(),
      };
}

enum AlertAction {
  dismiss('dismiss'),
  open('open'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const AlertAction(this.wire);
  final String wire;
  static AlertAction parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum AlertDirection {
  upgrade('upgrade'),
  downgrade('downgrade'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const AlertDirection(this.wire);
  final String wire;
  static AlertDirection parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class AlertRatingChange {
  const AlertRatingChange({required this.isin, required this.company, required this.agency, required this.agencyName, required this.signal, required this.from, required this.to, required this.on});

  factory AlertRatingChange.fromJson(Map<String, dynamic> json) => AlertRatingChange(
        isin: json['isin'] as String,
        company: json['company'] == null ? null : json['company'] as String,
        agency: RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        signal: AlertRatingChangeSignal.parse(json['signal']),
        from: json['from'] == null ? null : json['from'] as String,
        to: json['to'] == null ? null : json['to'] as String,
        on: json['on'] == null ? null : json['on'] as String,
      );

  final String isin;
  final String? company;
  final RatingAgency agency;
  final String? agencyName;
  final AlertRatingChangeSignal signal;
  final String? from;
  final String? to;
  final String? on;

  Map<String, dynamic> toJson() => {
        'isin': isin,
        'company': company,
        'agency': agency.wire,
        'agencyName': agencyName,
        'signal': signal.wire,
        'from': from,
        'to': to,
        'on': on,
      };
}

enum AlertRatingChangeSignal {
  lowered('lowered'),
  belowFirst('belowFirst'),
  raised('raised'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const AlertRatingChangeSignal(this.wire);
  final String wire;
  static AlertRatingChangeSignal parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum AlertSeverity {
  danger('Danger'),
  mismatch('Mismatch'),
  reminder('Reminder'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const AlertSeverity(this.wire);
  final String wire;
  static AlertSeverity parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class ApplyLookupRequest {
  const ApplyLookupRequest({required this.isin});

  factory ApplyLookupRequest.fromJson(Map<String, dynamic> json) => ApplyLookupRequest(
        isin: json['isin'] as String,
      );

  final String isin;

  Map<String, dynamic> toJson() => {
        'isin': isin,
      };
}

class AutoFetchConsentRequest {
  const AutoFetchConsentRequest({required this.consent});

  factory AutoFetchConsentRequest.fromJson(Map<String, dynamic> json) => AutoFetchConsentRequest(
        consent: json['consent'] as bool,
      );

  final bool consent;

  Map<String, dynamic> toJson() => {
        'consent': consent,
      };
}

class Backup {
  const Backup({required this.backupId, required this.createdAt, required this.appVersion, required this.hasExtraLock, required this.isRestorable});

  factory Backup.fromJson(Map<String, dynamic> json) => Backup(
        backupId: json['backupId'] as String,
        createdAt: json['createdAt'] as String,
        appVersion: json['appVersion'] as String,
        hasExtraLock: json['hasExtraLock'] as bool,
        isRestorable: json['isRestorable'] as bool,
      );

  final String backupId;
  final String createdAt;
  final String appVersion;
  final bool hasExtraLock;
  final bool isRestorable;

  Map<String, dynamic> toJson() => {
        'backupId': backupId,
        'createdAt': createdAt,
        'appVersion': appVersion,
        'hasExtraLock': hasExtraLock,
        'isRestorable': isRestorable,
      };
}

class BackupList {
  const BackupList({required this.backups});

  factory BackupList.fromJson(Map<String, dynamic> json) => BackupList(
        backups: [for (final x in json['backups'] as List<dynamic>) Backup.fromJson(x as Map<String, dynamic>)],
      );

  final List<Backup> backups;

  Map<String, dynamic> toJson() => {
        'backups': [for (final x in backups) x.toJson()],
      };
}

class BackupResult {
  const BackupResult({required this.made, required this.backup});

  factory BackupResult.fromJson(Map<String, dynamic> json) => BackupResult(
        made: json['made'] as bool,
        backup: json['backup'] == null ? null : Backup.fromJson(json['backup'] as Map<String, dynamic>),
      );

  final bool made;
  final Backup? backup;

  Map<String, dynamic> toJson() => {
        'made': made,
        'backup': backup == null ? null : backup!.toJson(),
      };
}

class Bond {
  const Bond({required this.id, required this.isin, required this.series, required this.exchange, required this.payoutBlock, required this.company, required this.name, required this.amount, required this.watchState, required this.status, this.dangerReason, required this.creditDay, required this.listingStatus, required this.createdAt, required this.startDate, required this.endDate, required this.tenureMonths, required this.maturity, required this.maturityDate, required this.faceValue, required this.rating, required this.agency, required this.couponPercent, required this.expectedYieldPercent, required this.payoutCycle, required this.issuerType, required this.secured, required this.broker, required this.purchaseDate, required this.goalId, required this.sourceNote, required this.qty, required this.brokerRef, required this.interestPayout, required this.updatedAt, required this.fieldSources, required this.companyKey, required this.agencyName, required this.unrated, required this.noEndDate, required this.daysToMaturity, required this.payoutPlan, required this.liquidityGrade, required this.missing, required this.hasNewDetails, required this.ownValues, this.goalName, this.payoutsDue, this.ratingLowered});

  factory Bond.fromJson(Map<String, dynamic> json) => Bond(
        id: json['id'] as String,
        isin: json['isin'] as String,
        series: json['series'] == null ? null : json['series'] as String,
        exchange: json['exchange'] == null ? null : json['exchange'] as String,
        payoutBlock: json['payoutBlock'] == null ? null : BondPayoutBlock.fromJson(json['payoutBlock'] as Map<String, dynamic>),
        company: json['company'] as String,
        name: json['name'] as String,
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
        watchState: WatchState.parse(json['watchState']),
        status: BondStatus.parse(json['status']),
        dangerReason: !json.containsKey('dangerReason') ? null : Sent(json['dangerReason'] == null ? null : DangerReason.parse(json['dangerReason'])),
        creditDay: json['creditDay'] == null ? null : json['creditDay'] as int,
        listingStatus: ListingStatus.parse(json['listingStatus']),
        createdAt: json['createdAt'] as String,
        startDate: json['startDate'] == null ? null : json['startDate'] as String,
        endDate: json['endDate'] == null ? null : json['endDate'] as String,
        tenureMonths: json['tenureMonths'] == null ? null : json['tenureMonths'] as int,
        maturity: json['maturity'] == null ? null : Money.fromJson(json['maturity'] as Map<String, dynamic>),
        maturityDate: json['maturityDate'] == null ? null : json['maturityDate'] as String,
        faceValue: json['faceValue'] == null ? null : Money.fromJson(json['faceValue'] as Map<String, dynamic>),
        rating: json['rating'] == null ? null : json['rating'] as String,
        agency: json['agency'] == null ? null : RatingAgency.parse(json['agency']),
        couponPercent: json['couponPercent'] == null ? null : (json['couponPercent'] as num).toDouble(),
        expectedYieldPercent: json['expectedYieldPercent'] == null ? null : (json['expectedYieldPercent'] as num).toDouble(),
        payoutCycle: json['payoutCycle'] == null ? null : PayoutCycle.parse(json['payoutCycle']),
        issuerType: json['issuerType'] == null ? null : IssuerType.parse(json['issuerType']),
        secured: json['secured'] == null ? null : json['secured'] as bool,
        broker: json['broker'] == null ? null : json['broker'] as String,
        purchaseDate: json['purchaseDate'] == null ? null : json['purchaseDate'] as String,
        goalId: json['goalId'] == null ? null : json['goalId'] as String,
        sourceNote: json['sourceNote'] == null ? null : json['sourceNote'] as String,
        qty: json['qty'] == null ? null : json['qty'] as int,
        brokerRef: json['brokerRef'] == null ? null : json['brokerRef'] as String,
        interestPayout: json['interestPayout'] == null ? null : Money.fromJson(json['interestPayout'] as Map<String, dynamic>),
        updatedAt: json['updatedAt'] as String,
        fieldSources: json['fieldSources'] == null ? null : BondFieldSources.fromJson(json['fieldSources'] as Map<String, dynamic>),
        companyKey: json['companyKey'] as String,
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        unrated: json['unrated'] == null ? null : json['unrated'] as bool,
        noEndDate: json['noEndDate'] as bool,
        daysToMaturity: json['daysToMaturity'] == null ? null : json['daysToMaturity'] as int,
        payoutPlan: json['payoutPlan'] == null ? null : PayoutPlan.fromJson(json['payoutPlan'] as Map<String, dynamic>),
        liquidityGrade: json['liquidityGrade'] == null ? null : LiquidityGrade.parse(json['liquidityGrade']),
        missing: [for (final x in json['missing'] as List<dynamic>) NeededFact.parse(x)],
        hasNewDetails: json['hasNewDetails'] as bool,
        ownValues: json['ownValues'] == null ? null : OwnValues.fromJson(json['ownValues'] as Map<String, dynamic>),
        goalName: !json.containsKey('goalName') ? null : Sent(json['goalName'] == null ? null : json['goalName'] as String),
        payoutsDue: !json.containsKey('payoutsDue') ? null : Sent(json['payoutsDue'] == null ? null : json['payoutsDue'] as int),
        ratingLowered: !json.containsKey('ratingLowered') ? null : Sent(json['ratingLowered'] == null ? null : json['ratingLowered'] as bool),
      );

  final String id;
  final String isin;
  final String? series;
  final String? exchange;
  final BondPayoutBlock? payoutBlock;
  final String company;
  final String name;
  final Money? amount;
  final WatchState watchState;
  final BondStatus status;
  final Sent<DangerReason>? dangerReason;
  final int? creditDay;
  final ListingStatus listingStatus;
  final String createdAt;
  final String? startDate;
  final String? endDate;
  final int? tenureMonths;
  final Money? maturity;
  final String? maturityDate;
  final Money? faceValue;
  final String? rating;
  final RatingAgency? agency;
  final double? couponPercent;
  final double? expectedYieldPercent;
  final PayoutCycle? payoutCycle;
  final IssuerType? issuerType;
  final bool? secured;
  final String? broker;
  final String? purchaseDate;
  final String? goalId;
  final String? sourceNote;
  final int? qty;
  final String? brokerRef;
  final Money? interestPayout;
  final String updatedAt;
  final BondFieldSources? fieldSources;
  final String companyKey;
  final String? agencyName;
  final bool? unrated;
  final bool noEndDate;
  final int? daysToMaturity;
  final PayoutPlan? payoutPlan;
  final LiquidityGrade? liquidityGrade;
  final List<NeededFact> missing;
  final bool hasNewDetails;
  final OwnValues? ownValues;
  final Sent<String>? goalName;
  final Sent<int>? payoutsDue;
  final Sent<bool>? ratingLowered;

  Map<String, dynamic> toJson() => {
        'id': id,
        'isin': isin,
        'series': series,
        'exchange': exchange,
        'payoutBlock': payoutBlock == null ? null : payoutBlock!.toJson(),
        'company': company,
        'name': name,
        'amount': amount == null ? null : amount!.toJson(),
        'watchState': watchState.wire,
        'status': status.wire,
        if (dangerReason != null) 'dangerReason': dangerReason!.value == null ? null : dangerReason!.value!.wire,
        'creditDay': creditDay,
        'listingStatus': listingStatus.wire,
        'createdAt': createdAt,
        'startDate': startDate,
        'endDate': endDate,
        'tenureMonths': tenureMonths,
        'maturity': maturity == null ? null : maturity!.toJson(),
        'maturityDate': maturityDate,
        'faceValue': faceValue == null ? null : faceValue!.toJson(),
        'rating': rating,
        'agency': agency == null ? null : agency!.wire,
        'couponPercent': couponPercent,
        'expectedYieldPercent': expectedYieldPercent,
        'payoutCycle': payoutCycle == null ? null : payoutCycle!.wire,
        'issuerType': issuerType == null ? null : issuerType!.wire,
        'secured': secured,
        'broker': broker,
        'purchaseDate': purchaseDate,
        'goalId': goalId,
        'sourceNote': sourceNote,
        'qty': qty,
        'brokerRef': brokerRef,
        'interestPayout': interestPayout == null ? null : interestPayout!.toJson(),
        'updatedAt': updatedAt,
        'fieldSources': fieldSources == null ? null : fieldSources!.toJson(),
        'companyKey': companyKey,
        'agencyName': agencyName,
        'unrated': unrated,
        'noEndDate': noEndDate,
        'daysToMaturity': daysToMaturity,
        'payoutPlan': payoutPlan == null ? null : payoutPlan!.toJson(),
        'liquidityGrade': liquidityGrade == null ? null : liquidityGrade!.wire,
        'missing': [for (final x in missing) x.wire],
        'hasNewDetails': hasNewDetails,
        'ownValues': ownValues == null ? null : ownValues!.toJson(),
        if (goalName != null) 'goalName': goalName!.value,
        if (payoutsDue != null) 'payoutsDue': payoutsDue!.value,
        if (ratingLowered != null) 'ratingLowered': ratingLowered!.value,
      };
}

class BondAmount {
  const BondAmount({required this.amountMinor, required this.currency});

  factory BondAmount.fromJson(Map<String, dynamic> json) => BondAmount(
        amountMinor: json['amountMinor'] as int,
        currency: json['currency'] as String,
      );

  final int amountMinor;
  final String currency;

  Map<String, dynamic> toJson() => {
        'amountMinor': amountMinor,
        'currency': currency,
      };
}

class BondDetail {
  const BondDetail({required this.bond, required this.facts, required this.returnsOverview, required this.ratingAudit, required this.nextPayout, required this.recentReceipts, required this.paymentsMiniLedger, required this.payouts, required this.payoutCounts, required this.eachPayout, required this.next12Months, required this.goal, required this.ratingSincePurchase, required this.otherAgencies});

  factory BondDetail.fromJson(Map<String, dynamic> json) => BondDetail(
        bond: Bond.fromJson(json['bond'] as Map<String, dynamic>),
        facts: json['facts'] == null ? null : BondMaster.fromJson(json['facts'] as Map<String, dynamic>),
        returnsOverview: BondDetailReturnsOverview.fromJson(json['returnsOverview'] as Map<String, dynamic>),
        ratingAudit: BondDetailRatingAudit.fromJson(json['ratingAudit'] as Map<String, dynamic>),
        nextPayout: json['nextPayout'] == null ? null : BondDetailNextPayout.fromJson(json['nextPayout'] as Map<String, dynamic>),
        recentReceipts: [for (final x in json['recentReceipts'] as List<dynamic>) BondDetailRecentReceiptsItem.fromJson(x as Map<String, dynamic>)],
        paymentsMiniLedger: [for (final x in json['paymentsMiniLedger'] as List<dynamic>) BondDetailPaymentsMiniLedgerItem.fromJson(x as Map<String, dynamic>)],
        payouts: [for (final x in json['payouts'] as List<dynamic>) BondDetailPayoutsItem.fromJson(x as Map<String, dynamic>)],
        payoutCounts: BondDetailPayoutCounts.fromJson(json['payoutCounts'] as Map<String, dynamic>),
        eachPayout: json['eachPayout'] == null ? null : BondDetailEachPayout.fromJson(json['eachPayout'] as Map<String, dynamic>),
        next12Months: json['next12Months'] == null ? null : BondDetailNext12Months.fromJson(json['next12Months'] as Map<String, dynamic>),
        goal: json['goal'] == null ? null : BondDetailGoal.fromJson(json['goal'] as Map<String, dynamic>),
        ratingSincePurchase: json['ratingSincePurchase'] == null ? null : BondDetailRatingSincePurchase.fromJson(json['ratingSincePurchase'] as Map<String, dynamic>),
        otherAgencies: [for (final x in json['otherAgencies'] as List<dynamic>) BondDetailOtherAgenciesItem.fromJson(x as Map<String, dynamic>)],
      );

  final Bond bond;
  final BondMaster? facts;
  final BondDetailReturnsOverview returnsOverview;
  final BondDetailRatingAudit ratingAudit;
  final BondDetailNextPayout? nextPayout;
  final List<BondDetailRecentReceiptsItem> recentReceipts;
  final List<BondDetailPaymentsMiniLedgerItem> paymentsMiniLedger;
  final List<BondDetailPayoutsItem> payouts;
  final BondDetailPayoutCounts payoutCounts;
  final BondDetailEachPayout? eachPayout;
  final BondDetailNext12Months? next12Months;
  final BondDetailGoal? goal;
  final BondDetailRatingSincePurchase? ratingSincePurchase;
  final List<BondDetailOtherAgenciesItem> otherAgencies;

  Map<String, dynamic> toJson() => {
        'bond': bond.toJson(),
        'facts': facts == null ? null : facts!.toJson(),
        'returnsOverview': returnsOverview.toJson(),
        'ratingAudit': ratingAudit.toJson(),
        'nextPayout': nextPayout == null ? null : nextPayout!.toJson(),
        'recentReceipts': [for (final x in recentReceipts) x.toJson()],
        'paymentsMiniLedger': [for (final x in paymentsMiniLedger) x.toJson()],
        'payouts': [for (final x in payouts) x.toJson()],
        'payoutCounts': payoutCounts.toJson(),
        'eachPayout': eachPayout == null ? null : eachPayout!.toJson(),
        'next12Months': next12Months == null ? null : next12Months!.toJson(),
        'goal': goal == null ? null : goal!.toJson(),
        'ratingSincePurchase': ratingSincePurchase == null ? null : ratingSincePurchase!.toJson(),
        'otherAgencies': [for (final x in otherAgencies) x.toJson()],
      };
}

class BondDetailEachPayout {
  const BondDetailEachPayout({required this.interest, required this.tds, required this.net});

  factory BondDetailEachPayout.fromJson(Map<String, dynamic> json) => BondDetailEachPayout(
        interest: Money.fromJson(json['interest'] as Map<String, dynamic>),
        tds: Money.fromJson(json['tds'] as Map<String, dynamic>),
        net: Money.fromJson(json['net'] as Map<String, dynamic>),
      );

  final Money interest;
  final Money tds;
  final Money net;

  Map<String, dynamic> toJson() => {
        'interest': interest.toJson(),
        'tds': tds.toJson(),
        'net': net.toJson(),
      };
}

class BondDetailGoal {
  const BondDetailGoal({required this.id, required this.name, required this.savedAmount, required this.status, required this.health});

  factory BondDetailGoal.fromJson(Map<String, dynamic> json) => BondDetailGoal(
        id: json['id'] as String,
        name: json['name'] as String,
        savedAmount: Money.fromJson(json['savedAmount'] as Map<String, dynamic>),
        status: GoalStatus.parse(json['status']),
        health: json['health'] == null ? null : GoalHealth.parse(json['health']),
      );

  final String id;
  final String name;
  final Money savedAmount;
  final GoalStatus status;
  final GoalHealth? health;

  Map<String, dynamic> toJson() => {
        'id': id,
        'name': name,
        'savedAmount': savedAmount.toJson(),
        'status': status.wire,
        'health': health == null ? null : health!.wire,
      };
}

class BondDetailNext12Months {
  const BondDetailNext12Months({required this.payouts, required this.netInterest});

  factory BondDetailNext12Months.fromJson(Map<String, dynamic> json) => BondDetailNext12Months(
        payouts: json['payouts'] as int,
        netInterest: Money.fromJson(json['netInterest'] as Map<String, dynamic>),
      );

  final int payouts;
  final Money netInterest;

  Map<String, dynamic> toJson() => {
        'payouts': payouts,
        'netInterest': netInterest.toJson(),
      };
}

class BondDetailNextPayout {
  const BondDetailNextPayout({required this.date, required this.amount});

  factory BondDetailNextPayout.fromJson(Map<String, dynamic> json) => BondDetailNextPayout(
        date: json['date'] == null ? null : json['date'] as String,
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
      );

  final String? date;
  final Money? amount;

  Map<String, dynamic> toJson() => {
        'date': date,
        'amount': amount == null ? null : amount!.toJson(),
      };
}

class BondDetailOtherAgenciesItem {
  const BondDetailOtherAgenciesItem({required this.agency, required this.agencyName, required this.rating});

  factory BondDetailOtherAgenciesItem.fromJson(Map<String, dynamic> json) => BondDetailOtherAgenciesItem(
        agency: RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        rating: json['rating'] as String,
      );

  final RatingAgency agency;
  final String? agencyName;
  final String rating;

  Map<String, dynamic> toJson() => {
        'agency': agency.wire,
        'agencyName': agencyName,
        'rating': rating,
      };
}

class BondDetailPaymentsMiniLedgerItem {
  const BondDetailPaymentsMiniLedgerItem({required this.paymentId, required this.month, required this.amount, required this.status});

  factory BondDetailPaymentsMiniLedgerItem.fromJson(Map<String, dynamic> json) => BondDetailPaymentsMiniLedgerItem(
        paymentId: json['paymentId'] as String,
        month: json['month'] as String,
        amount: Money.fromJson(json['amount'] as Map<String, dynamic>),
        status: BondDetailPaymentsMiniLedgerItemStatus.parse(json['status']),
      );

  final String paymentId;
  final String month;
  final Money amount;
  final BondDetailPaymentsMiniLedgerItemStatus status;

  Map<String, dynamic> toJson() => {
        'paymentId': paymentId,
        'month': month,
        'amount': amount.toJson(),
        'status': status.wire,
      };
}

enum BondDetailPaymentsMiniLedgerItemStatus {
  scheduled('scheduled'),
  current('current'),
  paid('paid'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondDetailPaymentsMiniLedgerItemStatus(this.wire);
  final String wire;
  static BondDetailPaymentsMiniLedgerItemStatus parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class BondDetailPayoutCounts {
  const BondDetailPayoutCounts({required this.paid, required this.notForMe, required this.due, required this.scheduled, required this.total, required this.firstDueDate});

  factory BondDetailPayoutCounts.fromJson(Map<String, dynamic> json) => BondDetailPayoutCounts(
        paid: json['paid'] as int,
        notForMe: json['notForMe'] as int,
        due: json['due'] as int,
        scheduled: json['scheduled'] as int,
        total: json['total'] == null ? null : json['total'] as int,
        firstDueDate: json['firstDueDate'] == null ? null : json['firstDueDate'] as String,
      );

  final int paid;
  final int notForMe;
  final int due;
  final int scheduled;
  final int? total;
  final String? firstDueDate;

  Map<String, dynamic> toJson() => {
        'paid': paid,
        'notForMe': notForMe,
        'due': due,
        'scheduled': scheduled,
        'total': total,
        'firstDueDate': firstDueDate,
      };
}

class BondDetailPayoutsItem {
  const BondDetailPayoutsItem({required this.cycleNumber, required this.month, required this.date, required this.state, required this.amount, required this.tds, required this.scheduledGross, required this.scheduledPrincipal, required this.expectedNet, required this.paymentId});

  factory BondDetailPayoutsItem.fromJson(Map<String, dynamic> json) => BondDetailPayoutsItem(
        cycleNumber: json['cycleNumber'] == null ? null : json['cycleNumber'] as int,
        month: json['month'] as String,
        date: json['date'] as String,
        state: PayoutState.parse(json['state']),
        amount: Money.fromJson(json['amount'] as Map<String, dynamic>),
        tds: Money.fromJson(json['tds'] as Map<String, dynamic>),
        scheduledGross: json['scheduledGross'] == null ? null : Money.fromJson(json['scheduledGross'] as Map<String, dynamic>),
        scheduledPrincipal: json['scheduledPrincipal'] == null ? null : Money.fromJson(json['scheduledPrincipal'] as Map<String, dynamic>),
        expectedNet: json['expectedNet'] == null ? null : Money.fromJson(json['expectedNet'] as Map<String, dynamic>),
        paymentId: json['paymentId'] == null ? null : json['paymentId'] as String,
      );

  final int? cycleNumber;
  final String month;
  final String date;
  final PayoutState state;
  final Money amount;
  final Money tds;
  final Money? scheduledGross;
  final Money? scheduledPrincipal;
  final Money? expectedNet;
  final String? paymentId;

  Map<String, dynamic> toJson() => {
        'cycleNumber': cycleNumber,
        'month': month,
        'date': date,
        'state': state.wire,
        'amount': amount.toJson(),
        'tds': tds.toJson(),
        'scheduledGross': scheduledGross == null ? null : scheduledGross!.toJson(),
        'scheduledPrincipal': scheduledPrincipal == null ? null : scheduledPrincipal!.toJson(),
        'expectedNet': expectedNet == null ? null : expectedNet!.toJson(),
        'paymentId': paymentId,
      };
}

class BondDetailRatingAudit {
  const BondDetailRatingAudit({required this.state, required this.bondRating, required this.agencyRating, required this.note});

  factory BondDetailRatingAudit.fromJson(Map<String, dynamic> json) => BondDetailRatingAudit(
        state: BondDetailRatingAuditState.parse(json['state']),
        bondRating: json['bondRating'] == null ? null : json['bondRating'] as String,
        agencyRating: json['agencyRating'] == null ? null : json['agencyRating'] as String,
        note: json['note'] == null ? null : json['note'] as String,
      );

  final BondDetailRatingAuditState state;
  final String? bondRating;
  final String? agencyRating;
  final String? note;

  Map<String, dynamic> toJson() => {
        'state': state.wire,
        'bondRating': bondRating,
        'agencyRating': agencyRating,
        'note': note,
      };
}

enum BondDetailRatingAuditState {
  match('match'),
  mismatch('mismatch'),
  none('none'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondDetailRatingAuditState(this.wire);
  final String wire;
  static BondDetailRatingAuditState parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class BondDetailRatingSincePurchase {
  const BondDetailRatingSincePurchase({required this.agency, required this.agencyName, required this.from, required this.to, required this.changedOn});

  factory BondDetailRatingSincePurchase.fromJson(Map<String, dynamic> json) => BondDetailRatingSincePurchase(
        agency: RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        from: json['from'] as String,
        to: json['to'] as String,
        changedOn: json['changedOn'] == null ? null : json['changedOn'] as String,
      );

  final RatingAgency agency;
  final String? agencyName;
  final String from;
  final String to;
  final String? changedOn;

  Map<String, dynamic> toJson() => {
        'agency': agency.wire,
        'agencyName': agencyName,
        'from': from,
        'to': to,
        'changedOn': changedOn,
      };
}

class BondDetailRecentReceiptsItem {
  const BondDetailRecentReceiptsItem({required this.month, required this.amount});

  factory BondDetailRecentReceiptsItem.fromJson(Map<String, dynamic> json) => BondDetailRecentReceiptsItem(
        month: json['month'] as String,
        amount: Money.fromJson(json['amount'] as Map<String, dynamic>),
      );

  final String month;
  final Money amount;

  Map<String, dynamic> toJson() => {
        'month': month,
        'amount': amount.toJson(),
      };
}

class BondDetailReturnsOverview {
  const BondDetailReturnsOverview({required this.invested, required this.received, required this.percentReturned, required this.remaining, required this.xirrPercent});

  factory BondDetailReturnsOverview.fromJson(Map<String, dynamic> json) => BondDetailReturnsOverview(
        invested: Money.fromJson(json['invested'] as Map<String, dynamic>),
        received: Money.fromJson(json['received'] as Map<String, dynamic>),
        percentReturned: (json['percentReturned'] as num).toDouble(),
        remaining: Money.fromJson(json['remaining'] as Map<String, dynamic>),
        xirrPercent: json['xirrPercent'] == null ? null : (json['xirrPercent'] as num).toDouble(),
      );

  final Money invested;
  final Money received;
  final double percentReturned;
  final Money remaining;
  final double? xirrPercent;

  Map<String, dynamic> toJson() => {
        'invested': invested.toJson(),
        'received': received.toJson(),
        'percentReturned': percentReturned,
        'remaining': remaining.toJson(),
        'xirrPercent': xirrPercent,
      };
}

class BondFieldSources {
  const BondFieldSources({required this.amount, required this.couponPercent, required this.expectedYieldPercent, required this.faceValue, required this.payoutCycle, required this.qty, required this.creditDay, required this.rating});

  factory BondFieldSources.fromJson(Map<String, dynamic> json) => BondFieldSources(
        amount: json['amount'] == null ? null : BondFieldSourcesAmount.parse(json['amount']),
        couponPercent: json['couponPercent'] == null ? null : BondFieldSourcesCouponPercent.parse(json['couponPercent']),
        expectedYieldPercent: json['expectedYieldPercent'] == null ? null : BondFieldSourcesExpectedYieldPercent.parse(json['expectedYieldPercent']),
        faceValue: json['faceValue'] == null ? null : BondFieldSourcesFaceValue.parse(json['faceValue']),
        payoutCycle: json['payoutCycle'] == null ? null : BondFieldSourcesPayoutCycle.parse(json['payoutCycle']),
        qty: json['qty'] == null ? null : BondFieldSourcesQty.parse(json['qty']),
        creditDay: json['creditDay'] == null ? null : BondFieldSourcesCreditDay.parse(json['creditDay']),
        rating: json['rating'] == null ? null : BondFieldSourcesRating.parse(json['rating']),
      );

  final BondFieldSourcesAmount? amount;
  final BondFieldSourcesCouponPercent? couponPercent;
  final BondFieldSourcesExpectedYieldPercent? expectedYieldPercent;
  final BondFieldSourcesFaceValue? faceValue;
  final BondFieldSourcesPayoutCycle? payoutCycle;
  final BondFieldSourcesQty? qty;
  final BondFieldSourcesCreditDay? creditDay;
  final BondFieldSourcesRating? rating;

  Map<String, dynamic> toJson() => {
        'amount': amount == null ? null : amount!.wire,
        'couponPercent': couponPercent == null ? null : couponPercent!.wire,
        'expectedYieldPercent': expectedYieldPercent == null ? null : expectedYieldPercent!.wire,
        'faceValue': faceValue == null ? null : faceValue!.wire,
        'payoutCycle': payoutCycle == null ? null : payoutCycle!.wire,
        'qty': qty == null ? null : qty!.wire,
        'creditDay': creditDay == null ? null : creditDay!.wire,
        'rating': rating == null ? null : rating!.wire,
      };
}

enum BondFieldSourcesAmount {
  fetch('fetch'),
  user('user'),
  default_('default'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondFieldSourcesAmount(this.wire);
  final String wire;
  static BondFieldSourcesAmount parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum BondFieldSourcesCouponPercent {
  fetch('fetch'),
  user('user'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondFieldSourcesCouponPercent(this.wire);
  final String wire;
  static BondFieldSourcesCouponPercent parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum BondFieldSourcesCreditDay {
  fetch('fetch'),
  user('user'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondFieldSourcesCreditDay(this.wire);
  final String wire;
  static BondFieldSourcesCreditDay parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum BondFieldSourcesExpectedYieldPercent {
  fetch('fetch'),
  user('user'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondFieldSourcesExpectedYieldPercent(this.wire);
  final String wire;
  static BondFieldSourcesExpectedYieldPercent parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum BondFieldSourcesFaceValue {
  fetch('fetch'),
  user('user'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondFieldSourcesFaceValue(this.wire);
  final String wire;
  static BondFieldSourcesFaceValue parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum BondFieldSourcesPayoutCycle {
  fetch('fetch'),
  user('user'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondFieldSourcesPayoutCycle(this.wire);
  final String wire;
  static BondFieldSourcesPayoutCycle parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum BondFieldSourcesQty {
  fetch('fetch'),
  user('user'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondFieldSourcesQty(this.wire);
  final String wire;
  static BondFieldSourcesQty parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum BondFieldSourcesRating {
  fetch('fetch'),
  user('user'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondFieldSourcesRating(this.wire);
  final String wire;
  static BondFieldSourcesRating parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class BondHistoryPage {
  const BondHistoryPage({required this.items, required this.nextCursor});

  factory BondHistoryPage.fromJson(Map<String, dynamic> json) => BondHistoryPage(
        items: [for (final x in json['items'] as List<dynamic>) BondHistoryPageItemsItem.fromJson(x as Map<String, dynamic>)],
        nextCursor: json['nextCursor'] == null ? null : json['nextCursor'] as String,
      );

  final List<BondHistoryPageItemsItem> items;
  final String? nextCursor;

  Map<String, dynamic> toJson() => {
        'items': [for (final x in items) x.toJson()],
        'nextCursor': nextCursor,
      };
}

class BondHistoryPageItemsItem {
  const BondHistoryPageItemsItem({required this.at, required this.field, required this.from, required this.to, required this.source});

  factory BondHistoryPageItemsItem.fromJson(Map<String, dynamic> json) => BondHistoryPageItemsItem(
        at: json['at'] as String,
        field: json['field'] as String,
        from: json['from'] == null ? null : json['from'] as String,
        to: json['to'] == null ? null : json['to'] as String,
        source: BondHistoryPageItemsItemSource.parse(json['source']),
      );

  final String at;
  final String field;
  final String? from;
  final String? to;
  final BondHistoryPageItemsItemSource source;

  Map<String, dynamic> toJson() => {
        'at': at,
        'field': field,
        'from': from,
        'to': to,
        'source': source.wire,
      };
}

enum BondHistoryPageItemsItemSource {
  user('user'),
  fetch('fetch'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondHistoryPageItemsItemSource(this.wire);
  final String wire;
  static BondHistoryPageItemsItemSource parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class BondMaster {
  const BondMaster({required this.isin, required this.company, required this.couponPercent, required this.payoutCycle, required this.faceValue, required this.rating, required this.ratingAgency, required this.issuerType, required this.secured, required this.listingStatus, required this.maturityDate, required this.source, required this.fetchedAt});

  factory BondMaster.fromJson(Map<String, dynamic> json) => BondMaster(
        isin: json['isin'] as String,
        company: json['company'] == null ? null : json['company'] as String,
        couponPercent: json['couponPercent'] == null ? null : (json['couponPercent'] as num).toDouble(),
        payoutCycle: json['payoutCycle'] == null ? null : PayoutCycle.parse(json['payoutCycle']),
        faceValue: json['faceValue'] == null ? null : Money.fromJson(json['faceValue'] as Map<String, dynamic>),
        rating: json['rating'] == null ? null : json['rating'] as String,
        ratingAgency: json['ratingAgency'] == null ? null : RatingAgency.parse(json['ratingAgency']),
        issuerType: json['issuerType'] == null ? null : IssuerType.parse(json['issuerType']),
        secured: json['secured'] == null ? null : json['secured'] as bool,
        listingStatus: json['listingStatus'] == null ? null : ListingStatus.parse(json['listingStatus']),
        maturityDate: json['maturityDate'] == null ? null : json['maturityDate'] as String,
        source: json['source'] as String,
        fetchedAt: json['fetchedAt'] as String,
      );

  final String isin;
  final String? company;
  final double? couponPercent;
  final PayoutCycle? payoutCycle;
  final Money? faceValue;
  final String? rating;
  final RatingAgency? ratingAgency;
  final IssuerType? issuerType;
  final bool? secured;
  final ListingStatus? listingStatus;
  final String? maturityDate;
  final String source;
  final String fetchedAt;

  Map<String, dynamic> toJson() => {
        'isin': isin,
        'company': company,
        'couponPercent': couponPercent,
        'payoutCycle': payoutCycle == null ? null : payoutCycle!.wire,
        'faceValue': faceValue == null ? null : faceValue!.toJson(),
        'rating': rating,
        'ratingAgency': ratingAgency == null ? null : ratingAgency!.wire,
        'issuerType': issuerType == null ? null : issuerType!.wire,
        'secured': secured,
        'listingStatus': listingStatus == null ? null : listingStatus!.wire,
        'maturityDate': maturityDate,
        'source': source,
        'fetchedAt': fetchedAt,
      };
}

class BondPayoutBlock {
  const BondPayoutBlock({required this.label, required this.date, required this.amount});

  factory BondPayoutBlock.fromJson(Map<String, dynamic> json) => BondPayoutBlock(
        label: BondPayoutBlockLabel.parse(json['label']),
        date: json['date'] == null ? null : json['date'] as String,
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
      );

  final BondPayoutBlockLabel label;
  final String? date;
  final Money? amount;

  Map<String, dynamic> toJson() => {
        'label': label.wire,
        'date': date,
        'amount': amount == null ? null : amount!.toJson(),
      };
}

enum BondPayoutBlockLabel {
  next('next'),
  missed('missed'),
  last('last'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondPayoutBlockLabel(this.wire);
  final String wire;
  static BondPayoutBlockLabel parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum BondStatus {
  danger('Danger'),
  maturing('Maturing'),
  onGoing('On-going'),
  matured('Matured'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const BondStatus(this.wire);
  final String wire;
  static BondStatus parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class BrowseFactsAnswer {
  const BrowseFactsAnswer({required this.items, required this.nextCursor, required this.total});

  factory BrowseFactsAnswer.fromJson(Map<String, dynamic> json) => BrowseFactsAnswer(
        items: [for (final x in json['items'] as List<dynamic>) BondMaster.fromJson(x as Map<String, dynamic>)],
        nextCursor: json['nextCursor'] == null ? null : json['nextCursor'] as String,
        total: json['total'] as int,
      );

  final List<BondMaster> items;
  final String? nextCursor;
  final int total;

  Map<String, dynamic> toJson() => {
        'items': [for (final x in items) x.toJson()],
        'nextCursor': nextCursor,
        'total': total,
      };
}

class CheckExtraLockRequest {
  const CheckExtraLockRequest({required this.password});

  factory CheckExtraLockRequest.fromJson(Map<String, dynamic> json) => CheckExtraLockRequest(
        password: json['password'] as String,
      );

  final String password;

  Map<String, dynamic> toJson() => {
        'password': password,
      };
}

class CreateBackupRequest {
  const CreateBackupRequest({required this.automatic});

  factory CreateBackupRequest.fromJson(Map<String, dynamic> json) => CreateBackupRequest(
        automatic: json['automatic'] as bool,
      );

  final bool automatic;

  Map<String, dynamic> toJson() => {
        'automatic': automatic,
      };
}

class CreateBondRequest {
  const CreateBondRequest({required this.isin, this.amount, required this.watchState, this.expectedYieldPercent, this.qty, this.broker, this.sourceNote, this.ownValues, this.confirmedRisk});

  factory CreateBondRequest.fromJson(Map<String, dynamic> json) => CreateBondRequest(
        isin: json['isin'] as String,
        amount: !json.containsKey('amount') ? null : Sent(json['amount'] == null ? null : BondAmount.fromJson(json['amount'] as Map<String, dynamic>)),
        watchState: WatchState.parse(json['watchState']),
        expectedYieldPercent: !json.containsKey('expectedYieldPercent') ? null : Sent(json['expectedYieldPercent'] == null ? null : (json['expectedYieldPercent'] as num).toDouble()),
        qty: !json.containsKey('qty') ? null : Sent(json['qty'] == null ? null : json['qty'] as int),
        broker: !json.containsKey('broker') ? null : Sent(json['broker'] == null ? null : json['broker'] as String),
        sourceNote: !json.containsKey('sourceNote') ? null : Sent(json['sourceNote'] == null ? null : json['sourceNote'] as String),
        ownValues: json['ownValues'] == null ? null : OwnValues.fromJson(json['ownValues'] as Map<String, dynamic>),
        confirmedRisk: json['confirmedRisk'] == null ? null : RiskLevel.parse(json['confirmedRisk']),
      );

  final String isin;
  final Sent<BondAmount>? amount;
  final WatchState watchState;
  final Sent<double>? expectedYieldPercent;
  final Sent<int>? qty;
  final Sent<String>? broker;
  final Sent<String>? sourceNote;
  final OwnValues? ownValues;
  final RiskLevel? confirmedRisk;

  Map<String, dynamic> toJson() => {
        'isin': isin,
        if (amount != null) 'amount': amount!.value == null ? null : amount!.value!.toJson(),
        'watchState': watchState.wire,
        if (expectedYieldPercent != null) 'expectedYieldPercent': expectedYieldPercent!.value,
        if (qty != null) 'qty': qty!.value,
        if (broker != null) 'broker': broker!.value,
        if (sourceNote != null) 'sourceNote': sourceNote!.value,
        if (ownValues != null) 'ownValues': ownValues!.toJson(),
        if (confirmedRisk != null) 'confirmedRisk': confirmedRisk!.wire,
      };
}

class CreateGoalRequest {
  const CreateGoalRequest({required this.name, required this.monthlyAmount, required this.startDate, required this.endDate});

  factory CreateGoalRequest.fromJson(Map<String, dynamic> json) => CreateGoalRequest(
        name: json['name'] as String,
        monthlyAmount: Money.fromJson(json['monthlyAmount'] as Map<String, dynamic>),
        startDate: json['startDate'] as String,
        endDate: json['endDate'] as String,
      );

  final String name;
  final Money monthlyAmount;
  final String startDate;
  final String endDate;

  Map<String, dynamic> toJson() => {
        'name': name,
        'monthlyAmount': monthlyAmount.toJson(),
        'startDate': startDate,
        'endDate': endDate,
      };
}

class CreatePaymentRequest {
  const CreatePaymentRequest({required this.month, this.amount, this.paid, this.tdsApplied, this.paymentType, this.cycleNumber, this.scheduledGross, this.expectedNet, this.interest, this.principal, this.tds, this.creditDate, this.remarksChip, this.notForMe, this.note, this.exitDate, this.liquidationProceeds, this.exitReasonChip, this.exitRemark});

  factory CreatePaymentRequest.fromJson(Map<String, dynamic> json) => CreatePaymentRequest(
        month: json['month'] as String,
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
        paid: json['paid'] == null ? null : json['paid'] as bool,
        tdsApplied: json['tdsApplied'] == null ? null : json['tdsApplied'] as bool,
        paymentType: !json.containsKey('paymentType') ? null : Sent(json['paymentType'] == null ? null : PayoutType.parse(json['paymentType'])),
        cycleNumber: !json.containsKey('cycleNumber') ? null : Sent(json['cycleNumber'] == null ? null : json['cycleNumber'] as int),
        scheduledGross: !json.containsKey('scheduledGross') ? null : Sent(json['scheduledGross'] == null ? null : Money.fromJson(json['scheduledGross'] as Map<String, dynamic>)),
        expectedNet: !json.containsKey('expectedNet') ? null : Sent(json['expectedNet'] == null ? null : Money.fromJson(json['expectedNet'] as Map<String, dynamic>)),
        interest: !json.containsKey('interest') ? null : Sent(json['interest'] == null ? null : Money.fromJson(json['interest'] as Map<String, dynamic>)),
        principal: !json.containsKey('principal') ? null : Sent(json['principal'] == null ? null : Money.fromJson(json['principal'] as Map<String, dynamic>)),
        tds: !json.containsKey('tds') ? null : Sent(json['tds'] == null ? null : Money.fromJson(json['tds'] as Map<String, dynamic>)),
        creditDate: !json.containsKey('creditDate') ? null : Sent(json['creditDate'] == null ? null : json['creditDate'] as String),
        remarksChip: json['remarksChip'] == null ? null : RemarksChip.parse(json['remarksChip']),
        notForMe: json['notForMe'] == null ? null : json['notForMe'] as bool,
        note: !json.containsKey('note') ? null : Sent(json['note'] == null ? null : json['note'] as String),
        exitDate: !json.containsKey('exitDate') ? null : Sent(json['exitDate'] == null ? null : json['exitDate'] as String),
        liquidationProceeds: !json.containsKey('liquidationProceeds') ? null : Sent(json['liquidationProceeds'] == null ? null : Money.fromJson(json['liquidationProceeds'] as Map<String, dynamic>)),
        exitReasonChip: !json.containsKey('exitReasonChip') ? null : Sent(json['exitReasonChip'] == null ? null : ExitReasonChip.parse(json['exitReasonChip'])),
        exitRemark: !json.containsKey('exitRemark') ? null : Sent(json['exitRemark'] == null ? null : json['exitRemark'] as String),
      );

  final String month;
  final Money? amount;
  final bool? paid;
  final bool? tdsApplied;
  final Sent<PayoutType>? paymentType;
  final Sent<int>? cycleNumber;
  final Sent<Money>? scheduledGross;
  final Sent<Money>? expectedNet;
  final Sent<Money>? interest;
  final Sent<Money>? principal;
  final Sent<Money>? tds;
  final Sent<String>? creditDate;
  final RemarksChip? remarksChip;
  final bool? notForMe;
  final Sent<String>? note;
  final Sent<String>? exitDate;
  final Sent<Money>? liquidationProceeds;
  final Sent<ExitReasonChip>? exitReasonChip;
  final Sent<String>? exitRemark;

  Map<String, dynamic> toJson() => {
        'month': month,
        if (amount != null) 'amount': amount!.toJson(),
        if (paid != null) 'paid': paid,
        if (tdsApplied != null) 'tdsApplied': tdsApplied,
        if (paymentType != null) 'paymentType': paymentType!.value == null ? null : paymentType!.value!.wire,
        if (cycleNumber != null) 'cycleNumber': cycleNumber!.value,
        if (scheduledGross != null) 'scheduledGross': scheduledGross!.value == null ? null : scheduledGross!.value!.toJson(),
        if (expectedNet != null) 'expectedNet': expectedNet!.value == null ? null : expectedNet!.value!.toJson(),
        if (interest != null) 'interest': interest!.value == null ? null : interest!.value!.toJson(),
        if (principal != null) 'principal': principal!.value == null ? null : principal!.value!.toJson(),
        if (tds != null) 'tds': tds!.value == null ? null : tds!.value!.toJson(),
        if (creditDate != null) 'creditDate': creditDate!.value,
        if (remarksChip != null) 'remarksChip': remarksChip!.wire,
        if (notForMe != null) 'notForMe': notForMe,
        if (note != null) 'note': note!.value,
        if (exitDate != null) 'exitDate': exitDate!.value,
        if (liquidationProceeds != null) 'liquidationProceeds': liquidationProceeds!.value == null ? null : liquidationProceeds!.value!.toJson(),
        if (exitReasonChip != null) 'exitReasonChip': exitReasonChip!.value == null ? null : exitReasonChip!.value!.wire,
        if (exitRemark != null) 'exitRemark': exitRemark!.value,
      };
}

enum DangerReason {
  missedPayout('missedPayout'),
  ratingLowered('ratingLowered'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const DangerReason(this.wire);
  final String wire;
  static DangerReason parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class DashboardSummary {
  const DashboardSummary({required this.alertsBadge, required this.watchCount, required this.holdingCount, required this.kpis, required this.statusCounts, required this.ongoingSummary, required this.holdings, required this.returnsLedger, required this.cashflow, required this.topHolding, required this.recentAlerts});

  factory DashboardSummary.fromJson(Map<String, dynamic> json) => DashboardSummary(
        alertsBadge: json['alertsBadge'] as int,
        watchCount: json['watchCount'] as int,
        holdingCount: json['holdingCount'] as int,
        kpis: DashboardSummaryKpis.fromJson(json['kpis'] as Map<String, dynamic>),
        statusCounts: DashboardSummaryStatusCounts.fromJson(json['statusCounts'] as Map<String, dynamic>),
        ongoingSummary: DashboardSummaryOngoingSummary.fromJson(json['ongoingSummary'] as Map<String, dynamic>),
        holdings: [for (final x in json['holdings'] as List<dynamic>) DashboardSummaryHoldingsItem.fromJson(x as Map<String, dynamic>)],
        returnsLedger: DashboardSummaryReturnsLedger.fromJson(json['returnsLedger'] as Map<String, dynamic>),
        cashflow: DashboardSummaryCashflow.fromJson(json['cashflow'] as Map<String, dynamic>),
        topHolding: json['topHolding'] == null ? null : Bond.fromJson(json['topHolding'] as Map<String, dynamic>),
        recentAlerts: [for (final x in json['recentAlerts'] as List<dynamic>) Alert.fromJson(x as Map<String, dynamic>)],
      );

  final int alertsBadge;
  final int watchCount;
  final int holdingCount;
  final DashboardSummaryKpis kpis;
  final DashboardSummaryStatusCounts statusCounts;
  final DashboardSummaryOngoingSummary ongoingSummary;
  final List<DashboardSummaryHoldingsItem> holdings;
  final DashboardSummaryReturnsLedger returnsLedger;
  final DashboardSummaryCashflow cashflow;
  final Bond? topHolding;
  final List<Alert> recentAlerts;

  Map<String, dynamic> toJson() => {
        'alertsBadge': alertsBadge,
        'watchCount': watchCount,
        'holdingCount': holdingCount,
        'kpis': kpis.toJson(),
        'statusCounts': statusCounts.toJson(),
        'ongoingSummary': ongoingSummary.toJson(),
        'holdings': [for (final x in holdings) x.toJson()],
        'returnsLedger': returnsLedger.toJson(),
        'cashflow': cashflow.toJson(),
        'topHolding': topHolding == null ? null : topHolding!.toJson(),
        'recentAlerts': [for (final x in recentAlerts) x.toJson()],
      };
}

class DashboardSummaryCashflow {
  const DashboardSummaryCashflow({required this.rhythm, required this.months, required this.monthSummary, required this.payouts});

  factory DashboardSummaryCashflow.fromJson(Map<String, dynamic> json) => DashboardSummaryCashflow(
        rhythm: DashboardSummaryCashflowRhythm.fromJson(json['rhythm'] as Map<String, dynamic>),
        months: [for (final x in json['months'] as List<dynamic>) x as String],
        monthSummary: json['monthSummary'] == null ? null : DashboardSummaryCashflowMonthSummary.fromJson(json['monthSummary'] as Map<String, dynamic>),
        payouts: [for (final x in json['payouts'] as List<dynamic>) DashboardSummaryCashflowPayoutsItem.fromJson(x as Map<String, dynamic>)],
      );

  final DashboardSummaryCashflowRhythm rhythm;
  final List<String> months;
  final DashboardSummaryCashflowMonthSummary? monthSummary;
  final List<DashboardSummaryCashflowPayoutsItem> payouts;

  Map<String, dynamic> toJson() => {
        'rhythm': rhythm.toJson(),
        'months': [for (final x in months) x],
        'monthSummary': monthSummary == null ? null : monthSummary!.toJson(),
        'payouts': [for (final x in payouts) x.toJson()],
      };
}

class DashboardSummaryCashflowMonthSummary {
  const DashboardSummaryCashflowMonthSummary({required this.month, required this.payoutCount, required this.inflowTotal, required this.tdsTotal});

  factory DashboardSummaryCashflowMonthSummary.fromJson(Map<String, dynamic> json) => DashboardSummaryCashflowMonthSummary(
        month: json['month'] as String,
        payoutCount: json['payoutCount'] as int,
        inflowTotal: Money.fromJson(json['inflowTotal'] as Map<String, dynamic>),
        tdsTotal: Money.fromJson(json['tdsTotal'] as Map<String, dynamic>),
      );

  final String month;
  final int payoutCount;
  final Money inflowTotal;
  final Money tdsTotal;

  Map<String, dynamic> toJson() => {
        'month': month,
        'payoutCount': payoutCount,
        'inflowTotal': inflowTotal.toJson(),
        'tdsTotal': tdsTotal.toJson(),
      };
}

class DashboardSummaryCashflowPayoutsItem {
  const DashboardSummaryCashflowPayoutsItem({required this.date, required this.company, required this.status, required this.amount});

  factory DashboardSummaryCashflowPayoutsItem.fromJson(Map<String, dynamic> json) => DashboardSummaryCashflowPayoutsItem(
        date: json['date'] as String,
        company: json['company'] as String,
        status: BondStatus.parse(json['status']),
        amount: Money.fromJson(json['amount'] as Map<String, dynamic>),
      );

  final String date;
  final String company;
  final BondStatus status;
  final Money amount;

  Map<String, dynamic> toJson() => {
        'date': date,
        'company': company,
        'status': status.wire,
        'amount': amount.toJson(),
      };
}

class DashboardSummaryCashflowRhythm {
  const DashboardSummaryCashflowRhythm({required this.monthlyRunRate, required this.taxTds});

  factory DashboardSummaryCashflowRhythm.fromJson(Map<String, dynamic> json) => DashboardSummaryCashflowRhythm(
        monthlyRunRate: Money.fromJson(json['monthlyRunRate'] as Map<String, dynamic>),
        taxTds: Money.fromJson(json['taxTds'] as Map<String, dynamic>),
      );

  final Money monthlyRunRate;
  final Money taxTds;

  Map<String, dynamic> toJson() => {
        'monthlyRunRate': monthlyRunRate.toJson(),
        'taxTds': taxTds.toJson(),
      };
}

class DashboardSummaryHoldingsItem {
  const DashboardSummaryHoldingsItem({required this.bondId, required this.name, required this.status, this.dangerReason, required this.isin, required this.instrument, required this.invested, required this.receivedTotal, required this.lastPayoutDate});

  factory DashboardSummaryHoldingsItem.fromJson(Map<String, dynamic> json) => DashboardSummaryHoldingsItem(
        bondId: json['bondId'] as String,
        name: json['name'] as String,
        status: BondStatus.parse(json['status']),
        dangerReason: !json.containsKey('dangerReason') ? null : Sent(json['dangerReason'] == null ? null : DangerReason.parse(json['dangerReason'])),
        isin: json['isin'] as String,
        instrument: json['instrument'] == null ? null : json['instrument'] as String,
        invested: Money.fromJson(json['invested'] as Map<String, dynamic>),
        receivedTotal: Money.fromJson(json['receivedTotal'] as Map<String, dynamic>),
        lastPayoutDate: json['lastPayoutDate'] == null ? null : json['lastPayoutDate'] as String,
      );

  final String bondId;
  final String name;
  final BondStatus status;
  final Sent<DangerReason>? dangerReason;
  final String isin;
  final String? instrument;
  final Money invested;
  final Money receivedTotal;
  final String? lastPayoutDate;

  Map<String, dynamic> toJson() => {
        'bondId': bondId,
        'name': name,
        'status': status.wire,
        if (dangerReason != null) 'dangerReason': dangerReason!.value == null ? null : dangerReason!.value!.wire,
        'isin': isin,
        'instrument': instrument,
        'invested': invested.toJson(),
        'receivedTotal': receivedTotal.toJson(),
        'lastPayoutDate': lastPayoutDate,
      };
}

class DashboardSummaryKpis {
  const DashboardSummaryKpis({required this.outstanding, required this.nextPayoutDate, required this.nextPayoutAmount});

  factory DashboardSummaryKpis.fromJson(Map<String, dynamic> json) => DashboardSummaryKpis(
        outstanding: Money.fromJson(json['outstanding'] as Map<String, dynamic>),
        nextPayoutDate: json['nextPayoutDate'] == null ? null : json['nextPayoutDate'] as String,
        nextPayoutAmount: json['nextPayoutAmount'] == null ? null : Money.fromJson(json['nextPayoutAmount'] as Map<String, dynamic>),
      );

  final Money outstanding;
  final String? nextPayoutDate;
  final Money? nextPayoutAmount;

  Map<String, dynamic> toJson() => {
        'outstanding': outstanding.toJson(),
        'nextPayoutDate': nextPayoutDate,
        'nextPayoutAmount': nextPayoutAmount == null ? null : nextPayoutAmount!.toJson(),
      };
}

class DashboardSummaryOngoingSummary {
  const DashboardSummaryOngoingSummary({required this.count, required this.upcoming, required this.interestReceived});

  factory DashboardSummaryOngoingSummary.fromJson(Map<String, dynamic> json) => DashboardSummaryOngoingSummary(
        count: json['count'] as int,
        upcoming: Money.fromJson(json['upcoming'] as Map<String, dynamic>),
        interestReceived: Money.fromJson(json['interestReceived'] as Map<String, dynamic>),
      );

  final int count;
  final Money upcoming;
  final Money interestReceived;

  Map<String, dynamic> toJson() => {
        'count': count,
        'upcoming': upcoming.toJson(),
        'interestReceived': interestReceived.toJson(),
      };
}

class DashboardSummaryReturnsLedger {
  const DashboardSummaryReturnsLedger({required this.kpi, required this.months});

  factory DashboardSummaryReturnsLedger.fromJson(Map<String, dynamic> json) => DashboardSummaryReturnsLedger(
        kpi: DashboardSummaryReturnsLedgerKpi.fromJson(json['kpi'] as Map<String, dynamic>),
        months: [for (final x in json['months'] as List<dynamic>) DashboardSummaryReturnsLedgerMonthsItem.fromJson(x as Map<String, dynamic>)],
      );

  final DashboardSummaryReturnsLedgerKpi kpi;
  final List<DashboardSummaryReturnsLedgerMonthsItem> months;

  Map<String, dynamic> toJson() => {
        'kpi': kpi.toJson(),
        'months': [for (final x in months) x.toJson()],
      };
}

class DashboardSummaryReturnsLedgerKpi {
  const DashboardSummaryReturnsLedgerKpi({required this.totalReceived, required this.tdsDeducted});

  factory DashboardSummaryReturnsLedgerKpi.fromJson(Map<String, dynamic> json) => DashboardSummaryReturnsLedgerKpi(
        totalReceived: Money.fromJson(json['totalReceived'] as Map<String, dynamic>),
        tdsDeducted: Money.fromJson(json['tdsDeducted'] as Map<String, dynamic>),
      );

  final Money totalReceived;
  final Money tdsDeducted;

  Map<String, dynamic> toJson() => {
        'totalReceived': totalReceived.toJson(),
        'tdsDeducted': tdsDeducted.toJson(),
      };
}

class DashboardSummaryReturnsLedgerMonthsItem {
  const DashboardSummaryReturnsLedgerMonthsItem({required this.month, required this.interestReceived, required this.tds, required this.chip});

  factory DashboardSummaryReturnsLedgerMonthsItem.fromJson(Map<String, dynamic> json) => DashboardSummaryReturnsLedgerMonthsItem(
        month: json['month'] as String,
        interestReceived: Money.fromJson(json['interestReceived'] as Map<String, dynamic>),
        tds: Money.fromJson(json['tds'] as Map<String, dynamic>),
        chip: DashboardSummaryReturnsLedgerMonthsItemChip.parse(json['chip']),
      );

  final String month;
  final Money interestReceived;
  final Money tds;
  final DashboardSummaryReturnsLedgerMonthsItemChip chip;

  Map<String, dynamic> toJson() => {
        'month': month,
        'interestReceived': interestReceived.toJson(),
        'tds': tds.toJson(),
        'chip': chip.wire,
      };
}

enum DashboardSummaryReturnsLedgerMonthsItemChip {
  due('due'),
  paid('paid'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const DashboardSummaryReturnsLedgerMonthsItemChip(this.wire);
  final String wire;
  static DashboardSummaryReturnsLedgerMonthsItemChip parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class DashboardSummaryStatusCounts {
  const DashboardSummaryStatusCounts({required this.all, required this.danger, required this.maturing, required this.matured});

  factory DashboardSummaryStatusCounts.fromJson(Map<String, dynamic> json) => DashboardSummaryStatusCounts(
        all: json['all'] as int,
        danger: json['danger'] as int,
        maturing: json['maturing'] as int,
        matured: json['matured'] as int,
      );

  final int all;
  final int danger;
  final int maturing;
  final int matured;

  Map<String, dynamic> toJson() => {
        'all': all,
        'danger': danger,
        'maturing': maturing,
        'matured': matured,
      };
}

class DismissUpdateRequest {
  const DismissUpdateRequest({this.mode});

  factory DismissUpdateRequest.fromJson(Map<String, dynamic> json) => DismissUpdateRequest(
        mode: json['mode'] == null ? null : DismissUpdateRequestMode.parse(json['mode']),
      );

  final DismissUpdateRequestMode? mode;

  Map<String, dynamic> toJson() => {
        if (mode != null) 'mode': mode!.wire,
      };
}

enum DismissUpdateRequestMode {
  later('later'),
  remindTomorrow('remindTomorrow'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const DismissUpdateRequestMode(this.wire);
  final String wire;
  static DismissUpdateRequestMode parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class EMailTestResult {
  const EMailTestResult({required this.sent, required this.error});

  factory EMailTestResult.fromJson(Map<String, dynamic> json) => EMailTestResult(
        sent: json['sent'] as bool,
        error: json['error'] == null ? null : Problem.fromJson(json['error'] as Map<String, dynamic>),
      );

  final bool sent;
  final Problem? error;

  Map<String, dynamic> toJson() => {
        'sent': sent,
        'error': error == null ? null : error!.toJson(),
      };
}

enum ErrorCode {
  validationError('validationError'),
  notFound('notFound'),
  conflict('conflict'),
  rateLimited('rateLimited'),
  fetchFailed('fetchFailed'),
  authRequired('authRequired'),
  internalError('internalError'),
  companyLimitExceeded('companyLimitExceeded'),
  driveNotConnected('driveNotConnected'),
  appNotEmpty('appNotEmpty'),
  appUpdateRequired('appUpdateRequired'),
  backupDamaged('backupDamaged'),
  backupPasswordWrong('backupPasswordWrong'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const ErrorCode(this.wire);
  final String wire;
  static ErrorCode parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum ExitReasonChip {
  secondaryMarketSale('secondaryMarketSale'),
  issuerCallOption('issuerCallOption'),
  putExercised('putExercised'),
  other('other'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const ExitReasonChip(this.wire);
  final String wire;
  static ExitReasonChip parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class ExtraLockCheck {
  const ExtraLockCheck({required this.isCorrect});

  factory ExtraLockCheck.fromJson(Map<String, dynamic> json) => ExtraLockCheck(
        isCorrect: json['isCorrect'] as bool,
      );

  final bool isCorrect;

  Map<String, dynamic> toJson() => {
        'isCorrect': isCorrect,
      };
}

class GetAlertsAnswer {
  const GetAlertsAnswer({required this.items, required this.nextCursor, required this.counts});

  factory GetAlertsAnswer.fromJson(Map<String, dynamic> json) => GetAlertsAnswer(
        items: [for (final x in json['items'] as List<dynamic>) Alert.fromJson(x as Map<String, dynamic>)],
        nextCursor: json['nextCursor'] == null ? null : json['nextCursor'] as String,
        counts: GetAlertsAnswerCounts.fromJson(json['counts'] as Map<String, dynamic>),
      );

  final List<Alert> items;
  final String? nextCursor;
  final GetAlertsAnswerCounts counts;

  Map<String, dynamic> toJson() => {
        'items': [for (final x in items) x.toJson()],
        'nextCursor': nextCursor,
        'counts': counts.toJson(),
      };
}

class GetAlertsAnswerCounts {
  const GetAlertsAnswerCounts({required this.all, required this.danger, required this.mismatch, required this.payouts});

  factory GetAlertsAnswerCounts.fromJson(Map<String, dynamic> json) => GetAlertsAnswerCounts(
        all: json['all'] as int,
        danger: json['danger'] as int,
        mismatch: json['mismatch'] as int,
        payouts: json['payouts'] as int,
      );

  final int all;
  final int danger;
  final int mismatch;
  final int payouts;

  Map<String, dynamic> toJson() => {
        'all': all,
        'danger': danger,
        'mismatch': mismatch,
        'payouts': payouts,
      };
}

class GetBondsAnswer {
  const GetBondsAnswer({required this.items, required this.nextCursor, required this.sort, required this.counts});

  factory GetBondsAnswer.fromJson(Map<String, dynamic> json) => GetBondsAnswer(
        items: [for (final x in json['items'] as List<dynamic>) Bond.fromJson(x as Map<String, dynamic>)],
        nextCursor: json['nextCursor'] == null ? null : json['nextCursor'] as String,
        sort: WatchSort.parse(json['sort']),
        counts: GetBondsAnswerCounts.fromJson(json['counts'] as Map<String, dynamic>),
      );

  final List<Bond> items;
  final String? nextCursor;
  final WatchSort sort;
  final GetBondsAnswerCounts counts;

  Map<String, dynamic> toJson() => {
        'items': [for (final x in items) x.toJson()],
        'nextCursor': nextCursor,
        'sort': sort.wire,
        'counts': counts.toJson(),
      };
}

class GetBondsAnswerCounts {
  const GetBondsAnswerCounts({required this.all, required this.danger, required this.maturing, required this.onGoing, required this.matured, required this.newDetails, required this.ratingLowered, required this.watching, required this.holding, this.heldDanger, this.heldOnGoing, required this.activeAccruing, required this.maturingRedeemed});

  factory GetBondsAnswerCounts.fromJson(Map<String, dynamic> json) => GetBondsAnswerCounts(
        all: json['all'] as int,
        danger: json['danger'] as int,
        maturing: json['maturing'] as int,
        onGoing: json['onGoing'] as int,
        matured: json['matured'] as int,
        newDetails: json['newDetails'] as int,
        ratingLowered: json['ratingLowered'] as int,
        watching: json['watching'] as int,
        holding: json['holding'] as int,
        heldDanger: json['heldDanger'] == null ? null : json['heldDanger'] as int,
        heldOnGoing: json['heldOnGoing'] == null ? null : json['heldOnGoing'] as int,
        activeAccruing: json['activeAccruing'] as int,
        maturingRedeemed: json['maturingRedeemed'] as int,
      );

  final int all;
  final int danger;
  final int maturing;
  final int onGoing;
  final int matured;
  final int newDetails;
  final int ratingLowered;
  final int watching;
  final int holding;
  final int? heldDanger;
  final int? heldOnGoing;
  final int activeAccruing;
  final int maturingRedeemed;

  Map<String, dynamic> toJson() => {
        'all': all,
        'danger': danger,
        'maturing': maturing,
        'onGoing': onGoing,
        'matured': matured,
        'newDetails': newDetails,
        'ratingLowered': ratingLowered,
        'watching': watching,
        'holding': holding,
        if (heldDanger != null) 'heldDanger': heldDanger,
        if (heldOnGoing != null) 'heldOnGoing': heldOnGoing,
        'activeAccruing': activeAccruing,
        'maturingRedeemed': maturingRedeemed,
      };
}

enum GetBondsGroup {
  allHoldings('allHoldings'),
  activeAccruing('activeAccruing'),
  maturingRedeemed('maturingRedeemed'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const GetBondsGroup(this.wire);
  final String wire;
  static GetBondsGroup parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class GetGoalsAnswer {
  const GetGoalsAnswer({required this.items, required this.nextCursor, required this.total, required this.counts});

  factory GetGoalsAnswer.fromJson(Map<String, dynamic> json) => GetGoalsAnswer(
        items: [for (final x in json['items'] as List<dynamic>) Goal.fromJson(x as Map<String, dynamic>)],
        nextCursor: json['nextCursor'] == null ? null : json['nextCursor'] as String,
        total: json['total'] as int,
        counts: GetGoalsAnswerCounts.fromJson(json['counts'] as Map<String, dynamic>),
      );

  final List<Goal> items;
  final String? nextCursor;
  final int total;
  final GetGoalsAnswerCounts counts;

  Map<String, dynamic> toJson() => {
        'items': [for (final x in items) x.toJson()],
        'nextCursor': nextCursor,
        'total': total,
        'counts': counts.toJson(),
      };
}

class GetGoalsAnswerCounts {
  const GetGoalsAnswerCounts({required this.all, required this.active, required this.achieved, required this.archived});

  factory GetGoalsAnswerCounts.fromJson(Map<String, dynamic> json) => GetGoalsAnswerCounts(
        all: json['all'] as int,
        active: json['active'] as int,
        achieved: json['achieved'] as int,
        archived: json['archived'] as int,
      );

  final int all;
  final int active;
  final int achieved;
  final int archived;

  Map<String, dynamic> toJson() => {
        'all': all,
        'active': active,
        'achieved': achieved,
        'archived': archived,
      };
}

enum GetGoalsSort {
  status('status'),
  name_('name'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const GetGoalsSort(this.wire);
  final String wire;
  static GetGoalsSort parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class GetHealthAnswer {
  const GetHealthAnswer({required this.status, required this.version});

  factory GetHealthAnswer.fromJson(Map<String, dynamic> json) => GetHealthAnswer(
        status: GetHealthAnswerStatus.parse(json['status']),
        version: json['version'] as String,
      );

  final GetHealthAnswerStatus status;
  final String version;

  Map<String, dynamic> toJson() => {
        'status': status.wire,
        'version': version,
      };
}

enum GetHealthAnswerStatus {
  ok('ok'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const GetHealthAnswerStatus(this.wire);
  final String wire;
  static GetHealthAnswerStatus parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class GetPaymentsAnswer {
  const GetPaymentsAnswer({required this.items, required this.nextCursor});

  factory GetPaymentsAnswer.fromJson(Map<String, dynamic> json) => GetPaymentsAnswer(
        items: [for (final x in json['items'] as List<dynamic>) Payment.fromJson(x as Map<String, dynamic>)],
        nextCursor: json['nextCursor'] == null ? null : json['nextCursor'] as String,
      );

  final List<Payment> items;
  final String? nextCursor;

  Map<String, dynamic> toJson() => {
        'items': [for (final x in items) x.toJson()],
        'nextCursor': nextCursor,
      };
}

class Goal {
  const Goal({required this.id, required this.name, required this.monthlyAmount, required this.startDate, required this.endDate, required this.totalMonths, required this.targetAmount, required this.savedAmount, required this.note, required this.status, required this.health, required this.completedMonths, required this.missedMonthsCount, required this.paceText, required this.updatedAt});

  factory Goal.fromJson(Map<String, dynamic> json) => Goal(
        id: json['id'] as String,
        name: json['name'] as String,
        monthlyAmount: Money.fromJson(json['monthlyAmount'] as Map<String, dynamic>),
        startDate: json['startDate'] as String,
        endDate: json['endDate'] as String,
        totalMonths: json['totalMonths'] as int,
        targetAmount: Money.fromJson(json['targetAmount'] as Map<String, dynamic>),
        savedAmount: json['savedAmount'] == null ? null : Money.fromJson(json['savedAmount'] as Map<String, dynamic>),
        note: json['note'] == null ? null : json['note'] as String,
        status: GoalStatus.parse(json['status']),
        health: json['health'] == null ? null : GoalHealth.parse(json['health']),
        completedMonths: json['completedMonths'] == null ? null : json['completedMonths'] as int,
        missedMonthsCount: json['missedMonthsCount'] == null ? null : json['missedMonthsCount'] as int,
        paceText: json['paceText'] == null ? null : json['paceText'] as String,
        updatedAt: json['updatedAt'] as String,
      );

  final String id;
  final String name;
  final Money monthlyAmount;
  final String startDate;
  final String endDate;
  final int totalMonths;
  final Money targetAmount;
  final Money? savedAmount;
  final String? note;
  final GoalStatus status;
  final GoalHealth? health;
  final int? completedMonths;
  final int? missedMonthsCount;
  final String? paceText;
  final String updatedAt;

  Map<String, dynamic> toJson() => {
        'id': id,
        'name': name,
        'monthlyAmount': monthlyAmount.toJson(),
        'startDate': startDate,
        'endDate': endDate,
        'totalMonths': totalMonths,
        'targetAmount': targetAmount.toJson(),
        'savedAmount': savedAmount == null ? null : savedAmount!.toJson(),
        'note': note,
        'status': status.wire,
        'health': health == null ? null : health!.wire,
        'completedMonths': completedMonths,
        'missedMonthsCount': missedMonthsCount,
        'paceText': paceText,
        'updatedAt': updatedAt,
      };
}

class GoalDetail {
  const GoalDetail({required this.goal, required this.months, required this.totals, required this.linkedBonds, required this.missedMonthsCount, required this.before, required this.after});

  factory GoalDetail.fromJson(Map<String, dynamic> json) => GoalDetail(
        goal: Goal.fromJson(json['goal'] as Map<String, dynamic>),
        months: [for (final x in json['months'] as List<dynamic>) GoalDetailMonthsItem.fromJson(x as Map<String, dynamic>)],
        totals: GoalDetailTotals.fromJson(json['totals'] as Map<String, dynamic>),
        linkedBonds: [for (final x in json['linkedBonds'] as List<dynamic>) GoalDetailLinkedBondsItem.fromJson(x as Map<String, dynamic>)],
        missedMonthsCount: json['missedMonthsCount'] == null ? null : json['missedMonthsCount'] as int,
        before: GoalDetailBefore.fromJson(json['before'] as Map<String, dynamic>),
        after: GoalDetailAfter.fromJson(json['after'] as Map<String, dynamic>),
      );

  final Goal goal;
  final List<GoalDetailMonthsItem> months;
  final GoalDetailTotals totals;
  final List<GoalDetailLinkedBondsItem> linkedBonds;
  final int? missedMonthsCount;
  final GoalDetailBefore before;
  final GoalDetailAfter after;

  Map<String, dynamic> toJson() => {
        'goal': goal.toJson(),
        'months': [for (final x in months) x.toJson()],
        'totals': totals.toJson(),
        'linkedBonds': [for (final x in linkedBonds) x.toJson()],
        'missedMonthsCount': missedMonthsCount,
        'before': before.toJson(),
        'after': after.toJson(),
      };
}

class GoalDetailAfter {
  const GoalDetailAfter({required this.invested, required this.returns, required this.runningTotal});

  factory GoalDetailAfter.fromJson(Map<String, dynamic> json) => GoalDetailAfter(
        invested: Money.fromJson(json['invested'] as Map<String, dynamic>),
        returns: Money.fromJson(json['returns'] as Map<String, dynamic>),
        runningTotal: Money.fromJson(json['runningTotal'] as Map<String, dynamic>),
      );

  final Money invested;
  final Money returns;
  final Money runningTotal;

  Map<String, dynamic> toJson() => {
        'invested': invested.toJson(),
        'returns': returns.toJson(),
        'runningTotal': runningTotal.toJson(),
      };
}

class GoalDetailBefore {
  const GoalDetailBefore({required this.invested, required this.returns, required this.runningTotal});

  factory GoalDetailBefore.fromJson(Map<String, dynamic> json) => GoalDetailBefore(
        invested: Money.fromJson(json['invested'] as Map<String, dynamic>),
        returns: Money.fromJson(json['returns'] as Map<String, dynamic>),
        runningTotal: Money.fromJson(json['runningTotal'] as Map<String, dynamic>),
      );

  final Money invested;
  final Money returns;
  final Money runningTotal;

  Map<String, dynamic> toJson() => {
        'invested': invested.toJson(),
        'returns': returns.toJson(),
        'runningTotal': runningTotal.toJson(),
      };
}

class GoalDetailLinkedBondsItem {
  const GoalDetailLinkedBondsItem({required this.bondId, required this.name, required this.totalInterestReceived, required this.isin, required this.couponPercent});

  factory GoalDetailLinkedBondsItem.fromJson(Map<String, dynamic> json) => GoalDetailLinkedBondsItem(
        bondId: json['bondId'] as String,
        name: json['name'] as String,
        totalInterestReceived: Money.fromJson(json['totalInterestReceived'] as Map<String, dynamic>),
        isin: json['isin'] as String,
        couponPercent: json['couponPercent'] == null ? null : (json['couponPercent'] as num).toDouble(),
      );

  final String bondId;
  final String name;
  final Money totalInterestReceived;
  final String isin;
  final double? couponPercent;

  Map<String, dynamic> toJson() => {
        'bondId': bondId,
        'name': name,
        'totalInterestReceived': totalInterestReceived.toJson(),
        'isin': isin,
        'couponPercent': couponPercent,
      };
}

class GoalDetailMonthsItem {
  const GoalDetailMonthsItem({required this.month, required this.target, required this.invested, required this.returns, required this.runningTotal, required this.state});

  factory GoalDetailMonthsItem.fromJson(Map<String, dynamic> json) => GoalDetailMonthsItem(
        month: json['month'] as String,
        target: Money.fromJson(json['target'] as Map<String, dynamic>),
        invested: Money.fromJson(json['invested'] as Map<String, dynamic>),
        returns: Money.fromJson(json['returns'] as Map<String, dynamic>),
        runningTotal: Money.fromJson(json['runningTotal'] as Map<String, dynamic>),
        state: GoalDetailMonthsItemState.parse(json['state']),
      );

  final String month;
  final Money target;
  final Money invested;
  final Money returns;
  final Money runningTotal;
  final GoalDetailMonthsItemState state;

  Map<String, dynamic> toJson() => {
        'month': month,
        'target': target.toJson(),
        'invested': invested.toJson(),
        'returns': returns.toJson(),
        'runningTotal': runningTotal.toJson(),
        'state': state.wire,
      };
}

enum GoalDetailMonthsItemState {
  met('met'),
  missed('missed'),
  open('open'),
  later('later'),
  notCounted('notCounted'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const GoalDetailMonthsItemState(this.wire);
  final String wire;
  static GoalDetailMonthsItemState parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class GoalDetailTotals {
  const GoalDetailTotals({required this.months, required this.completed, required this.target, required this.invested, required this.returns});

  factory GoalDetailTotals.fromJson(Map<String, dynamic> json) => GoalDetailTotals(
        months: json['months'] as int,
        completed: json['completed'] as int,
        target: Money.fromJson(json['target'] as Map<String, dynamic>),
        invested: Money.fromJson(json['invested'] as Map<String, dynamic>),
        returns: Money.fromJson(json['returns'] as Map<String, dynamic>),
      );

  final int months;
  final int completed;
  final Money target;
  final Money invested;
  final Money returns;

  Map<String, dynamic> toJson() => {
        'months': months,
        'completed': completed,
        'target': target.toJson(),
        'invested': invested.toJson(),
        'returns': returns.toJson(),
      };
}

enum GoalHealth {
  behind('behind'),
  onTrack('onTrack'),
  dueSoon('dueSoon'),
  safe('safe'),
  achieved('achieved'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const GoalHealth(this.wire);
  final String wire;
  static GoalHealth parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum GoalStatus {
  active('active'),
  achieved('achieved'),
  archived('archived'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const GoalStatus(this.wire);
  final String wire;
  static GoalStatus parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class IsinLookup {
  const IsinLookup({required this.isin, required this.state, required this.company, required this.rating, required this.agency, required this.agencyName, required this.issuerType, required this.couponPercent, required this.faceValue, required this.payoutCycle, required this.secured, required this.assetCover, required this.maturityDate, required this.noEndDate, required this.creditDay, required this.listingStatus, required this.unrated, required this.agencyRatings, required this.agenciesDiffer, required this.ratingSignals, required this.ratingHistory, required this.negativeWatches, required this.earlyEnd, required this.paidLast, required this.deepDiscount, required this.nextInterestDate, required this.nextInterestEstimated, required this.payoutPlan, required this.liquidity, required this.duplicateInWatchlist, required this.existingBroker, required this.isinLocked, required this.identitySource, required this.staleData, this.olderFacts, required this.factSources, required this.factDays, required this.fetchedAt, required this.ownValues});

  factory IsinLookup.fromJson(Map<String, dynamic> json) => IsinLookup(
        isin: json['isin'] as String,
        state: IsinLookupState.parse(json['state']),
        company: json['company'] == null ? null : json['company'] as String,
        rating: json['rating'] == null ? null : json['rating'] as String,
        agency: json['agency'] == null ? null : RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        issuerType: json['issuerType'] == null ? null : IssuerType.parse(json['issuerType']),
        couponPercent: json['couponPercent'] == null ? null : (json['couponPercent'] as num).toDouble(),
        faceValue: json['faceValue'] == null ? null : Money.fromJson(json['faceValue'] as Map<String, dynamic>),
        payoutCycle: json['payoutCycle'] == null ? null : PayoutCycle.parse(json['payoutCycle']),
        secured: json['secured'] == null ? null : json['secured'] as bool,
        assetCover: json['assetCover'] == null ? null : IsinLookupAssetCover.fromJson(json['assetCover'] as Map<String, dynamic>),
        maturityDate: json['maturityDate'] == null ? null : json['maturityDate'] as String,
        noEndDate: json['noEndDate'] as bool,
        creditDay: json['creditDay'] == null ? null : json['creditDay'] as int,
        listingStatus: json['listingStatus'] == null ? null : ListingStatus.parse(json['listingStatus']),
        unrated: json['unrated'] == null ? null : json['unrated'] as bool,
        agencyRatings: [for (final x in json['agencyRatings'] as List<dynamic>) IsinLookupAgencyRatingsItem.fromJson(x as Map<String, dynamic>)],
        agenciesDiffer: json['agenciesDiffer'] as bool,
        ratingSignals: [for (final x in json['ratingSignals'] as List<dynamic>) IsinLookupRatingSignalsItem.fromJson(x as Map<String, dynamic>)],
        ratingHistory: [for (final x in json['ratingHistory'] as List<dynamic>) IsinLookupRatingHistoryItem.fromJson(x as Map<String, dynamic>)],
        negativeWatches: [for (final x in json['negativeWatches'] as List<dynamic>) IsinLookupNegativeWatchesItem.fromJson(x as Map<String, dynamic>)],
        earlyEnd: json['earlyEnd'] == null ? null : IsinLookupEarlyEnd.fromJson(json['earlyEnd'] as Map<String, dynamic>),
        paidLast: json['paidLast'] == null ? null : IsinLookupPaidLast.parse(json['paidLast']),
        deepDiscount: json['deepDiscount'] as bool,
        nextInterestDate: json['nextInterestDate'] == null ? null : json['nextInterestDate'] as String,
        nextInterestEstimated: json['nextInterestEstimated'] == null ? null : json['nextInterestEstimated'] as bool,
        payoutPlan: PayoutPlan.fromJson(json['payoutPlan'] as Map<String, dynamic>),
        liquidity: Liquidity.fromJson(json['liquidity'] as Map<String, dynamic>),
        duplicateInWatchlist: json['duplicateInWatchlist'] == null ? null : json['duplicateInWatchlist'] as bool,
        existingBroker: json['existingBroker'] == null ? null : json['existingBroker'] as String,
        isinLocked: json['isinLocked'] as bool,
        identitySource: IsinLookupIdentitySource.parse(json['identitySource']),
        staleData: json['staleData'] as bool,
        olderFacts: json['olderFacts'] == null ? null : [for (final x in json['olderFacts'] as List<dynamic>) IsinLookupOlderFactsItem.parse(x)],
        factSources: IsinLookupFactSources.fromJson(json['factSources'] as Map<String, dynamic>),
        factDays: IsinLookupFactDays.fromJson(json['factDays'] as Map<String, dynamic>),
        fetchedAt: json['fetchedAt'] == null ? null : json['fetchedAt'] as String,
        ownValues: json['ownValues'] == null ? null : OwnValues.fromJson(json['ownValues'] as Map<String, dynamic>),
      );

  final String isin;
  final IsinLookupState state;
  final String? company;
  final String? rating;
  final RatingAgency? agency;
  final String? agencyName;
  final IssuerType? issuerType;
  final double? couponPercent;
  final Money? faceValue;
  final PayoutCycle? payoutCycle;
  final bool? secured;
  final IsinLookupAssetCover? assetCover;
  final String? maturityDate;
  final bool noEndDate;
  final int? creditDay;
  final ListingStatus? listingStatus;
  final bool? unrated;
  final List<IsinLookupAgencyRatingsItem> agencyRatings;
  final bool agenciesDiffer;
  final List<IsinLookupRatingSignalsItem> ratingSignals;
  final List<IsinLookupRatingHistoryItem> ratingHistory;
  final List<IsinLookupNegativeWatchesItem> negativeWatches;
  final IsinLookupEarlyEnd? earlyEnd;
  final IsinLookupPaidLast? paidLast;
  final bool deepDiscount;
  final String? nextInterestDate;
  final bool? nextInterestEstimated;
  final PayoutPlan payoutPlan;
  final Liquidity liquidity;
  final bool? duplicateInWatchlist;
  final String? existingBroker;
  final bool isinLocked;
  final IsinLookupIdentitySource identitySource;
  final bool staleData;
  final List<IsinLookupOlderFactsItem>? olderFacts;
  final IsinLookupFactSources factSources;
  final IsinLookupFactDays factDays;
  final String? fetchedAt;
  final OwnValues? ownValues;

  Map<String, dynamic> toJson() => {
        'isin': isin,
        'state': state.wire,
        'company': company,
        'rating': rating,
        'agency': agency == null ? null : agency!.wire,
        'agencyName': agencyName,
        'issuerType': issuerType == null ? null : issuerType!.wire,
        'couponPercent': couponPercent,
        'faceValue': faceValue == null ? null : faceValue!.toJson(),
        'payoutCycle': payoutCycle == null ? null : payoutCycle!.wire,
        'secured': secured,
        'assetCover': assetCover == null ? null : assetCover!.toJson(),
        'maturityDate': maturityDate,
        'noEndDate': noEndDate,
        'creditDay': creditDay,
        'listingStatus': listingStatus == null ? null : listingStatus!.wire,
        'unrated': unrated,
        'agencyRatings': [for (final x in agencyRatings) x.toJson()],
        'agenciesDiffer': agenciesDiffer,
        'ratingSignals': [for (final x in ratingSignals) x.toJson()],
        'ratingHistory': [for (final x in ratingHistory) x.toJson()],
        'negativeWatches': [for (final x in negativeWatches) x.toJson()],
        'earlyEnd': earlyEnd == null ? null : earlyEnd!.toJson(),
        'paidLast': paidLast == null ? null : paidLast!.wire,
        'deepDiscount': deepDiscount,
        'nextInterestDate': nextInterestDate,
        'nextInterestEstimated': nextInterestEstimated,
        'payoutPlan': payoutPlan.toJson(),
        'liquidity': liquidity.toJson(),
        'duplicateInWatchlist': duplicateInWatchlist,
        'existingBroker': existingBroker,
        'isinLocked': isinLocked,
        'identitySource': identitySource.wire,
        'staleData': staleData,
        if (olderFacts != null) 'olderFacts': [for (final x in olderFacts!) x.wire],
        'factSources': factSources.toJson(),
        'factDays': factDays.toJson(),
        'fetchedAt': fetchedAt,
        'ownValues': ownValues == null ? null : ownValues!.toJson(),
      };
}

class IsinLookupAgencyRatingsItem {
  const IsinLookupAgencyRatingsItem({required this.agency, required this.agencyName, required this.rating, required this.ratedOn, required this.source, required this.saidOn});

  factory IsinLookupAgencyRatingsItem.fromJson(Map<String, dynamic> json) => IsinLookupAgencyRatingsItem(
        agency: RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        rating: json['rating'] as String,
        ratedOn: json['ratedOn'] == null ? null : json['ratedOn'] as String,
        source: json['source'] == null ? null : SourceCode.parse(json['source']),
        saidOn: json['saidOn'] == null ? null : json['saidOn'] as String,
      );

  final RatingAgency agency;
  final String? agencyName;
  final String rating;
  final String? ratedOn;
  final SourceCode? source;
  final String? saidOn;

  Map<String, dynamic> toJson() => {
        'agency': agency.wire,
        'agencyName': agencyName,
        'rating': rating,
        'ratedOn': ratedOn,
        'source': source == null ? null : source!.wire,
        'saidOn': saidOn,
      };
}

class IsinLookupAssetCover {
  const IsinLookupAssetCover({required this.percent, required this.covers, required this.text});

  factory IsinLookupAssetCover.fromJson(Map<String, dynamic> json) => IsinLookupAssetCover(
        percent: json['percent'] == null ? null : (json['percent'] as num).toDouble(),
        covers: json['covers'] == null ? null : IsinLookupAssetCoverCovers.parse(json['covers']),
        text: json['text'] == null ? null : json['text'] as String,
      );

  final double? percent;
  final IsinLookupAssetCoverCovers? covers;
  final String? text;

  Map<String, dynamic> toJson() => {
        'percent': percent,
        'covers': covers == null ? null : covers!.wire,
        'text': text,
      };
}

enum IsinLookupAssetCoverCovers {
  principal('principal'),
  principalAndInterest('principalAndInterest'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const IsinLookupAssetCoverCovers(this.wire);
  final String wire;
  static IsinLookupAssetCoverCovers parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class IsinLookupEarlyEnd {
  const IsinLookupEarlyEnd({required this.from});

  factory IsinLookupEarlyEnd.fromJson(Map<String, dynamic> json) => IsinLookupEarlyEnd(
        from: json['from'] == null ? null : json['from'] as String,
      );

  final String? from;

  Map<String, dynamic> toJson() => {
        'from': from,
      };
}

class IsinLookupFactDays {
  const IsinLookupFactDays({required this.company, required this.rating, required this.agency, required this.issuerType, required this.couponPercent, required this.faceValue, required this.payoutCycle, required this.secured, required this.assetCover, required this.maturityDate, required this.creditDay, required this.listingStatus, required this.earlyEnd, required this.paidLast});

  factory IsinLookupFactDays.fromJson(Map<String, dynamic> json) => IsinLookupFactDays(
        company: json['company'] == null ? null : json['company'] as String,
        rating: json['rating'] == null ? null : json['rating'] as String,
        agency: json['agency'] == null ? null : json['agency'] as String,
        issuerType: json['issuerType'] == null ? null : json['issuerType'] as String,
        couponPercent: json['couponPercent'] == null ? null : json['couponPercent'] as String,
        faceValue: json['faceValue'] == null ? null : json['faceValue'] as String,
        payoutCycle: json['payoutCycle'] == null ? null : json['payoutCycle'] as String,
        secured: json['secured'] == null ? null : json['secured'] as String,
        assetCover: json['assetCover'] == null ? null : json['assetCover'] as String,
        maturityDate: json['maturityDate'] == null ? null : json['maturityDate'] as String,
        creditDay: json['creditDay'] == null ? null : json['creditDay'] as String,
        listingStatus: json['listingStatus'] == null ? null : json['listingStatus'] as String,
        earlyEnd: json['earlyEnd'] == null ? null : json['earlyEnd'] as String,
        paidLast: json['paidLast'] == null ? null : json['paidLast'] as String,
      );

  final String? company;
  final String? rating;
  final String? agency;
  final String? issuerType;
  final String? couponPercent;
  final String? faceValue;
  final String? payoutCycle;
  final String? secured;
  final String? assetCover;
  final String? maturityDate;
  final String? creditDay;
  final String? listingStatus;
  final String? earlyEnd;
  final String? paidLast;

  Map<String, dynamic> toJson() => {
        'company': company,
        'rating': rating,
        'agency': agency,
        'issuerType': issuerType,
        'couponPercent': couponPercent,
        'faceValue': faceValue,
        'payoutCycle': payoutCycle,
        'secured': secured,
        'assetCover': assetCover,
        'maturityDate': maturityDate,
        'creditDay': creditDay,
        'listingStatus': listingStatus,
        'earlyEnd': earlyEnd,
        'paidLast': paidLast,
      };
}

class IsinLookupFactSources {
  const IsinLookupFactSources({required this.company, required this.rating, required this.agency, required this.issuerType, required this.couponPercent, required this.faceValue, required this.payoutCycle, required this.secured, required this.assetCover, required this.maturityDate, required this.creditDay, required this.listingStatus, required this.earlyEnd, required this.paidLast});

  factory IsinLookupFactSources.fromJson(Map<String, dynamic> json) => IsinLookupFactSources(
        company: json['company'] == null ? null : SourceCode.parse(json['company']),
        rating: json['rating'] == null ? null : SourceCode.parse(json['rating']),
        agency: json['agency'] == null ? null : SourceCode.parse(json['agency']),
        issuerType: json['issuerType'] == null ? null : SourceCode.parse(json['issuerType']),
        couponPercent: json['couponPercent'] == null ? null : SourceCode.parse(json['couponPercent']),
        faceValue: json['faceValue'] == null ? null : SourceCode.parse(json['faceValue']),
        payoutCycle: json['payoutCycle'] == null ? null : SourceCode.parse(json['payoutCycle']),
        secured: json['secured'] == null ? null : SourceCode.parse(json['secured']),
        assetCover: json['assetCover'] == null ? null : SourceCode.parse(json['assetCover']),
        maturityDate: json['maturityDate'] == null ? null : SourceCode.parse(json['maturityDate']),
        creditDay: json['creditDay'] == null ? null : SourceCode.parse(json['creditDay']),
        listingStatus: json['listingStatus'] == null ? null : SourceCode.parse(json['listingStatus']),
        earlyEnd: json['earlyEnd'] == null ? null : SourceCode.parse(json['earlyEnd']),
        paidLast: json['paidLast'] == null ? null : SourceCode.parse(json['paidLast']),
      );

  final SourceCode? company;
  final SourceCode? rating;
  final SourceCode? agency;
  final SourceCode? issuerType;
  final SourceCode? couponPercent;
  final SourceCode? faceValue;
  final SourceCode? payoutCycle;
  final SourceCode? secured;
  final SourceCode? assetCover;
  final SourceCode? maturityDate;
  final SourceCode? creditDay;
  final SourceCode? listingStatus;
  final SourceCode? earlyEnd;
  final SourceCode? paidLast;

  Map<String, dynamic> toJson() => {
        'company': company == null ? null : company!.wire,
        'rating': rating == null ? null : rating!.wire,
        'agency': agency == null ? null : agency!.wire,
        'issuerType': issuerType == null ? null : issuerType!.wire,
        'couponPercent': couponPercent == null ? null : couponPercent!.wire,
        'faceValue': faceValue == null ? null : faceValue!.wire,
        'payoutCycle': payoutCycle == null ? null : payoutCycle!.wire,
        'secured': secured == null ? null : secured!.wire,
        'assetCover': assetCover == null ? null : assetCover!.wire,
        'maturityDate': maturityDate == null ? null : maturityDate!.wire,
        'creditDay': creditDay == null ? null : creditDay!.wire,
        'listingStatus': listingStatus == null ? null : listingStatus!.wire,
        'earlyEnd': earlyEnd == null ? null : earlyEnd!.wire,
        'paidLast': paidLast == null ? null : paidLast!.wire,
      };
}

enum IsinLookupIdentitySource {
  fetch('fetch'),
  user('user'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const IsinLookupIdentitySource(this.wire);
  final String wire;
  static IsinLookupIdentitySource parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class IsinLookupNegativeWatchesItem {
  const IsinLookupNegativeWatchesItem({required this.agency, required this.agencyName});

  factory IsinLookupNegativeWatchesItem.fromJson(Map<String, dynamic> json) => IsinLookupNegativeWatchesItem(
        agency: RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
      );

  final RatingAgency agency;
  final String? agencyName;

  Map<String, dynamic> toJson() => {
        'agency': agency.wire,
        'agencyName': agencyName,
      };
}

enum IsinLookupOlderFactsItem {
  company('company'),
  rating('rating'),
  couponPercent('couponPercent'),
  faceValue('faceValue'),
  payoutCycle('payoutCycle'),
  issuerType('issuerType'),
  listingStatus('listingStatus'),
  maturityDate('maturityDate'),
  creditDay('creditDay'),
  secured('secured'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const IsinLookupOlderFactsItem(this.wire);
  final String wire;
  static IsinLookupOlderFactsItem parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum IsinLookupPaidLast {
  subordinated('subordinated'),
  perpetual('perpetual'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const IsinLookupPaidLast(this.wire);
  final String wire;
  static IsinLookupPaidLast parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class IsinLookupRatingHistoryItem {
  const IsinLookupRatingHistoryItem({required this.agency, required this.agencyName, required this.changes, required this.latest});

  factory IsinLookupRatingHistoryItem.fromJson(Map<String, dynamic> json) => IsinLookupRatingHistoryItem(
        agency: RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        changes: [for (final x in json['changes'] as List<dynamic>) IsinLookupRatingHistoryItemChangesItem.fromJson(x as Map<String, dynamic>)],
        latest: json['latest'] == null ? null : IsinLookupRatingHistoryItemLatest.fromJson(json['latest'] as Map<String, dynamic>),
      );

  final RatingAgency agency;
  final String? agencyName;
  final List<IsinLookupRatingHistoryItemChangesItem> changes;
  final IsinLookupRatingHistoryItemLatest? latest;

  Map<String, dynamic> toJson() => {
        'agency': agency.wire,
        'agencyName': agencyName,
        'changes': [for (final x in changes) x.toJson()],
        'latest': latest == null ? null : latest!.toJson(),
      };
}

class IsinLookupRatingHistoryItemChangesItem {
  const IsinLookupRatingHistoryItemChangesItem({required this.rating, required this.on, required this.change});

  factory IsinLookupRatingHistoryItemChangesItem.fromJson(Map<String, dynamic> json) => IsinLookupRatingHistoryItemChangesItem(
        rating: json['rating'] == null ? null : json['rating'] as String,
        on: json['on'] == null ? null : json['on'] as String,
        change: IsinLookupRatingHistoryItemChangesItemChange.parse(json['change']),
      );

  final String? rating;
  final String? on;
  final IsinLookupRatingHistoryItemChangesItemChange change;

  Map<String, dynamic> toJson() => {
        'rating': rating,
        'on': on,
        'change': change.wire,
      };
}

enum IsinLookupRatingHistoryItemChangesItemChange {
  lowered('lowered'),
  raised('raised'),
  firstRating('firstRating'),
  firstKnown('firstKnown'),
  withdrawn('withdrawn'),
  ratedAgain('ratedAgain'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const IsinLookupRatingHistoryItemChangesItemChange(this.wire);
  final String wire;
  static IsinLookupRatingHistoryItemChangesItemChange parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class IsinLookupRatingHistoryItemLatest {
  const IsinLookupRatingHistoryItemLatest({required this.rating, required this.on});

  factory IsinLookupRatingHistoryItemLatest.fromJson(Map<String, dynamic> json) => IsinLookupRatingHistoryItemLatest(
        rating: json['rating'] as String,
        on: json['on'] as String,
      );

  final String rating;
  final String on;

  Map<String, dynamic> toJson() => {
        'rating': rating,
        'on': on,
      };
}

class IsinLookupRatingSignalsItem {
  const IsinLookupRatingSignalsItem({required this.agency, required this.agencyName, required this.signal, required this.from, required this.to, required this.on, required this.first});

  factory IsinLookupRatingSignalsItem.fromJson(Map<String, dynamic> json) => IsinLookupRatingSignalsItem(
        agency: RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        signal: IsinLookupRatingSignalsItemSignal.parse(json['signal']),
        from: json['from'] == null ? null : json['from'] as String,
        to: json['to'] == null ? null : json['to'] as String,
        on: json['on'] == null ? null : json['on'] as String,
        first: json['first'] == null ? null : IsinLookupRatingSignalsItemFirst.fromJson(json['first'] as Map<String, dynamic>),
      );

  final RatingAgency agency;
  final String? agencyName;
  final IsinLookupRatingSignalsItemSignal signal;
  final String? from;
  final String? to;
  final String? on;
  final IsinLookupRatingSignalsItemFirst? first;

  Map<String, dynamic> toJson() => {
        'agency': agency.wire,
        'agencyName': agencyName,
        'signal': signal.wire,
        'from': from,
        'to': to,
        'on': on,
        'first': first == null ? null : first!.toJson(),
      };
}

class IsinLookupRatingSignalsItemFirst {
  const IsinLookupRatingSignalsItemFirst({required this.rating, required this.on, required this.isFirstRating});

  factory IsinLookupRatingSignalsItemFirst.fromJson(Map<String, dynamic> json) => IsinLookupRatingSignalsItemFirst(
        rating: json['rating'] as String,
        on: json['on'] == null ? null : json['on'] as String,
        isFirstRating: json['isFirstRating'] as bool,
      );

  final String rating;
  final String? on;
  final bool isFirstRating;

  Map<String, dynamic> toJson() => {
        'rating': rating,
        'on': on,
        'isFirstRating': isFirstRating,
      };
}

enum IsinLookupRatingSignalsItemSignal {
  lowered('lowered'),
  belowFirst('belowFirst'),
  raised('raised'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const IsinLookupRatingSignalsItemSignal(this.wire);
  final String wire;
  static IsinLookupRatingSignalsItemSignal parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum IsinLookupState {
  found('found'),
  checking('checking'),
  offline('offline'),
  notFound('notFound'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const IsinLookupState(this.wire);
  final String wire;
  static IsinLookupState parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum IssuerType {
  corporateBond('corporate_bond'),
  ncd('ncd'),
  sdi('sdi'),
  government('government'),
  fd('fd'),
  nbfc('nbfc'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const IssuerType(this.wire);
  final String wire;
  static IssuerType parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class LinkGoalRequest {
  const LinkGoalRequest({required this.goalId});

  factory LinkGoalRequest.fromJson(Map<String, dynamic> json) => LinkGoalRequest(
        goalId: json['goalId'] as String,
      );

  final String goalId;

  Map<String, dynamic> toJson() => {
        'goalId': goalId,
      };
}

class Liquidity {
  const Liquidity({required this.reading, required this.grade, required this.daysKnown, required this.daysTraded, required this.lastTradedOn, required this.lastPrice, required this.bondsTraded, required this.valueTraded, required this.trades, required this.bondsPerTradedDay, required this.latestDays, required this.asOf});

  factory Liquidity.fromJson(Map<String, dynamic> json) => Liquidity(
        reading: json['reading'] as bool,
        grade: json['grade'] == null ? null : LiquidityGrade.parse(json['grade']),
        daysKnown: json['daysKnown'] as int,
        daysTraded: json['daysTraded'] as int,
        lastTradedOn: json['lastTradedOn'] == null ? null : json['lastTradedOn'] as String,
        lastPrice: json['lastPrice'] == null ? null : Money.fromJson(json['lastPrice'] as Map<String, dynamic>),
        bondsTraded: json['bondsTraded'] as int,
        valueTraded: Money.fromJson(json['valueTraded'] as Map<String, dynamic>),
        trades: json['trades'] as int,
        bondsPerTradedDay: json['bondsPerTradedDay'] == null ? null : json['bondsPerTradedDay'] as int,
        latestDays: [for (final x in json['latestDays'] as List<dynamic>) LiquidityLatestDaysItem.fromJson(x as Map<String, dynamic>)],
        asOf: json['asOf'] == null ? null : json['asOf'] as String,
      );

  final bool reading;
  final LiquidityGrade? grade;
  final int daysKnown;
  final int daysTraded;
  final String? lastTradedOn;
  final Money? lastPrice;
  final int bondsTraded;
  final Money valueTraded;
  final int trades;
  final int? bondsPerTradedDay;
  final List<LiquidityLatestDaysItem> latestDays;
  final String? asOf;

  Map<String, dynamic> toJson() => {
        'reading': reading,
        'grade': grade == null ? null : grade!.wire,
        'daysKnown': daysKnown,
        'daysTraded': daysTraded,
        'lastTradedOn': lastTradedOn,
        'lastPrice': lastPrice == null ? null : lastPrice!.toJson(),
        'bondsTraded': bondsTraded,
        'valueTraded': valueTraded.toJson(),
        'trades': trades,
        'bondsPerTradedDay': bondsPerTradedDay,
        'latestDays': [for (final x in latestDays) x.toJson()],
        'asOf': asOf,
      };
}

enum LiquidityGrade {
  liquid('liquid'),
  active('active'),
  thin('thin'),
  noTrades('noTrades'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const LiquidityGrade(this.wire);
  final String wire;
  static LiquidityGrade parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class LiquidityLatestDaysItem {
  const LiquidityLatestDaysItem({required this.on, required this.bonds, required this.price, required this.value});

  factory LiquidityLatestDaysItem.fromJson(Map<String, dynamic> json) => LiquidityLatestDaysItem(
        on: json['on'] as String,
        bonds: json['bonds'] as int,
        price: json['price'] == null ? null : Money.fromJson(json['price'] as Map<String, dynamic>),
        value: Money.fromJson(json['value'] as Map<String, dynamic>),
      );

  final String on;
  final int bonds;
  final Money? price;
  final Money value;

  Map<String, dynamic> toJson() => {
        'on': on,
        'bonds': bonds,
        'price': price == null ? null : price!.toJson(),
        'value': value.toJson(),
      };
}

enum ListingStatus {
  listed('listed'),
  unlisted('unlisted'),
  unknown('unknown'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const ListingStatus(this.wire);
  final String wire;
  static ListingStatus parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class Money {
  const Money({required this.amountMinor, required this.currency});

  factory Money.fromJson(Map<String, dynamic> json) => Money(
        amountMinor: json['amountMinor'] as int,
        currency: json['currency'] as String,
      );

  final int amountMinor;
  final String currency;

  Map<String, dynamic> toJson() => {
        'amountMinor': amountMinor,
        'currency': currency,
      };
}

class MoveBondRequest {
  const MoveBondRequest({required this.target, required this.quantity, required this.amount, required this.executionDate, this.brokerRef, this.goalId, this.creditDay, this.payouts, this.limitOverride});

  factory MoveBondRequest.fromJson(Map<String, dynamic> json) => MoveBondRequest(
        target: json['target'] as String,
        quantity: json['quantity'] as int,
        amount: Money.fromJson(json['amount'] as Map<String, dynamic>),
        executionDate: json['executionDate'] as String,
        brokerRef: json['brokerRef'] == null ? null : json['brokerRef'] as String,
        goalId: !json.containsKey('goalId') ? null : Sent(json['goalId'] == null ? null : json['goalId'] as String),
        creditDay: json['creditDay'] == null ? null : json['creditDay'] as int,
        payouts: json['payouts'] == null ? null : [for (final x in json['payouts'] as List<dynamic>) MoveBondRequestPayoutsItem.fromJson(x as Map<String, dynamic>)],
        limitOverride: !json.containsKey('limitOverride') ? null : Sent(json['limitOverride'] == null ? null : Money.fromJson(json['limitOverride'] as Map<String, dynamic>)),
      );

  final String target;
  final int quantity;
  final Money amount;
  final String executionDate;
  final String? brokerRef;
  final Sent<String>? goalId;
  final int? creditDay;
  final List<MoveBondRequestPayoutsItem>? payouts;
  final Sent<Money>? limitOverride;

  Map<String, dynamic> toJson() => {
        'target': target,
        'quantity': quantity,
        'amount': amount.toJson(),
        'executionDate': executionDate,
        if (brokerRef != null) 'brokerRef': brokerRef,
        if (goalId != null) 'goalId': goalId!.value,
        if (creditDay != null) 'creditDay': creditDay,
        if (payouts != null) 'payouts': [for (final x in payouts!) x.toJson()],
        if (limitOverride != null) 'limitOverride': limitOverride!.value == null ? null : limitOverride!.value!.toJson(),
      };
}

class MoveBondRequestPayoutsItem {
  const MoveBondRequestPayoutsItem({required this.month, this.notForMe, this.amount, this.paymentType, this.tdsApplied});

  factory MoveBondRequestPayoutsItem.fromJson(Map<String, dynamic> json) => MoveBondRequestPayoutsItem(
        month: json['month'] as String,
        notForMe: json['notForMe'] == null ? null : json['notForMe'] as bool,
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
        paymentType: json['paymentType'] == null ? null : PayoutType.parse(json['paymentType']),
        tdsApplied: json['tdsApplied'] == null ? null : json['tdsApplied'] as bool,
      );

  final String month;
  final bool? notForMe;
  final Money? amount;
  final PayoutType? paymentType;
  final bool? tdsApplied;

  Map<String, dynamic> toJson() => {
        'month': month,
        if (notForMe != null) 'notForMe': notForMe,
        if (amount != null) 'amount': amount!.toJson(),
        if (paymentType != null) 'paymentType': paymentType!.wire,
        if (tdsApplied != null) 'tdsApplied': tdsApplied,
      };
}

enum NeededFact {
  company('company'),
  rating('rating'),
  agency('agency'),
  couponPercent('couponPercent'),
  expectedYieldPercent('expectedYieldPercent'),
  faceValue('faceValue'),
  payoutCycle('payoutCycle'),
  issuerType('issuerType'),
  listingStatus('listingStatus'),
  maturityDate('maturityDate'),
  creditDay('creditDay'),
  secured('secured'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const NeededFact(this.wire);
  final String wire;
  static NeededFact parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class OwnValues {
  const OwnValues({required this.company, required this.rating, required this.agency, required this.unrated, required this.couponPercent, required this.faceValue, required this.payoutCycle, required this.issuerType, required this.listingStatus, required this.maturityDate, required this.noEndDate, required this.creditDay, required this.secured});

  factory OwnValues.fromJson(Map<String, dynamic> json) => OwnValues(
        company: json['company'] == null ? null : json['company'] as String,
        rating: json['rating'] == null ? null : json['rating'] as String,
        agency: json['agency'] == null ? null : RatingAgency.parse(json['agency']),
        unrated: json['unrated'] as bool,
        couponPercent: json['couponPercent'] == null ? null : (json['couponPercent'] as num).toDouble(),
        faceValue: json['faceValue'] == null ? null : BondAmount.fromJson(json['faceValue'] as Map<String, dynamic>),
        payoutCycle: json['payoutCycle'] == null ? null : PayoutCycle.parse(json['payoutCycle']),
        issuerType: json['issuerType'] == null ? null : IssuerType.parse(json['issuerType']),
        listingStatus: json['listingStatus'] == null ? null : OwnValuesListingStatus.parse(json['listingStatus']),
        maturityDate: json['maturityDate'] == null ? null : json['maturityDate'] as String,
        noEndDate: json['noEndDate'] as bool,
        creditDay: json['creditDay'] == null ? null : json['creditDay'] as int,
        secured: json['secured'] == null ? null : json['secured'] as bool,
      );

  final String? company;
  final String? rating;
  final RatingAgency? agency;
  final bool unrated;
  final double? couponPercent;
  final BondAmount? faceValue;
  final PayoutCycle? payoutCycle;
  final IssuerType? issuerType;
  final OwnValuesListingStatus? listingStatus;
  final String? maturityDate;
  final bool noEndDate;
  final int? creditDay;
  final bool? secured;

  Map<String, dynamic> toJson() => {
        'company': company,
        'rating': rating,
        'agency': agency == null ? null : agency!.wire,
        'unrated': unrated,
        'couponPercent': couponPercent,
        'faceValue': faceValue == null ? null : faceValue!.toJson(),
        'payoutCycle': payoutCycle == null ? null : payoutCycle!.wire,
        'issuerType': issuerType == null ? null : issuerType!.wire,
        'listingStatus': listingStatus == null ? null : listingStatus!.wire,
        'maturityDate': maturityDate,
        'noEndDate': noEndDate,
        'creditDay': creditDay,
        'secured': secured,
      };
}

enum OwnValuesListingStatus {
  listed('listed'),
  unlisted('unlisted'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const OwnValuesListingStatus(this.wire);
  final String wire;
  static OwnValuesListingStatus parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class Payment {
  const Payment({required this.id, required this.bondId, required this.month, required this.amount, required this.paid, required this.tdsApplied, required this.paymentType, required this.cycleNumber, required this.scheduledGross, required this.expectedNet, required this.interest, required this.principal, required this.tds, required this.creditDate, required this.remarksChip, required this.note, required this.exitDate, required this.liquidationProceeds, required this.exitReasonChip, required this.exitRemark, required this.updatedAt, required this.notForMe});

  factory Payment.fromJson(Map<String, dynamic> json) => Payment(
        id: json['id'] as String,
        bondId: json['bondId'] as String,
        month: json['month'] as String,
        amount: Money.fromJson(json['amount'] as Map<String, dynamic>),
        paid: json['paid'] as bool,
        tdsApplied: json['tdsApplied'] as bool,
        paymentType: json['paymentType'] == null ? null : PayoutType.parse(json['paymentType']),
        cycleNumber: json['cycleNumber'] == null ? null : json['cycleNumber'] as int,
        scheduledGross: json['scheduledGross'] == null ? null : Money.fromJson(json['scheduledGross'] as Map<String, dynamic>),
        expectedNet: json['expectedNet'] == null ? null : Money.fromJson(json['expectedNet'] as Map<String, dynamic>),
        interest: json['interest'] == null ? null : Money.fromJson(json['interest'] as Map<String, dynamic>),
        principal: json['principal'] == null ? null : Money.fromJson(json['principal'] as Map<String, dynamic>),
        tds: json['tds'] == null ? null : Money.fromJson(json['tds'] as Map<String, dynamic>),
        creditDate: json['creditDate'] == null ? null : json['creditDate'] as String,
        remarksChip: json['remarksChip'] == null ? null : RemarksChip.parse(json['remarksChip']),
        note: json['note'] == null ? null : json['note'] as String,
        exitDate: json['exitDate'] == null ? null : json['exitDate'] as String,
        liquidationProceeds: json['liquidationProceeds'] == null ? null : Money.fromJson(json['liquidationProceeds'] as Map<String, dynamic>),
        exitReasonChip: json['exitReasonChip'] == null ? null : ExitReasonChip.parse(json['exitReasonChip']),
        exitRemark: json['exitRemark'] == null ? null : json['exitRemark'] as String,
        updatedAt: json['updatedAt'] as String,
        notForMe: json['notForMe'] as bool,
      );

  final String id;
  final String bondId;
  final String month;
  final Money amount;
  final bool paid;
  final bool tdsApplied;
  final PayoutType? paymentType;
  final int? cycleNumber;
  final Money? scheduledGross;
  final Money? expectedNet;
  final Money? interest;
  final Money? principal;
  final Money? tds;
  final String? creditDate;
  final RemarksChip? remarksChip;
  final String? note;
  final String? exitDate;
  final Money? liquidationProceeds;
  final ExitReasonChip? exitReasonChip;
  final String? exitRemark;
  final String updatedAt;
  final bool notForMe;

  Map<String, dynamic> toJson() => {
        'id': id,
        'bondId': bondId,
        'month': month,
        'amount': amount.toJson(),
        'paid': paid,
        'tdsApplied': tdsApplied,
        'paymentType': paymentType == null ? null : paymentType!.wire,
        'cycleNumber': cycleNumber,
        'scheduledGross': scheduledGross == null ? null : scheduledGross!.toJson(),
        'expectedNet': expectedNet == null ? null : expectedNet!.toJson(),
        'interest': interest == null ? null : interest!.toJson(),
        'principal': principal == null ? null : principal!.toJson(),
        'tds': tds == null ? null : tds!.toJson(),
        'creditDate': creditDate,
        'remarksChip': remarksChip == null ? null : remarksChip!.wire,
        'note': note,
        'exitDate': exitDate,
        'liquidationProceeds': liquidationProceeds == null ? null : liquidationProceeds!.toJson(),
        'exitReasonChip': exitReasonChip == null ? null : exitReasonChip!.wire,
        'exitRemark': exitRemark,
        'updatedAt': updatedAt,
        'notForMe': notForMe,
      };
}

enum PayoutCycle {
  monthly('monthly'),
  quarterly('quarterly'),
  halfYearly('halfYearly'),
  annual('annual'),
  atMaturity('atMaturity'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const PayoutCycle(this.wire);
  final String wire;
  static PayoutCycle parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class PayoutPlan {
  const PayoutPlan({required this.maturityDate, required this.noEndDate, required this.ended, required this.monthsLeft, required this.daysLeft, required this.endsSoon, required this.paymentsLeft, required this.nextInterestDate, required this.nextInterestEstimated});

  factory PayoutPlan.fromJson(Map<String, dynamic> json) => PayoutPlan(
        maturityDate: json['maturityDate'] == null ? null : json['maturityDate'] as String,
        noEndDate: json['noEndDate'] as bool,
        ended: json['ended'] as bool,
        monthsLeft: json['monthsLeft'] == null ? null : json['monthsLeft'] as int,
        daysLeft: json['daysLeft'] == null ? null : json['daysLeft'] as int,
        endsSoon: json['endsSoon'] as bool,
        paymentsLeft: json['paymentsLeft'] == null ? null : json['paymentsLeft'] as int,
        nextInterestDate: json['nextInterestDate'] == null ? null : json['nextInterestDate'] as String,
        nextInterestEstimated: json['nextInterestEstimated'] == null ? null : json['nextInterestEstimated'] as bool,
      );

  final String? maturityDate;
  final bool noEndDate;
  final bool ended;
  final int? monthsLeft;
  final int? daysLeft;
  final bool endsSoon;
  final int? paymentsLeft;
  final String? nextInterestDate;
  final bool? nextInterestEstimated;

  Map<String, dynamic> toJson() => {
        'maturityDate': maturityDate,
        'noEndDate': noEndDate,
        'ended': ended,
        'monthsLeft': monthsLeft,
        'daysLeft': daysLeft,
        'endsSoon': endsSoon,
        'paymentsLeft': paymentsLeft,
        'nextInterestDate': nextInterestDate,
        'nextInterestEstimated': nextInterestEstimated,
      };
}

class PayoutSchedulePage {
  const PayoutSchedulePage({required this.items, required this.nextCursor});

  factory PayoutSchedulePage.fromJson(Map<String, dynamic> json) => PayoutSchedulePage(
        items: [for (final x in json['items'] as List<dynamic>) PayoutSchedulePageItemsItem.fromJson(x as Map<String, dynamic>)],
        nextCursor: json['nextCursor'] == null ? null : json['nextCursor'] as String,
      );

  final List<PayoutSchedulePageItemsItem> items;
  final String? nextCursor;

  Map<String, dynamic> toJson() => {
        'items': [for (final x in items) x.toJson()],
        'nextCursor': nextCursor,
      };
}

class PayoutSchedulePageItemsItem {
  const PayoutSchedulePageItemsItem({required this.bondId, required this.isin, required this.company, required this.month, required this.kind, required this.date, required this.amount, required this.paymentId});

  factory PayoutSchedulePageItemsItem.fromJson(Map<String, dynamic> json) => PayoutSchedulePageItemsItem(
        bondId: json['bondId'] as String,
        isin: json['isin'] as String,
        company: json['company'] as String,
        month: json['month'] as String,
        kind: PayoutSchedulePageItemsItemKind.parse(json['kind']),
        date: json['date'] == null ? null : json['date'] as String,
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
        paymentId: json['paymentId'] == null ? null : json['paymentId'] as String,
      );

  final String bondId;
  final String isin;
  final String company;
  final String month;
  final PayoutSchedulePageItemsItemKind kind;
  final String? date;
  final Money? amount;
  final String? paymentId;

  Map<String, dynamic> toJson() => {
        'bondId': bondId,
        'isin': isin,
        'company': company,
        'month': month,
        'kind': kind.wire,
        'date': date,
        'amount': amount == null ? null : amount!.toJson(),
        'paymentId': paymentId,
      };
}

enum PayoutSchedulePageItemsItemKind {
  sched('sched'),
  paid('paid'),
  matured('matured'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const PayoutSchedulePageItemsItemKind(this.wire);
  final String wire;
  static PayoutSchedulePageItemsItemKind parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum PayoutState {
  paid('paid'),
  notForMe('notForMe'),
  due('due'),
  scheduled('scheduled'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const PayoutState(this.wire);
  final String wire;
  static PayoutState parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum PayoutType {
  interestAfterTds('interestAfterTds'),
  grossInterest('grossInterest'),
  interestPlusPrincipal('interestPlusPrincipal'),
  principalOnly('principalOnly'),
  maturityRedemption('maturityRedemption'),
  earlyExit('earlyExit'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const PayoutType(this.wire);
  final String wire;
  static PayoutType parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class PlannedPayouts {
  const PlannedPayouts({required this.payouts, required this.maximumAmount});

  factory PlannedPayouts.fromJson(Map<String, dynamic> json) => PlannedPayouts(
        payouts: [for (final x in json['payouts'] as List<dynamic>) PlannedPayoutsPayoutsItem.fromJson(x as Map<String, dynamic>)],
        maximumAmount: Money.fromJson(json['maximumAmount'] as Map<String, dynamic>),
      );

  final List<PlannedPayoutsPayoutsItem> payouts;
  final Money maximumAmount;

  Map<String, dynamic> toJson() => {
        'payouts': [for (final x in payouts) x.toJson()],
        'maximumAmount': maximumAmount.toJson(),
      };
}

class PlannedPayoutsPayoutsItem {
  const PlannedPayoutsPayoutsItem({required this.cycleNumber, required this.month, required this.date, required this.interest, required this.tds, required this.principal, required this.net});

  factory PlannedPayoutsPayoutsItem.fromJson(Map<String, dynamic> json) => PlannedPayoutsPayoutsItem(
        cycleNumber: json['cycleNumber'] as int,
        month: json['month'] as String,
        date: json['date'] as String,
        interest: Money.fromJson(json['interest'] as Map<String, dynamic>),
        tds: Money.fromJson(json['tds'] as Map<String, dynamic>),
        principal: Money.fromJson(json['principal'] as Map<String, dynamic>),
        net: Money.fromJson(json['net'] as Map<String, dynamic>),
      );

  final int cycleNumber;
  final String month;
  final String date;
  final Money interest;
  final Money tds;
  final Money principal;
  final Money net;

  Map<String, dynamic> toJson() => {
        'cycleNumber': cycleNumber,
        'month': month,
        'date': date,
        'interest': interest.toJson(),
        'tds': tds.toJson(),
        'principal': principal.toJson(),
        'net': net.toJson(),
      };
}

class PortfolioCashflowMatrix {
  const PortfolioCashflowMatrix({required this.cy, required this.months, required this.rows, required this.totalInflow, required this.years});

  factory PortfolioCashflowMatrix.fromJson(Map<String, dynamic> json) => PortfolioCashflowMatrix(
        cy: json['cy'] as String,
        months: [for (final x in json['months'] as List<dynamic>) x as String],
        rows: [for (final x in json['rows'] as List<dynamic>) PortfolioCashflowMatrixRowsItem.fromJson(x as Map<String, dynamic>)],
        totalInflow: [for (final x in json['totalInflow'] as List<dynamic>) PortfolioCashflowMatrixTotalInflowItem.fromJson(x as Map<String, dynamic>)],
        years: [for (final x in json['years'] as List<dynamic>) x as String],
      );

  final String cy;
  final List<String> months;
  final List<PortfolioCashflowMatrixRowsItem> rows;
  final List<PortfolioCashflowMatrixTotalInflowItem> totalInflow;
  final List<String> years;

  Map<String, dynamic> toJson() => {
        'cy': cy,
        'months': [for (final x in months) x],
        'rows': [for (final x in rows) x.toJson()],
        'totalInflow': [for (final x in totalInflow) x.toJson()],
        'years': [for (final x in years) x],
      };
}

class PortfolioCashflowMatrixRowsItem {
  const PortfolioCashflowMatrixRowsItem({required this.issuer, required this.isin, required this.cells, required this.bondId, required this.status, required this.rating, required this.ratingLowered, required this.purchaseDate, required this.lastMonth});

  factory PortfolioCashflowMatrixRowsItem.fromJson(Map<String, dynamic> json) => PortfolioCashflowMatrixRowsItem(
        issuer: json['issuer'] as String,
        isin: json['isin'] as String,
        cells: [for (final x in json['cells'] as List<dynamic>) PortfolioCashflowMatrixRowsItemCellsItem.fromJson(x as Map<String, dynamic>)],
        bondId: json['bondId'] as String,
        status: BondStatus.parse(json['status']),
        rating: json['rating'] == null ? null : json['rating'] as String,
        ratingLowered: json['ratingLowered'] as bool,
        purchaseDate: json['purchaseDate'] as String,
        lastMonth: json['lastMonth'] == null ? null : json['lastMonth'] as String,
      );

  final String issuer;
  final String isin;
  final List<PortfolioCashflowMatrixRowsItemCellsItem> cells;
  final String bondId;
  final BondStatus status;
  final String? rating;
  final bool ratingLowered;
  final String purchaseDate;
  final String? lastMonth;

  Map<String, dynamic> toJson() => {
        'issuer': issuer,
        'isin': isin,
        'cells': [for (final x in cells) x.toJson()],
        'bondId': bondId,
        'status': status.wire,
        'rating': rating,
        'ratingLowered': ratingLowered,
        'purchaseDate': purchaseDate,
        'lastMonth': lastMonth,
      };
}

class PortfolioCashflowMatrixRowsItemCellsItem {
  const PortfolioCashflowMatrixRowsItemCellsItem({required this.month, required this.kind, required this.date, required this.amount, required this.cycleNumber, required this.scheduledGross, required this.expectedNet, required this.paymentId, required this.tds, required this.scheduledPrincipal});

  factory PortfolioCashflowMatrixRowsItemCellsItem.fromJson(Map<String, dynamic> json) => PortfolioCashflowMatrixRowsItemCellsItem(
        month: json['month'] as String,
        kind: PortfolioCashflowMatrixRowsItemCellsItemKind.parse(json['kind']),
        date: json['date'] == null ? null : json['date'] as String,
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
        cycleNumber: json['cycleNumber'] == null ? null : json['cycleNumber'] as int,
        scheduledGross: json['scheduledGross'] == null ? null : Money.fromJson(json['scheduledGross'] as Map<String, dynamic>),
        expectedNet: json['expectedNet'] == null ? null : Money.fromJson(json['expectedNet'] as Map<String, dynamic>),
        paymentId: json['paymentId'] == null ? null : json['paymentId'] as String,
        tds: json['tds'] == null ? null : Money.fromJson(json['tds'] as Map<String, dynamic>),
        scheduledPrincipal: json['scheduledPrincipal'] == null ? null : Money.fromJson(json['scheduledPrincipal'] as Map<String, dynamic>),
      );

  final String month;
  final PortfolioCashflowMatrixRowsItemCellsItemKind kind;
  final String? date;
  final Money? amount;
  final int? cycleNumber;
  final Money? scheduledGross;
  final Money? expectedNet;
  final String? paymentId;
  final Money? tds;
  final Money? scheduledPrincipal;

  Map<String, dynamic> toJson() => {
        'month': month,
        'kind': kind.wire,
        'date': date,
        'amount': amount == null ? null : amount!.toJson(),
        'cycleNumber': cycleNumber,
        'scheduledGross': scheduledGross == null ? null : scheduledGross!.toJson(),
        'expectedNet': expectedNet == null ? null : expectedNet!.toJson(),
        'paymentId': paymentId,
        'tds': tds == null ? null : tds!.toJson(),
        'scheduledPrincipal': scheduledPrincipal == null ? null : scheduledPrincipal!.toJson(),
      };
}

enum PortfolioCashflowMatrixRowsItemCellsItemKind {
  due('due'),
  sched('sched'),
  paid('paid'),
  matured('matured'),
  none('none'),
  notForMe('notForMe'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const PortfolioCashflowMatrixRowsItemCellsItemKind(this.wire);
  final String wire;
  static PortfolioCashflowMatrixRowsItemCellsItemKind parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class PortfolioCashflowMatrixTotalInflowItem {
  const PortfolioCashflowMatrixTotalInflowItem({required this.month, required this.amount, required this.tds, required this.due});

  factory PortfolioCashflowMatrixTotalInflowItem.fromJson(Map<String, dynamic> json) => PortfolioCashflowMatrixTotalInflowItem(
        month: json['month'] as String,
        amount: Money.fromJson(json['amount'] as Map<String, dynamic>),
        tds: Money.fromJson(json['tds'] as Map<String, dynamic>),
        due: Money.fromJson(json['due'] as Map<String, dynamic>),
      );

  final String month;
  final Money amount;
  final Money tds;
  final Money due;

  Map<String, dynamic> toJson() => {
        'month': month,
        'amount': amount.toJson(),
        'tds': tds.toJson(),
        'due': due.toJson(),
      };
}

class Prefs {
  const Prefs({required this.hideAmounts, required this.startupHideAmounts, required this.emailAddress, required this.autoFetchLastSyncedAt, required this.lastBackupAt, required this.snapshotStatus, required this.notificationRetentionDays, required this.systemInformation, required this.biometricLock, required this.lockTimeout, required this.alertPayout, required this.alertRating, required this.alertSync, required this.emailAlert, required this.autoFetch, required this.autoFetchComingSoon, required this.gmailConnected, required this.driveConnected, required this.extraLockOn, required this.driveEmailAddress, required this.lastEmailSentAt, required this.watchlistAutoDeleteDays, required this.lockPausedUntil});

  factory Prefs.fromJson(Map<String, dynamic> json) => Prefs(
        hideAmounts: json['hideAmounts'] as bool,
        startupHideAmounts: json['startupHideAmounts'] as bool,
        emailAddress: json['emailAddress'] == null ? null : json['emailAddress'] as String,
        autoFetchLastSyncedAt: json['autoFetchLastSyncedAt'] == null ? null : json['autoFetchLastSyncedAt'] as String,
        lastBackupAt: json['lastBackupAt'] == null ? null : json['lastBackupAt'] as String,
        snapshotStatus: json['snapshotStatus'] == null ? null : PrefsSnapshotStatus.parse(json['snapshotStatus']),
        notificationRetentionDays: json['notificationRetentionDays'] == null ? null : json['notificationRetentionDays'] as int,
        systemInformation: json['systemInformation'] == null ? null : PrefsSystemInformation.fromJson(json['systemInformation'] as Map<String, dynamic>),
        biometricLock: json['biometricLock'] as bool,
        lockTimeout: PrefsLockTimeout.parse(json['lockTimeout']),
        alertPayout: json['alertPayout'] as bool,
        alertRating: json['alertRating'] as bool,
        alertSync: json['alertSync'] as bool,
        emailAlert: json['emailAlert'] as bool,
        autoFetch: json['autoFetch'] as bool,
        autoFetchComingSoon: json['autoFetchComingSoon'] as bool,
        gmailConnected: json['gmailConnected'] as bool,
        driveConnected: json['driveConnected'] as bool,
        extraLockOn: json['extraLockOn'] as bool,
        driveEmailAddress: json['driveEmailAddress'] == null ? null : json['driveEmailAddress'] as String,
        lastEmailSentAt: json['lastEmailSentAt'] == null ? null : json['lastEmailSentAt'] as String,
        watchlistAutoDeleteDays: json['watchlistAutoDeleteDays'] as int,
        lockPausedUntil: json['lockPausedUntil'] == null ? null : json['lockPausedUntil'] as String,
      );

  final bool hideAmounts;
  final bool startupHideAmounts;
  final String? emailAddress;
  final String? autoFetchLastSyncedAt;
  final String? lastBackupAt;
  final PrefsSnapshotStatus? snapshotStatus;
  final int? notificationRetentionDays;
  final PrefsSystemInformation? systemInformation;
  final bool biometricLock;
  final PrefsLockTimeout lockTimeout;
  final bool alertPayout;
  final bool alertRating;
  final bool alertSync;
  final bool emailAlert;
  final bool autoFetch;
  final bool autoFetchComingSoon;
  final bool gmailConnected;
  final bool driveConnected;
  final bool extraLockOn;
  final String? driveEmailAddress;
  final String? lastEmailSentAt;
  final int watchlistAutoDeleteDays;
  final String? lockPausedUntil;

  Map<String, dynamic> toJson() => {
        'hideAmounts': hideAmounts,
        'startupHideAmounts': startupHideAmounts,
        'emailAddress': emailAddress,
        'autoFetchLastSyncedAt': autoFetchLastSyncedAt,
        'lastBackupAt': lastBackupAt,
        'snapshotStatus': snapshotStatus == null ? null : snapshotStatus!.wire,
        'notificationRetentionDays': notificationRetentionDays,
        'systemInformation': systemInformation == null ? null : systemInformation!.toJson(),
        'biometricLock': biometricLock,
        'lockTimeout': lockTimeout.wire,
        'alertPayout': alertPayout,
        'alertRating': alertRating,
        'alertSync': alertSync,
        'emailAlert': emailAlert,
        'autoFetch': autoFetch,
        'autoFetchComingSoon': autoFetchComingSoon,
        'gmailConnected': gmailConnected,
        'driveConnected': driveConnected,
        'extraLockOn': extraLockOn,
        'driveEmailAddress': driveEmailAddress,
        'lastEmailSentAt': lastEmailSentAt,
        'watchlistAutoDeleteDays': watchlistAutoDeleteDays,
        'lockPausedUntil': lockPausedUntil,
      };
}

enum PrefsLockTimeout {
  immediate('immediate'),
  oneMinute('oneMinute'),
  fiveMinutes('fiveMinutes'),
  never('never'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const PrefsLockTimeout(this.wire);
  final String wire;
  static PrefsLockTimeout parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum PrefsSnapshotStatus {
  fresh('fresh'),
  stale('stale'),
  none('none'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const PrefsSnapshotStatus(this.wire);
  final String wire;
  static PrefsSnapshotStatus parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class PrefsSystemInformation {
  const PrefsSystemInformation({required this.appVersion, required this.platform, required this.locale});

  factory PrefsSystemInformation.fromJson(Map<String, dynamic> json) => PrefsSystemInformation(
        appVersion: json['appVersion'] as String,
        platform: json['platform'] as String,
        locale: json['locale'] == null ? null : json['locale'] as String,
      );

  final String appVersion;
  final String platform;
  final String? locale;

  Map<String, dynamic> toJson() => {
        'appVersion': appVersion,
        'platform': platform,
        'locale': locale,
      };
}

class Problem {
  const Problem({this.type, this.instance, required this.code, required this.title, required this.status, this.detail, this.errors, this.correlationId, this.refusal});

  factory Problem.fromJson(Map<String, dynamic> json) => Problem(
        type: json['type'] == null ? null : json['type'] as String,
        instance: json['instance'] == null ? null : json['instance'] as String,
        code: ErrorCode.parse(json['code']),
        title: json['title'] as String,
        status: json['status'] as int,
        detail: json['detail'] == null ? null : json['detail'] as String,
        errors: json['errors'] == null ? null : [for (final x in json['errors'] as List<dynamic>) ProblemErrorsItem.fromJson(x as Map<String, dynamic>)],
        correlationId: json['correlationId'] == null ? null : json['correlationId'] as String,
        refusal: json['refusal'] == null ? null : ProblemRefusal.fromJson(json['refusal'] as Map<String, dynamic>),
      );

  final String? type;
  final String? instance;
  final ErrorCode code;
  final String title;
  final int status;
  final String? detail;
  final List<ProblemErrorsItem>? errors;
  final String? correlationId;
  final ProblemRefusal? refusal;

  Map<String, dynamic> toJson() => {
        if (type != null) 'type': type,
        if (instance != null) 'instance': instance,
        'code': code.wire,
        'title': title,
        'status': status,
        if (detail != null) 'detail': detail,
        if (errors != null) 'errors': [for (final x in errors!) x.toJson()],
        if (correlationId != null) 'correlationId': correlationId,
        if (refusal != null) 'refusal': refusal!.toJson(),
      };
}

class ProblemErrorsItem {
  const ProblemErrorsItem({required this.field, required this.message});

  factory ProblemErrorsItem.fromJson(Map<String, dynamic> json) => ProblemErrorsItem(
        field: json['field'] as String,
        message: json['message'] as String,
      );

  final String field;
  final String message;

  Map<String, dynamic> toJson() => {
        'field': field,
        'message': message,
      };
}

class ProblemRefusal {
  const ProblemRefusal({required this.reason, required this.bondId, required this.isin, required this.company, required this.broker, required this.endedOn, required this.risk, required this.waitSeconds, required this.rating, required this.unrated, required this.agency, required this.agencyName, required this.noEndDate, required this.missing});

  factory ProblemRefusal.fromJson(Map<String, dynamic> json) => ProblemRefusal(
        reason: ProblemRefusalReason.parse(json['reason']),
        bondId: json['bondId'] == null ? null : json['bondId'] as String,
        isin: json['isin'] == null ? null : json['isin'] as String,
        company: json['company'] == null ? null : json['company'] as String,
        broker: json['broker'] == null ? null : json['broker'] as String,
        endedOn: json['endedOn'] == null ? null : json['endedOn'] as String,
        risk: json['risk'] == null ? null : RiskLevel.parse(json['risk']),
        waitSeconds: json['waitSeconds'] == null ? null : json['waitSeconds'] as int,
        rating: json['rating'] == null ? null : json['rating'] as String,
        unrated: json['unrated'] == null ? null : json['unrated'] as bool,
        agency: json['agency'] == null ? null : RatingAgency.parse(json['agency']),
        agencyName: json['agencyName'] == null ? null : json['agencyName'] as String,
        noEndDate: json['noEndDate'] == null ? null : json['noEndDate'] as bool,
        missing: [for (final x in json['missing'] as List<dynamic>) NeededFact.parse(x)],
      );

  final ProblemRefusalReason reason;
  final String? bondId;
  final String? isin;
  final String? company;
  final String? broker;
  final String? endedOn;
  final RiskLevel? risk;
  final int? waitSeconds;
  final String? rating;
  final bool? unrated;
  final RatingAgency? agency;
  final String? agencyName;
  final bool? noEndDate;
  final List<NeededFact> missing;

  Map<String, dynamic> toJson() => {
        'reason': reason.wire,
        'bondId': bondId,
        'isin': isin,
        'company': company,
        'broker': broker,
        'endedOn': endedOn,
        'risk': risk == null ? null : risk!.wire,
        'waitSeconds': waitSeconds,
        'rating': rating,
        'unrated': unrated,
        'agency': agency == null ? null : agency!.wire,
        'agencyName': agencyName,
        'noEndDate': noEndDate,
        'missing': [for (final x in missing) x.wire],
      };
}

enum ProblemRefusalReason {
  alreadyWatched('alreadyWatched'),
  companyWatched('companyWatched'),
  companyBought('companyBought'),
  bondEnded('bondEnded'),
  detailsMissing('detailsMissing'),
  riskNotConfirmed('riskNotConfirmed'),
  inPortfolio('inPortfolio'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const ProblemRefusalReason(this.wire);
  final String wire;
  static ProblemRefusalReason parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum RatingAgency {
  crisil('crisil'),
  icra('icra'),
  care('care'),
  acuite('acuite'),
  indiaRatings('indiaRatings'),
  other('other'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const RatingAgency(this.wire);
  final String wire;
  static RatingAgency parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum RemarksChip {
  onTime('onTime'),
  lateBankHoliday('lateBankHoliday'),
  lateOther('lateOther'),
  tdsAdjusted('tdsAdjusted'),
  other('other'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const RemarksChip(this.wire);
  final String wire;
  static RemarksChip parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class RestoreBackupRequest {
  const RestoreBackupRequest({required this.password});

  factory RestoreBackupRequest.fromJson(Map<String, dynamic> json) => RestoreBackupRequest(
        password: json['password'] == null ? null : json['password'] as String,
      );

  final String? password;

  Map<String, dynamic> toJson() => {
        'password': password,
      };
}

class RestoreResult {
  const RestoreResult({required this.createdAt, required this.bonds, required this.goals});

  factory RestoreResult.fromJson(Map<String, dynamic> json) => RestoreResult(
        createdAt: json['createdAt'] as String,
        bonds: json['bonds'] as int,
        goals: json['goals'] as int,
      );

  final String createdAt;
  final int bonds;
  final int goals;

  Map<String, dynamic> toJson() => {
        'createdAt': createdAt,
        'bonds': bonds,
        'goals': goals,
      };
}

enum RiskLevel {
  none('none'),
  raised('raised'),
  high('high'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const RiskLevel(this.wire);
  final String wire;
  static RiskLevel parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum SearchEntitiesScope {
  all('all'),
  portfolio('portfolio'),
  watchlist('watchlist'),
  goals('goals'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const SearchEntitiesScope(this.wire);
  final String wire;
  static SearchEntitiesScope parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class SearchHit {
  const SearchHit({required this.entityType, required this.id, required this.title, required this.subtitle, required this.isin, required this.ratingChip, required this.status, this.dangerReason, required this.watchState, required this.yieldPercent, required this.broker, required this.amount, required this.payoutDate, required this.endDate, required this.linkedBondCount, required this.progressPercent, required this.mappedYield});

  factory SearchHit.fromJson(Map<String, dynamic> json) => SearchHit(
        entityType: SearchHitEntityType.parse(json['entityType']),
        id: json['id'] as String,
        title: json['title'] as String,
        subtitle: json['subtitle'] == null ? null : json['subtitle'] as String,
        isin: json['isin'] == null ? null : json['isin'] as String,
        ratingChip: json['ratingChip'] == null ? null : json['ratingChip'] as String,
        status: json['status'] == null ? null : BondStatus.parse(json['status']),
        dangerReason: !json.containsKey('dangerReason') ? null : Sent(json['dangerReason'] == null ? null : DangerReason.parse(json['dangerReason'])),
        watchState: json['watchState'] == null ? null : WatchState.parse(json['watchState']),
        yieldPercent: json['yieldPercent'] == null ? null : (json['yieldPercent'] as num).toDouble(),
        broker: json['broker'] == null ? null : json['broker'] as String,
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
        payoutDate: json['payoutDate'] == null ? null : json['payoutDate'] as String,
        endDate: json['endDate'] == null ? null : json['endDate'] as String,
        linkedBondCount: json['linkedBondCount'] == null ? null : json['linkedBondCount'] as int,
        progressPercent: json['progressPercent'] == null ? null : (json['progressPercent'] as num).toDouble(),
        mappedYield: json['mappedYield'] == null ? null : Money.fromJson(json['mappedYield'] as Map<String, dynamic>),
      );

  final SearchHitEntityType entityType;
  final String id;
  final String title;
  final String? subtitle;
  final String? isin;
  final String? ratingChip;
  final BondStatus? status;
  final Sent<DangerReason>? dangerReason;
  final WatchState? watchState;
  final double? yieldPercent;
  final String? broker;
  final Money? amount;
  final String? payoutDate;
  final String? endDate;
  final int? linkedBondCount;
  final double? progressPercent;
  final Money? mappedYield;

  Map<String, dynamic> toJson() => {
        'entityType': entityType.wire,
        'id': id,
        'title': title,
        'subtitle': subtitle,
        'isin': isin,
        'ratingChip': ratingChip,
        'status': status == null ? null : status!.wire,
        if (dangerReason != null) 'dangerReason': dangerReason!.value == null ? null : dangerReason!.value!.wire,
        'watchState': watchState == null ? null : watchState!.wire,
        'yieldPercent': yieldPercent,
        'broker': broker,
        'amount': amount == null ? null : amount!.toJson(),
        'payoutDate': payoutDate,
        'endDate': endDate,
        'linkedBondCount': linkedBondCount,
        'progressPercent': progressPercent,
        'mappedYield': mappedYield == null ? null : mappedYield!.toJson(),
      };
}

enum SearchHitEntityType {
  bond('bond'),
  goal('goal'),
  bondMaster('bondMaster'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const SearchHitEntityType(this.wire);
  final String wire;
  static SearchHitEntityType parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class SearchPage {
  const SearchPage({required this.items, required this.nextCursor, required this.query, required this.scope, required this.exactIsinDetected, required this.directFetchReady, required this.total, required this.exactIsinPreview, required this.counts});

  factory SearchPage.fromJson(Map<String, dynamic> json) => SearchPage(
        items: [for (final x in json['items'] as List<dynamic>) SearchHit.fromJson(x as Map<String, dynamic>)],
        nextCursor: json['nextCursor'] == null ? null : json['nextCursor'] as String,
        query: json['query'] as String,
        scope: SearchPageScope.parse(json['scope']),
        exactIsinDetected: json['exactIsinDetected'] as bool,
        directFetchReady: json['directFetchReady'] as bool,
        total: json['total'] as int,
        exactIsinPreview: json['exactIsinPreview'] == null ? null : SearchPageExactIsinPreview.fromJson(json['exactIsinPreview'] as Map<String, dynamic>),
        counts: SearchPageCounts.fromJson(json['counts'] as Map<String, dynamic>),
      );

  final List<SearchHit> items;
  final String? nextCursor;
  final String query;
  final SearchPageScope scope;
  final bool exactIsinDetected;
  final bool directFetchReady;
  final int total;
  final SearchPageExactIsinPreview? exactIsinPreview;
  final SearchPageCounts counts;

  Map<String, dynamic> toJson() => {
        'items': [for (final x in items) x.toJson()],
        'nextCursor': nextCursor,
        'query': query,
        'scope': scope.wire,
        'exactIsinDetected': exactIsinDetected,
        'directFetchReady': directFetchReady,
        'total': total,
        'exactIsinPreview': exactIsinPreview == null ? null : exactIsinPreview!.toJson(),
        'counts': counts.toJson(),
      };
}

class SearchPageCounts {
  const SearchPageCounts({required this.portfolio, required this.watchlist, required this.goals});

  factory SearchPageCounts.fromJson(Map<String, dynamic> json) => SearchPageCounts(
        portfolio: json['portfolio'] as int,
        watchlist: json['watchlist'] as int,
        goals: json['goals'] as int,
      );

  final int portfolio;
  final int watchlist;
  final int goals;

  Map<String, dynamic> toJson() => {
        'portfolio': portfolio,
        'watchlist': watchlist,
        'goals': goals,
      };
}

class SearchPageExactIsinPreview {
  const SearchPageExactIsinPreview({required this.isin, required this.company, required this.couponPercent, required this.payoutCycle, required this.issuerType, required this.rating, required this.agency});

  factory SearchPageExactIsinPreview.fromJson(Map<String, dynamic> json) => SearchPageExactIsinPreview(
        isin: json['isin'] as String,
        company: json['company'] == null ? null : json['company'] as String,
        couponPercent: json['couponPercent'] == null ? null : (json['couponPercent'] as num).toDouble(),
        payoutCycle: json['payoutCycle'] == null ? null : PayoutCycle.parse(json['payoutCycle']),
        issuerType: json['issuerType'] == null ? null : IssuerType.parse(json['issuerType']),
        rating: json['rating'] == null ? null : json['rating'] as String,
        agency: json['agency'] == null ? null : RatingAgency.parse(json['agency']),
      );

  final String isin;
  final String? company;
  final double? couponPercent;
  final PayoutCycle? payoutCycle;
  final IssuerType? issuerType;
  final String? rating;
  final RatingAgency? agency;

  Map<String, dynamic> toJson() => {
        'isin': isin,
        'company': company,
        'couponPercent': couponPercent,
        'payoutCycle': payoutCycle == null ? null : payoutCycle!.wire,
        'issuerType': issuerType == null ? null : issuerType!.wire,
        'rating': rating,
        'agency': agency == null ? null : agency!.wire,
      };
}

enum SearchPageScope {
  all('all'),
  portfolio('portfolio'),
  watchlist('watchlist'),
  goals('goals'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const SearchPageScope(this.wire);
  final String wire;
  static SearchPageScope parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class SendFeedbackRequest {
  const SendFeedbackRequest({required this.message, required this.route});

  factory SendFeedbackRequest.fromJson(Map<String, dynamic> json) => SendFeedbackRequest(
        message: json['message'] as String,
        route: SendFeedbackRequestRoute.parse(json['route']),
      );

  final String message;
  final SendFeedbackRequestRoute route;

  Map<String, dynamic> toJson() => {
        'message': message,
        'route': route.wire,
      };
}

enum SendFeedbackRequestRoute {
  email('email'),
  github('github'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const SendFeedbackRequestRoute(this.wire);
  final String wire;
  static SendFeedbackRequestRoute parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class SetExtraLockRequest {
  const SetExtraLockRequest({required this.password});

  factory SetExtraLockRequest.fromJson(Map<String, dynamic> json) => SetExtraLockRequest(
        password: json['password'] as String,
      );

  final String password;

  Map<String, dynamic> toJson() => {
        'password': password,
      };
}

class SetListingStatusRequest {
  const SetListingStatusRequest({required this.listingStatus});

  factory SetListingStatusRequest.fromJson(Map<String, dynamic> json) => SetListingStatusRequest(
        listingStatus: ListingStatus.parse(json['listingStatus']),
      );

  final ListingStatus listingStatus;

  Map<String, dynamic> toJson() => {
        'listingStatus': listingStatus.wire,
      };
}

class SetWatchSortRequest {
  const SetWatchSortRequest({required this.sort});

  factory SetWatchSortRequest.fromJson(Map<String, dynamic> json) => SetWatchSortRequest(
        sort: WatchSort.parse(json['sort']),
      );

  final WatchSort sort;

  Map<String, dynamic> toJson() => {
        'sort': sort.wire,
      };
}

enum SourceCode {
  indiabondinfo('indiabondinfo'),
  bondcentral('bondcentral'),
  indiabonds('indiabonds'),
  grip('grip'),
  ezbond('ezbond'),
  goldenpi('goldenpi'),
  nsdl('nsdl'),
  cdsl('cdsl'),
  nse('nse'),
  bse('bse'),
  crisil('crisil'),
  acuite('acuite'),
  icra('icra'),
  care('care'),
  indiaRatings('indiaRatings'),
  rbi('rbi'),
  sebi('sebi'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const SourceCode(this.wire);
  final String wire;
  static SourceCode parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class SyncResult {
  const SyncResult({required this.state, required this.success, required this.lastFetched, required this.stale, required this.error, required this.done, required this.total, required this.failed, required this.failure, required this.waitSeconds, required this.nseReading, required this.nseSilent, required this.latestTradingDay});

  factory SyncResult.fromJson(Map<String, dynamic> json) => SyncResult(
        state: SyncState.parse(json['state']),
        success: json['success'] as bool,
        lastFetched: json['lastFetched'] == null ? null : json['lastFetched'] as String,
        stale: json['stale'] as bool,
        error: json['error'] == null ? null : Problem.fromJson(json['error'] as Map<String, dynamic>),
        done: json['done'] as int,
        total: json['total'] as int,
        failed: json['failed'] as int,
        failure: json['failure'] == null ? null : SyncResultFailure.parse(json['failure']),
        waitSeconds: json['waitSeconds'] as int,
        nseReading: json['nseReading'] as bool,
        nseSilent: json['nseSilent'] as bool,
        latestTradingDay: json['latestTradingDay'] == null ? null : json['latestTradingDay'] as String,
      );

  final SyncState state;
  final bool success;
  final String? lastFetched;
  final bool stale;
  final Problem? error;
  final int done;
  final int total;
  final int failed;
  final SyncResultFailure? failure;
  final int waitSeconds;
  final bool nseReading;
  final bool nseSilent;
  final String? latestTradingDay;

  Map<String, dynamic> toJson() => {
        'state': state.wire,
        'success': success,
        'lastFetched': lastFetched,
        'stale': stale,
        'error': error == null ? null : error!.toJson(),
        'done': done,
        'total': total,
        'failed': failed,
        'failure': failure == null ? null : failure!.wire,
        'waitSeconds': waitSeconds,
        'nseReading': nseReading,
        'nseSilent': nseSilent,
        'latestTradingDay': latestTradingDay,
      };
}

enum SyncResultFailure {
  noInternet('noInternet'),
  websites('websites'),
  internal('internal'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const SyncResultFailure(this.wire);
  final String wire;
  static SyncResultFailure parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum SyncState {
  synced('synced'),
  syncing('syncing'),
  success('success'),
  failure('failure'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const SyncState(this.wire);
  final String wire;
  static SyncState parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class UpdateBondRequest {
  const UpdateBondRequest({this.amount, this.expectedYieldPercent, this.qty, this.broker, this.sourceNote, this.ownValues});

  factory UpdateBondRequest.fromJson(Map<String, dynamic> json) => UpdateBondRequest(
        amount: !json.containsKey('amount') ? null : Sent(json['amount'] == null ? null : BondAmount.fromJson(json['amount'] as Map<String, dynamic>)),
        expectedYieldPercent: !json.containsKey('expectedYieldPercent') ? null : Sent(json['expectedYieldPercent'] == null ? null : (json['expectedYieldPercent'] as num).toDouble()),
        qty: !json.containsKey('qty') ? null : Sent(json['qty'] == null ? null : json['qty'] as int),
        broker: !json.containsKey('broker') ? null : Sent(json['broker'] == null ? null : json['broker'] as String),
        sourceNote: !json.containsKey('sourceNote') ? null : Sent(json['sourceNote'] == null ? null : json['sourceNote'] as String),
        ownValues: json['ownValues'] == null ? null : OwnValues.fromJson(json['ownValues'] as Map<String, dynamic>),
      );

  final Sent<BondAmount>? amount;
  final Sent<double>? expectedYieldPercent;
  final Sent<int>? qty;
  final Sent<String>? broker;
  final Sent<String>? sourceNote;
  final OwnValues? ownValues;

  Map<String, dynamic> toJson() => {
        if (amount != null) 'amount': amount!.value == null ? null : amount!.value!.toJson(),
        if (expectedYieldPercent != null) 'expectedYieldPercent': expectedYieldPercent!.value,
        if (qty != null) 'qty': qty!.value,
        if (broker != null) 'broker': broker!.value,
        if (sourceNote != null) 'sourceNote': sourceNote!.value,
        if (ownValues != null) 'ownValues': ownValues!.toJson(),
      };
}

class UpdateGoalRequest {
  const UpdateGoalRequest({this.name, this.monthlyAmount, this.startDate, this.endDate});

  factory UpdateGoalRequest.fromJson(Map<String, dynamic> json) => UpdateGoalRequest(
        name: json['name'] == null ? null : json['name'] as String,
        monthlyAmount: json['monthlyAmount'] == null ? null : Money.fromJson(json['monthlyAmount'] as Map<String, dynamic>),
        startDate: json['startDate'] == null ? null : json['startDate'] as String,
        endDate: json['endDate'] == null ? null : json['endDate'] as String,
      );

  final String? name;
  final Money? monthlyAmount;
  final String? startDate;
  final String? endDate;

  Map<String, dynamic> toJson() => {
        if (name != null) 'name': name,
        if (monthlyAmount != null) 'monthlyAmount': monthlyAmount!.toJson(),
        if (startDate != null) 'startDate': startDate,
        if (endDate != null) 'endDate': endDate,
      };
}

class UpdatePaymentRequest {
  const UpdatePaymentRequest({this.amount, this.paid, this.tdsApplied, this.paymentType, this.cycleNumber, this.scheduledGross, this.expectedNet, this.interest, this.principal, this.tds, this.creditDate, this.remarksChip, this.note, this.exitDate, this.liquidationProceeds, this.exitReasonChip, this.exitRemark});

  factory UpdatePaymentRequest.fromJson(Map<String, dynamic> json) => UpdatePaymentRequest(
        amount: json['amount'] == null ? null : Money.fromJson(json['amount'] as Map<String, dynamic>),
        paid: json['paid'] == null ? null : json['paid'] as bool,
        tdsApplied: json['tdsApplied'] == null ? null : json['tdsApplied'] as bool,
        paymentType: !json.containsKey('paymentType') ? null : Sent(json['paymentType'] == null ? null : PayoutType.parse(json['paymentType'])),
        cycleNumber: !json.containsKey('cycleNumber') ? null : Sent(json['cycleNumber'] == null ? null : json['cycleNumber'] as int),
        scheduledGross: !json.containsKey('scheduledGross') ? null : Sent(json['scheduledGross'] == null ? null : Money.fromJson(json['scheduledGross'] as Map<String, dynamic>)),
        expectedNet: !json.containsKey('expectedNet') ? null : Sent(json['expectedNet'] == null ? null : Money.fromJson(json['expectedNet'] as Map<String, dynamic>)),
        interest: !json.containsKey('interest') ? null : Sent(json['interest'] == null ? null : Money.fromJson(json['interest'] as Map<String, dynamic>)),
        principal: !json.containsKey('principal') ? null : Sent(json['principal'] == null ? null : Money.fromJson(json['principal'] as Map<String, dynamic>)),
        tds: !json.containsKey('tds') ? null : Sent(json['tds'] == null ? null : Money.fromJson(json['tds'] as Map<String, dynamic>)),
        creditDate: !json.containsKey('creditDate') ? null : Sent(json['creditDate'] == null ? null : json['creditDate'] as String),
        remarksChip: !json.containsKey('remarksChip') ? null : Sent(json['remarksChip'] == null ? null : RemarksChip.parse(json['remarksChip'])),
        note: !json.containsKey('note') ? null : Sent(json['note'] == null ? null : json['note'] as String),
        exitDate: !json.containsKey('exitDate') ? null : Sent(json['exitDate'] == null ? null : json['exitDate'] as String),
        liquidationProceeds: !json.containsKey('liquidationProceeds') ? null : Sent(json['liquidationProceeds'] == null ? null : Money.fromJson(json['liquidationProceeds'] as Map<String, dynamic>)),
        exitReasonChip: !json.containsKey('exitReasonChip') ? null : Sent(json['exitReasonChip'] == null ? null : ExitReasonChip.parse(json['exitReasonChip'])),
        exitRemark: !json.containsKey('exitRemark') ? null : Sent(json['exitRemark'] == null ? null : json['exitRemark'] as String),
      );

  final Money? amount;
  final bool? paid;
  final bool? tdsApplied;
  final Sent<PayoutType>? paymentType;
  final Sent<int>? cycleNumber;
  final Sent<Money>? scheduledGross;
  final Sent<Money>? expectedNet;
  final Sent<Money>? interest;
  final Sent<Money>? principal;
  final Sent<Money>? tds;
  final Sent<String>? creditDate;
  final Sent<RemarksChip>? remarksChip;
  final Sent<String>? note;
  final Sent<String>? exitDate;
  final Sent<Money>? liquidationProceeds;
  final Sent<ExitReasonChip>? exitReasonChip;
  final Sent<String>? exitRemark;

  Map<String, dynamic> toJson() => {
        if (amount != null) 'amount': amount!.toJson(),
        if (paid != null) 'paid': paid,
        if (tdsApplied != null) 'tdsApplied': tdsApplied,
        if (paymentType != null) 'paymentType': paymentType!.value == null ? null : paymentType!.value!.wire,
        if (cycleNumber != null) 'cycleNumber': cycleNumber!.value,
        if (scheduledGross != null) 'scheduledGross': scheduledGross!.value == null ? null : scheduledGross!.value!.toJson(),
        if (expectedNet != null) 'expectedNet': expectedNet!.value == null ? null : expectedNet!.value!.toJson(),
        if (interest != null) 'interest': interest!.value == null ? null : interest!.value!.toJson(),
        if (principal != null) 'principal': principal!.value == null ? null : principal!.value!.toJson(),
        if (tds != null) 'tds': tds!.value == null ? null : tds!.value!.toJson(),
        if (creditDate != null) 'creditDate': creditDate!.value,
        if (remarksChip != null) 'remarksChip': remarksChip!.value == null ? null : remarksChip!.value!.wire,
        if (note != null) 'note': note!.value,
        if (exitDate != null) 'exitDate': exitDate!.value,
        if (liquidationProceeds != null) 'liquidationProceeds': liquidationProceeds!.value == null ? null : liquidationProceeds!.value!.toJson(),
        if (exitReasonChip != null) 'exitReasonChip': exitReasonChip!.value == null ? null : exitReasonChip!.value!.wire,
        if (exitRemark != null) 'exitRemark': exitRemark!.value,
      };
}

class UpdatePrefsRequest {
  const UpdatePrefsRequest({this.hideAmounts, this.startupHideAmounts, this.emailAddress, this.notificationRetentionDays, this.biometricLock, this.lockTimeout, this.lockPauseMinutes, this.alertPayout, this.alertRating, this.alertSync, this.emailAlert, this.watchlistAutoDeleteDays, this.autoFetch});

  factory UpdatePrefsRequest.fromJson(Map<String, dynamic> json) => UpdatePrefsRequest(
        hideAmounts: json['hideAmounts'] == null ? null : json['hideAmounts'] as bool,
        startupHideAmounts: json['startupHideAmounts'] == null ? null : json['startupHideAmounts'] as bool,
        emailAddress: !json.containsKey('emailAddress') ? null : Sent(json['emailAddress'] == null ? null : json['emailAddress'] as String),
        notificationRetentionDays: !json.containsKey('notificationRetentionDays') ? null : Sent(json['notificationRetentionDays'] == null ? null : json['notificationRetentionDays'] as int),
        biometricLock: json['biometricLock'] == null ? null : json['biometricLock'] as bool,
        lockTimeout: json['lockTimeout'] == null ? null : UpdatePrefsRequestLockTimeout.parse(json['lockTimeout']),
        lockPauseMinutes: !json.containsKey('lockPauseMinutes') ? null : Sent(json['lockPauseMinutes'] == null ? null : json['lockPauseMinutes'] as int),
        alertPayout: json['alertPayout'] == null ? null : json['alertPayout'] as bool,
        alertRating: json['alertRating'] == null ? null : json['alertRating'] as bool,
        alertSync: json['alertSync'] == null ? null : json['alertSync'] as bool,
        emailAlert: json['emailAlert'] == null ? null : json['emailAlert'] as bool,
        watchlistAutoDeleteDays: json['watchlistAutoDeleteDays'] == null ? null : json['watchlistAutoDeleteDays'] as int,
        autoFetch: json['autoFetch'] == null ? null : json['autoFetch'] as bool,
      );

  final bool? hideAmounts;
  final bool? startupHideAmounts;
  final Sent<String>? emailAddress;
  final Sent<int>? notificationRetentionDays;
  final bool? biometricLock;
  final UpdatePrefsRequestLockTimeout? lockTimeout;
  final Sent<int>? lockPauseMinutes;
  final bool? alertPayout;
  final bool? alertRating;
  final bool? alertSync;
  final bool? emailAlert;
  final int? watchlistAutoDeleteDays;
  final bool? autoFetch;

  Map<String, dynamic> toJson() => {
        if (hideAmounts != null) 'hideAmounts': hideAmounts,
        if (startupHideAmounts != null) 'startupHideAmounts': startupHideAmounts,
        if (emailAddress != null) 'emailAddress': emailAddress!.value,
        if (notificationRetentionDays != null) 'notificationRetentionDays': notificationRetentionDays!.value,
        if (biometricLock != null) 'biometricLock': biometricLock,
        if (lockTimeout != null) 'lockTimeout': lockTimeout!.wire,
        if (lockPauseMinutes != null) 'lockPauseMinutes': lockPauseMinutes!.value,
        if (alertPayout != null) 'alertPayout': alertPayout,
        if (alertRating != null) 'alertRating': alertRating,
        if (alertSync != null) 'alertSync': alertSync,
        if (emailAlert != null) 'emailAlert': emailAlert,
        if (watchlistAutoDeleteDays != null) 'watchlistAutoDeleteDays': watchlistAutoDeleteDays,
        if (autoFetch != null) 'autoFetch': autoFetch,
      };
}

enum UpdatePrefsRequestLockTimeout {
  immediate('immediate'),
  oneMinute('oneMinute'),
  fiveMinutes('fiveMinutes'),
  never('never'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const UpdatePrefsRequestLockTimeout(this.wire);
  final String wire;
  static UpdatePrefsRequestLockTimeout parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

class WatchDetail {
  const WatchDetail({required this.bond, required this.facts, required this.brokers, required this.before});

  factory WatchDetail.fromJson(Map<String, dynamic> json) => WatchDetail(
        bond: Bond.fromJson(json['bond'] as Map<String, dynamic>),
        facts: IsinLookup.fromJson(json['facts'] as Map<String, dynamic>),
        brokers: [for (final x in json['brokers'] as List<dynamic>) WatchDetailBrokersItem.fromJson(x as Map<String, dynamic>)],
        before: WatchDetailBefore.fromJson(json['before'] as Map<String, dynamic>),
      );

  final Bond bond;
  final IsinLookup facts;
  final List<WatchDetailBrokersItem> brokers;
  final WatchDetailBefore before;

  Map<String, dynamic> toJson() => {
        'bond': bond.toJson(),
        'facts': facts.toJson(),
        'brokers': [for (final x in brokers) x.toJson()],
        'before': before.toJson(),
      };
}

class WatchDetailBefore {
  const WatchDetailBefore({required this.company, required this.rating, required this.couponPercent, required this.faceValue, required this.payoutCycle, required this.issuerType, required this.listingStatus, required this.maturityDate, required this.noEndDate, required this.creditDay, required this.secured, required this.coverPercent});

  factory WatchDetailBefore.fromJson(Map<String, dynamic> json) => WatchDetailBefore(
        company: json['company'] == null ? null : json['company'] as String,
        rating: json['rating'] == null ? null : json['rating'] as String,
        couponPercent: json['couponPercent'] == null ? null : (json['couponPercent'] as num).toDouble(),
        faceValue: json['faceValue'] == null ? null : Money.fromJson(json['faceValue'] as Map<String, dynamic>),
        payoutCycle: json['payoutCycle'] == null ? null : PayoutCycle.parse(json['payoutCycle']),
        issuerType: json['issuerType'] == null ? null : IssuerType.parse(json['issuerType']),
        listingStatus: json['listingStatus'] == null ? null : ListingStatus.parse(json['listingStatus']),
        maturityDate: json['maturityDate'] == null ? null : json['maturityDate'] as String,
        noEndDate: json['noEndDate'] as bool,
        creditDay: json['creditDay'] == null ? null : json['creditDay'] as int,
        secured: json['secured'] == null ? null : json['secured'] as bool,
        coverPercent: json['coverPercent'] == null ? null : (json['coverPercent'] as num).toDouble(),
      );

  final String? company;
  final String? rating;
  final double? couponPercent;
  final Money? faceValue;
  final PayoutCycle? payoutCycle;
  final IssuerType? issuerType;
  final ListingStatus? listingStatus;
  final String? maturityDate;
  final bool noEndDate;
  final int? creditDay;
  final bool? secured;
  final double? coverPercent;

  Map<String, dynamic> toJson() => {
        'company': company,
        'rating': rating,
        'couponPercent': couponPercent,
        'faceValue': faceValue == null ? null : faceValue!.toJson(),
        'payoutCycle': payoutCycle == null ? null : payoutCycle!.wire,
        'issuerType': issuerType == null ? null : issuerType!.wire,
        'listingStatus': listingStatus == null ? null : listingStatus!.wire,
        'maturityDate': maturityDate,
        'noEndDate': noEndDate,
        'creditDay': creditDay,
        'secured': secured,
        'coverPercent': coverPercent,
      };
}

class WatchDetailBrokersItem {
  const WatchDetailBrokersItem({required this.broker, required this.expectedYieldPercent});

  factory WatchDetailBrokersItem.fromJson(Map<String, dynamic> json) => WatchDetailBrokersItem(
        broker: json['broker'] == null ? null : json['broker'] as String,
        expectedYieldPercent: json['expectedYieldPercent'] == null ? null : (json['expectedYieldPercent'] as num).toDouble(),
      );

  final String? broker;
  final double? expectedYieldPercent;

  Map<String, dynamic> toJson() => {
        'broker': broker,
        'expectedYieldPercent': expectedYieldPercent,
      };
}

enum WatchSort {
  monthsLeft('monthsLeft'),
  expectedYield('expectedYield'),
  company('company'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const WatchSort(this.wire);
  final String wire;
  static WatchSort parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}

enum WatchState {
  holding('holding'),
  watching('watching'),
  /// A value of a newer contract; the app must not fail on it.
  unrecognized('');

  const WatchState(this.wire);
  final String wire;
  static WatchState parse(Object? value) => values.firstWhere((v) => v.wire == value, orElse: () => unrecognized);
}
