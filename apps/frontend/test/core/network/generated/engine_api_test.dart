// Written by config/scripts/gen_api_client.py from contracts/openapi.yaml: do not edit.
// dart format off
import 'dart:convert';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/web_client.dart' as http;
import 'package:flutter_test/flutter_test.dart';

import '../web_double.dart';

Map<String, dynamic> json(String text) => jsonDecode(text) as Map<String, dynamic>;

/// An optional field that is null and one that is left out mean the same in an answer.
Object? bare(Object? x) => switch (x) {
  Map<String, dynamic>() => {for (final e in x.entries) if (e.value != null) e.key: bare(e.value)},
  List<dynamic>() => [for (final e in x) bare(e)],
  _ => x,
};

Future<void> check(String method, String path, String query, String? body, int status, String? answer, Future<Object?> Function(EngineApi) call) async {
  late http.Request seen;
  final api = EngineApi(ApiClient(door: () => (port: 5000, nonce: 'key'), client: MockClient((request) async {
    seen = request;
    return http.Response.bytes(utf8.encode(answer ?? ''), status);
  })));
  final got = await call(api);
  expect(seen.method, method);
  expect(seen.url.toString().split('?').first, 'https://127.0.0.1:5000$path');
  expect(seen.url.queryParameters, json(query));
  expect(seen.headers['X-DKBT-Nonce'], 'key');
  expect(seen.headers.containsKey('Idempotency-Key'), method == 'POST' || method == 'PATCH');
  expect(seen.body.isEmpty ? null : jsonDecode(seen.body), body == null ? null : jsonDecode(body));
  expect(bare(got), answer == null ? null : bare(jsonDecode(answer)));
}

void main() {
  testWidgets('getDashboard', (_) => check(
    'GET', '/', '{"fy": "a b/c", "month": "a b/c"}', null, 200, '{"alertsBadge": 0, "watchCount": 2, "holdingCount": 1, "kpis": {"outstanding": {"amountMinor": 900000, "currency": "INR"}, "nextPayoutDate": "2027-01-05", "nextPayoutAmount": {"amountMinor": 45750, "currency": "INR"}}, "statusCounts": {"all": 3, "danger": 1, "maturing": 1, "matured": 1}, "ongoingSummary": {"count": 1, "upcoming": {"amountMinor": 45750, "currency": "INR"}, "interestReceived": {"amountMinor": 123000, "currency": "INR"}}, "holdings": [{"bondId": "bond-sample-1", "name": "sample", "status": "Danger", "isin": "INE000A00001", "instrument": "NCD • secured", "invested": {"amountMinor": 20000000, "currency": "INR"}, "receivedTotal": {"amountMinor": 123000, "currency": "INR"}, "lastPayoutDate": "2026-12-05"}], "returnsLedger": {"kpi": {"totalReceived": {"amountMinor": 123000, "currency": "INR"}, "tdsDeducted": {"amountMinor": 12300, "currency": "INR"}}, "months": [{"month": "2026-12", "interestReceived": {"amountMinor": 45750, "currency": "INR"}, "tds": {"amountMinor": 4575, "currency": "INR"}, "chip": "due"}]}, "cashflow": {"rhythm": {"monthlyRunRate": {"amountMinor": 45750, "currency": "INR"}, "taxTds": {"amountMinor": 4575, "currency": "INR"}}, "months": ["2026-12", "2027-01"], "monthSummary": {"month": "2026-12", "payoutCount": 1, "inflowTotal": {"amountMinor": 45750, "currency": "INR"}, "tdsTotal": {"amountMinor": 4575, "currency": "INR"}}, "payouts": [{"date": "2026-12-05", "company": "sample", "status": "On-going", "amount": {"amountMinor": 45750, "currency": "INR"}}]}, "topHolding": null, "recentAlerts": []}',
    (api) async => (await api.getDashboard(fy: 'a b/c', month: 'a b/c')).value.toJson(),
  ));
  testWidgets('getBonds', (_) => check(
    'GET', '/bonds', '{"view": "holding", "status": "Danger", "group": "allHoldings", "sort": "monthsLeft", "q": "a b/c", "cursor": "a b/c", "limit": "5"}', null, 200, '{"items": [{"id": "Opaque bond id (never a raw DB rowid).", "isin": "INE000A00001", "company": "sample", "name": "sample", "amount": {"amountMinor": 0, "currency": "INR"}, "watchState": "holding", "status": "Danger", "creditDay": 1, "listingStatus": "listed", "createdAt": "2026-12-03T10:00:00Z", "updatedAt": "2026-12-03T10:00:00Z", "series": null, "exchange": null, "payoutBlock": null, "startDate": null, "endDate": null, "tenureMonths": null, "maturity": null, "maturityDate": null, "faceValue": null, "rating": null, "agency": null, "couponPercent": null, "expectedYieldPercent": null, "payoutCycle": null, "issuerType": null, "secured": null, "broker": null, "purchaseDate": null, "goalId": null, "sourceNote": null, "qty": null, "brokerRef": null, "interestPayout": null, "fieldSources": null, "companyKey": "company-sample", "agencyName": null, "unrated": null, "noEndDate": false, "daysToMaturity": null, "payoutPlan": null, "liquidityGrade": null, "missing": [], "hasNewDetails": false, "ownValues": null}], "nextCursor": "Opaque pagination cursor", "sort": "monthsLeft", "counts": {"all": 3, "watching": 2, "danger": 1, "maturing": 0, "onGoing": 1, "matured": 0, "ratingLowered": 0, "newDetails": 0, "holding": 1, "activeAccruing": 2, "maturingRedeemed": 1}}',
    (api) async => (await api.getBonds(view: WatchState.holding, status: BondStatus.danger, group: GetBondsGroup.allHoldings, sort: WatchSort.monthsLeft, q: 'a b/c', cursor: 'a b/c', limit: 5)).value.toJson(),
  ));
  testWidgets('createBond', (_) => check(
    'POST', '/bonds', '{}', '{"isin": "INE000A00001", "watchState": "watching", "amount": {"amountMinor": 20000000, "currency": "INR"}, "confirmedRisk": "raised", "ownValues": {"company": null, "rating": "AA", "agency": "icra", "unrated": false, "couponPercent": 9.6, "faceValue": null, "payoutCycle": null, "issuerType": null, "listingStatus": null, "maturityDate": null, "noEndDate": true, "creditDay": null, "secured": null}, "expectedYieldPercent": 10.2, "qty": 10, "broker": "sample"}', 201, '{"id": "Opaque bond id (never a raw DB rowid).", "isin": "INE000A00001", "company": "sample", "name": "sample", "amount": {"amountMinor": 0, "currency": "INR"}, "watchState": "holding", "status": "Danger", "creditDay": 1, "listingStatus": "listed", "createdAt": "2026-12-03T10:00:00Z", "series": null, "exchange": null, "payoutBlock": null, "startDate": null, "endDate": null, "tenureMonths": null, "maturity": null, "maturityDate": null, "faceValue": null, "rating": null, "agency": null, "couponPercent": null, "expectedYieldPercent": null, "payoutCycle": null, "issuerType": null, "secured": null, "broker": null, "purchaseDate": null, "goalId": null, "sourceNote": null, "qty": null, "brokerRef": null, "interestPayout": null, "updatedAt": "2026-12-01T10:00:00Z", "fieldSources": null, "companyKey": "company-sample", "agencyName": null, "unrated": null, "noEndDate": false, "daysToMaturity": null, "payoutPlan": null, "liquidityGrade": null, "missing": [], "hasNewDetails": false, "ownValues": null}',
    (api) async => (await api.createBond(body: CreateBondRequest.fromJson(json('{"isin": "INE000A00001", "watchState": "watching", "amount": {"amountMinor": 20000000, "currency": "INR"}, "confirmedRisk": "raised", "ownValues": {"company": null, "rating": "AA", "agency": "icra", "unrated": false, "couponPercent": 9.6, "faceValue": null, "payoutCycle": null, "issuerType": null, "listingStatus": null, "maturityDate": null, "noEndDate": true, "creditDay": null, "secured": null}, "expectedYieldPercent": 10.2, "qty": 10, "broker": "sample"}')))).value.toJson(),
  ));
  testWidgets('getBond', (_) => check(
    'GET', '/bonds/a%20b%2Fc', '{}', null, 200, '{"id": "Opaque bond id (never a raw DB rowid).", "isin": "INE000A00001", "company": "sample", "name": "sample", "amount": {"amountMinor": 0, "currency": "INR"}, "watchState": "holding", "status": "Danger", "creditDay": 1, "listingStatus": "listed", "createdAt": "2026-12-03T10:00:00Z", "series": null, "exchange": null, "payoutBlock": null, "startDate": null, "endDate": null, "tenureMonths": null, "maturity": null, "maturityDate": null, "faceValue": null, "rating": null, "agency": null, "couponPercent": null, "expectedYieldPercent": null, "payoutCycle": null, "issuerType": null, "secured": null, "broker": null, "purchaseDate": null, "goalId": null, "sourceNote": null, "qty": null, "brokerRef": null, "interestPayout": null, "updatedAt": "2026-12-01T10:00:00Z", "fieldSources": null, "companyKey": "company-sample", "agencyName": null, "unrated": null, "noEndDate": false, "daysToMaturity": null, "payoutPlan": null, "liquidityGrade": null, "missing": [], "hasNewDetails": false, "ownValues": null}',
    (api) async => (await api.getBond(bondId: 'a b/c')).value.toJson(),
  ));
  testWidgets('updateBond', (_) => check(
    'PATCH', '/bonds/a%20b%2Fc', '{}', '{"broker": "sample", "sourceNote": "Referred by a colleague"}', 200, '{"id": "Opaque bond id (never a raw DB rowid).", "isin": "INE000A00001", "company": "sample", "name": "sample", "amount": {"amountMinor": 0, "currency": "INR"}, "watchState": "holding", "status": "On-going", "creditDay": 5, "listingStatus": "listed", "createdAt": "2026-12-03T10:00:00Z", "series": null, "exchange": null, "payoutBlock": null, "startDate": null, "endDate": null, "tenureMonths": null, "maturity": null, "maturityDate": null, "faceValue": null, "rating": null, "agency": null, "couponPercent": null, "expectedYieldPercent": null, "payoutCycle": null, "issuerType": null, "secured": null, "broker": null, "purchaseDate": null, "goalId": null, "sourceNote": null, "qty": null, "brokerRef": null, "interestPayout": null, "updatedAt": "2026-12-01T10:00:00Z", "fieldSources": null, "companyKey": "company-sample", "agencyName": null, "unrated": null, "noEndDate": false, "daysToMaturity": null, "payoutPlan": null, "liquidityGrade": null, "missing": [], "hasNewDetails": false, "ownValues": null}',
    (api) async => (await api.updateBond(bondId: 'a b/c', body: UpdateBondRequest.fromJson(json('{"broker": "sample", "sourceNote": "Referred by a colleague"}')), ifMatch: '7')).value.toJson(),
  ));
  testWidgets('deleteWatchBond', (_) => check(
    'DELETE', '/bonds/a%20b%2Fc', '{}', null, 204, null,
    (api) async => api.deleteWatchBond(bondId: 'a b/c').then((_) => null),
  ));
  testWidgets('getBondDetail', (_) => check(
    'GET', '/bonds/a%20b%2Fc/detail', '{}', null, 200, '{"bond": {"id": "Opaque bond id (never a raw DB rowid).", "isin": "INE000A00001", "company": "sample", "name": "sample", "amount": {"amountMinor": 0, "currency": "INR"}, "watchState": "holding", "status": "Danger", "creditDay": 1, "listingStatus": "listed", "createdAt": "2026-12-03T10:00:00Z", "series": null, "exchange": null, "payoutBlock": null, "startDate": null, "endDate": null, "tenureMonths": null, "maturity": null, "maturityDate": null, "faceValue": null, "rating": null, "agency": null, "couponPercent": null, "expectedYieldPercent": null, "payoutCycle": null, "issuerType": null, "secured": null, "broker": null, "purchaseDate": null, "goalId": null, "sourceNote": null, "qty": null, "brokerRef": null, "interestPayout": null, "updatedAt": "2026-12-01T10:00:00Z", "fieldSources": null, "companyKey": "company-sample", "agencyName": null, "unrated": null, "noEndDate": false, "daysToMaturity": null, "payoutPlan": null, "liquidityGrade": null, "missing": [], "hasNewDetails": false, "ownValues": null}, "returnsOverview": {"invested": {"amountMinor": 20000000, "currency": "INR"}, "received": {"amountMinor": 123000, "currency": "INR"}, "percentReturned": 0.62, "remaining": {"amountMinor": 19877000, "currency": "INR"}, "xirrPercent": 9.4}, "ratingAudit": {"state": "mismatch", "bondRating": "AAA", "agencyRating": "AA", "note": "Rating Mismatch: AAA · provider shows AA"}, "recentReceipts": [{"month": "2026-10", "amount": {"amountMinor": 41000, "currency": "INR"}}], "paymentsMiniLedger": [{"paymentId": "sample", "month": "2027-01", "amount": {"amountMinor": 45750, "currency": "INR"}, "status": "scheduled"}], "facts": null, "nextPayout": null}',
    (api) async => (await api.getBondDetail(bondId: 'a b/c')).value.toJson(),
  ));
  testWidgets('getBondHistory', (_) => check(
    'GET', '/bonds/a%20b%2Fc/history', '{"cursor": "a b/c", "limit": "5"}', null, 200, '{"items": [{"at": "2026-12-08T06:12:00Z", "field": "broker", "from": null, "to": "sample", "source": "user"}], "nextCursor": null}',
    (api) async => (await api.getBondHistory(bondId: 'a b/c', cursor: 'a b/c', limit: 5)).value.toJson(),
  ));
  testWidgets('refreshBondFacts', (_) => check(
    'POST', '/bonds/a%20b%2Fc/refresh', '{}', null, 200, '{"state": "success", "success": true, "lastFetched": "2026-12-08T06:12:00Z", "stale": false, "error": null, "done": 12, "total": 12, "failed": 0, "failure": null, "waitSeconds": 42, "nseReading": false, "nseSilent": false, "latestTradingDay": "2026-12-07"}',
    (api) async => (await api.refreshBondFacts(bondId: 'a b/c')).value.toJson(),
  ));
  testWidgets('setListingStatus', (_) => check(
    'POST', '/bonds/a%20b%2Fc/listing-status', '{}', '{"listingStatus": "listed"}', 200, '{"id": "Opaque bond id (never a raw DB rowid).", "isin": "INE000A00001", "company": "sample", "name": "sample", "amount": {"amountMinor": 0, "currency": "INR"}, "watchState": "holding", "status": "Danger", "creditDay": 1, "listingStatus": "listed", "createdAt": "2026-12-03T10:00:00Z", "series": null, "exchange": null, "payoutBlock": null, "startDate": null, "endDate": null, "tenureMonths": null, "maturity": null, "maturityDate": null, "faceValue": null, "rating": null, "agency": null, "couponPercent": null, "expectedYieldPercent": null, "payoutCycle": null, "issuerType": null, "secured": null, "broker": null, "purchaseDate": null, "goalId": null, "sourceNote": null, "qty": null, "brokerRef": null, "interestPayout": null, "updatedAt": "2026-12-01T10:00:00Z", "fieldSources": null, "companyKey": "company-sample", "agencyName": null, "unrated": null, "noEndDate": false, "daysToMaturity": null, "payoutPlan": null, "liquidityGrade": null, "missing": [], "hasNewDetails": false, "ownValues": null}',
    (api) async => (await api.setListingStatus(bondId: 'a b/c', body: SetListingStatusRequest.fromJson(json('{"listingStatus": "listed"}')))).value.toJson(),
  ));
  testWidgets('removeInvalidBond', (_) => check(
    'POST', '/bonds/a%20b%2Fc/remove-invalid', '{}', null, 204, null,
    (api) async => api.removeInvalidBond(bondId: 'a b/c').then((_) => null),
  ));
  testWidgets('moveBond', (_) => check(
    'POST', '/bonds/a%20b%2Fc/move', '{}', '{"target": "holding", "quantity": 10, "amount": {"amountMinor": 100000, "currency": "INR"}, "executionDate": "2026-12-01", "brokerRef": "REF-1", "goalId": null, "creditDay": 5}', 200, '{"id": "Opaque bond id (never a raw DB rowid).", "isin": "INE000A00001", "company": "sample", "name": "sample", "amount": {"amountMinor": 0, "currency": "INR"}, "watchState": "holding", "status": "Danger", "creditDay": 1, "listingStatus": "listed", "createdAt": "2026-12-03T10:00:00Z", "series": null, "exchange": null, "payoutBlock": null, "startDate": null, "endDate": null, "tenureMonths": null, "maturity": null, "maturityDate": null, "faceValue": null, "rating": null, "agency": null, "couponPercent": null, "expectedYieldPercent": null, "payoutCycle": null, "issuerType": null, "secured": null, "broker": null, "purchaseDate": null, "goalId": null, "sourceNote": null, "qty": null, "brokerRef": null, "interestPayout": null, "updatedAt": "2026-12-01T10:00:00Z", "fieldSources": null, "companyKey": "company-sample", "agencyName": null, "unrated": null, "noEndDate": false, "daysToMaturity": null, "payoutPlan": null, "liquidityGrade": null, "missing": [], "hasNewDetails": false, "ownValues": null}',
    (api) async => (await api.moveBond(bondId: 'a b/c', body: MoveBondRequest.fromJson(json('{"target": "holding", "quantity": 10, "amount": {"amountMinor": 100000, "currency": "INR"}, "executionDate": "2026-12-01", "brokerRef": "REF-1", "goalId": null, "creditDay": 5}')))).value.toJson(),
  ));
  testWidgets('getBondFacts', (_) => check(
    'GET', '/facts/a%20b%2Fc', '{}', null, 200, '{"isin": "INE000A00001", "fetchedAt": "2026-12-03T10:00:00Z", "source": "nsdl", "company": null, "couponPercent": null, "payoutCycle": null, "faceValue": null, "rating": null, "ratingAgency": null, "issuerType": null, "secured": null, "listingStatus": null, "maturityDate": null}',
    (api) async => (await api.getBondFacts(isin: 'a b/c')).value.toJson(),
  ));
  testWidgets('browseFacts', (_) => check(
    'GET', '/facts', '{"q": "a b/c", "cursor": "a b/c", "limit": "5"}', null, 200, '{"items": [{"isin": "INE000A00001", "company": "sample", "fetchedAt": "2026-12-08T06:00:00Z", "source": "nsdl", "couponPercent": null, "payoutCycle": null, "faceValue": null, "rating": null, "ratingAgency": null, "issuerType": null, "secured": null, "listingStatus": null, "maturityDate": null}], "nextCursor": null, "total": 1}',
    (api) async => (await api.browseFacts(q: 'a b/c', cursor: 'a b/c', limit: 5)).value.toJson(),
  ));
  testWidgets('lookupIsin', (_) => check(
    'GET', '/watch/lookup', '{"isin": "a b/c"}', null, 200, '{"isin": "INE000A00001", "state": "found", "company": null, "rating": null, "agency": null, "agencyName": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "noEndDate": false, "creditDay": null, "listingStatus": null, "unrated": null, "agencyRatings": [], "agenciesDiffer": false, "ratingSignals": [], "ratingHistory": [], "negativeWatches": [], "earlyEnd": null, "paidLast": null, "deepDiscount": false, "nextInterestDate": null, "nextInterestEstimated": null, "payoutPlan": {"maturityDate": null, "noEndDate": false, "ended": false, "monthsLeft": null, "daysLeft": null, "endsSoon": false, "paymentsLeft": null, "nextInterestDate": null, "nextInterestEstimated": null}, "liquidity": {"reading": false, "grade": null, "daysKnown": 0, "daysTraded": 0, "lastTradedOn": null, "lastPrice": null, "bondsTraded": 0, "valueTraded": {"amountMinor": 0, "currency": "INR"}, "trades": 0, "bondsPerTradedDay": null, "latestDays": [], "asOf": null}, "duplicateInWatchlist": null, "existingBroker": null, "isinLocked": false, "identitySource": "fetch", "staleData": false, "olderFacts": [], "factSources": {"company": null, "rating": null, "agency": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "creditDay": null, "listingStatus": null, "earlyEnd": null, "paidLast": null}, "factDays": {"company": null, "rating": null, "agency": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "creditDay": null, "listingStatus": null, "earlyEnd": null, "paidLast": null}, "fetchedAt": "2026-12-23T10:00:00Z", "ownValues": null}',
    (api) async => (await api.lookupIsin(isin: 'a b/c')).value.toJson(),
  ));
  testWidgets('applyLookup', (_) => check(
    'POST', '/watch/lookup/applied', '{}', '{"isin": "INE000A00001"}', 200, '{"isin": "INE000A00001", "state": "found", "company": null, "rating": null, "agency": null, "agencyName": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "noEndDate": false, "creditDay": null, "listingStatus": null, "unrated": null, "agencyRatings": [], "agenciesDiffer": false, "ratingSignals": [], "ratingHistory": [], "negativeWatches": [], "earlyEnd": null, "paidLast": null, "deepDiscount": false, "nextInterestDate": null, "nextInterestEstimated": null, "payoutPlan": {"maturityDate": null, "noEndDate": false, "ended": false, "monthsLeft": null, "daysLeft": null, "endsSoon": false, "paymentsLeft": null, "nextInterestDate": null, "nextInterestEstimated": null}, "liquidity": {"reading": false, "grade": null, "daysKnown": 0, "daysTraded": 0, "lastTradedOn": null, "lastPrice": null, "bondsTraded": 0, "valueTraded": {"amountMinor": 0, "currency": "INR"}, "trades": 0, "bondsPerTradedDay": null, "latestDays": [], "asOf": null}, "duplicateInWatchlist": null, "existingBroker": null, "isinLocked": false, "identitySource": "fetch", "staleData": false, "olderFacts": [], "factSources": {"company": null, "rating": null, "agency": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "creditDay": null, "listingStatus": null, "earlyEnd": null, "paidLast": null}, "factDays": {"company": null, "rating": null, "agency": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "creditDay": null, "listingStatus": null, "earlyEnd": null, "paidLast": null}, "fetchedAt": "2026-12-23T10:00:00Z", "ownValues": null}',
    (api) async => (await api.applyLookup(body: ApplyLookupRequest.fromJson(json('{"isin": "INE000A00001"}')))).value.toJson(),
  ));
  testWidgets('getWatchDetail', (_) => check(
    'GET', '/watch/bonds/a%20b%2Fc', '{}', null, 200, '{"bond": {"id": "Opaque bond id (never a raw DB rowid).", "isin": "INE000A00001", "company": "sample", "name": "sample", "amount": {"amountMinor": 0, "currency": "INR"}, "watchState": "watching", "status": "Danger", "creditDay": 1, "listingStatus": "listed", "createdAt": "2026-12-03T10:00:00Z", "series": null, "exchange": null, "payoutBlock": null, "startDate": null, "endDate": null, "tenureMonths": null, "maturity": null, "maturityDate": null, "faceValue": null, "rating": null, "agency": null, "couponPercent": null, "expectedYieldPercent": null, "payoutCycle": null, "issuerType": null, "secured": null, "broker": null, "purchaseDate": null, "goalId": null, "sourceNote": null, "qty": null, "brokerRef": null, "interestPayout": null, "updatedAt": "2026-12-01T10:00:00Z", "fieldSources": null, "companyKey": "company-sample", "agencyName": null, "unrated": null, "noEndDate": false, "daysToMaturity": null, "payoutPlan": null, "liquidityGrade": null, "missing": [], "hasNewDetails": false, "ownValues": null}, "before": {"company": null, "rating": null, "couponPercent": 9.0, "faceValue": null, "payoutCycle": null, "issuerType": null, "listingStatus": null, "maturityDate": null, "noEndDate": false, "creditDay": null, "secured": null, "coverPercent": null}, "brokers": [{"broker": "Zerodha-Kite", "expectedYieldPercent": 9.6}], "facts": {"isin": "INE000A00001", "state": "found", "company": null, "rating": null, "agency": null, "agencyName": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "noEndDate": false, "creditDay": null, "listingStatus": null, "unrated": null, "agencyRatings": [], "agenciesDiffer": false, "ratingSignals": [], "ratingHistory": [], "negativeWatches": [], "earlyEnd": null, "paidLast": null, "deepDiscount": false, "nextInterestDate": null, "nextInterestEstimated": null, "payoutPlan": {"maturityDate": null, "noEndDate": false, "ended": false, "monthsLeft": null, "daysLeft": null, "endsSoon": false, "paymentsLeft": null, "nextInterestDate": null, "nextInterestEstimated": null}, "liquidity": {"reading": false, "grade": null, "daysKnown": 0, "daysTraded": 0, "lastTradedOn": null, "lastPrice": null, "bondsTraded": 0, "valueTraded": {"amountMinor": 0, "currency": "INR"}, "trades": 0, "bondsPerTradedDay": null, "latestDays": [], "asOf": null}, "duplicateInWatchlist": null, "existingBroker": null, "isinLocked": false, "identitySource": "fetch", "staleData": false, "olderFacts": [], "factSources": {"company": null, "rating": null, "agency": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "creditDay": null, "listingStatus": null, "earlyEnd": null, "paidLast": null}, "factDays": {"company": null, "rating": null, "agency": null, "issuerType": null, "couponPercent": null, "faceValue": null, "payoutCycle": null, "secured": null, "assetCover": null, "maturityDate": null, "creditDay": null, "listingStatus": null, "earlyEnd": null, "paidLast": null}, "fetchedAt": "2026-12-23T10:00:00Z", "ownValues": null}}',
    (api) async => (await api.getWatchDetail(bondId: 'a b/c')).value.toJson(),
  ));
  testWidgets('getWatchMonths', (_) => check(
    'GET', '/watch/months', '{"isin": "a b/c", "payoutCycle": "monthly", "maturityDate": "a b/c", "noEndDate": "true", "creditDay": "5", "couponPercent": "9.6"}', null, 200, '{"maturityDate": "2029-03-31", "noEndDate": false, "ended": false, "monthsLeft": 27, "daysLeft": 825, "endsSoon": false, "paymentsLeft": 28, "nextInterestDate": "2026-12-31", "nextInterestEstimated": true}',
    (api) async => (await api.getWatchMonths(isin: 'a b/c', payoutCycle: PayoutCycle.monthly, maturityDate: 'a b/c', noEndDate: true, creditDay: 5, couponPercent: 9.6)).value.toJson(),
  ));
  testWidgets('getLiquidity', (_) => check(
    'GET', '/watch/liquidity', '{"isin": "a b/c"}', null, 200, '{"reading": true, "grade": null, "daysKnown": 12, "daysTraded": 9, "lastTradedOn": "2026-12-24", "lastPrice": {"amountMinor": 100000, "currency": "INR"}, "bondsTraded": 2950, "valueTraded": {"amountMinor": 295000000, "currency": "INR"}, "trades": 110, "bondsPerTradedDay": 328, "latestDays": [{"on": "2026-12-24", "bonds": 300, "price": {"amountMinor": 100000, "currency": "INR"}, "value": {"amountMinor": 30000000, "currency": "INR"}}], "asOf": "2026-12-24"}',
    (api) async => (await api.getLiquidity(isin: 'a b/c')).value.toJson(),
  ));
  testWidgets('markChangesSeen', (_) => check(
    'POST', '/watch/bonds/a%20b%2Fc/seen', '{}', null, 204, null,
    (api) async => api.markChangesSeen(bondId: 'a b/c').then((_) => null),
  ));
  testWidgets('setWatchSort', (_) => check(
    'POST', '/watch/sort', '{}', '{"sort": "expectedYield"}', 204, null,
    (api) async => api.setWatchSort(body: SetWatchSortRequest.fromJson(json('{"sort": "expectedYield"}'))).then((_) => null),
  ));
  testWidgets('refreshWatchlist', (_) => check(
    'POST', '/watch/refresh', '{}', null, 200, '{"state": "success", "success": true, "lastFetched": "2026-12-08T06:12:00Z", "stale": false, "error": null, "done": 12, "total": 12, "failed": 0, "failure": null, "waitSeconds": 42, "nseReading": false, "nseSilent": false, "latestTradingDay": "2026-12-07"}',
    (api) async => (await api.refreshWatchlist()).value.toJson(),
  ));
  testWidgets('getPayments', (_) => check(
    'GET', '/bonds/a%20b%2Fc/payments', '{"cursor": "a b/c", "limit": "5"}', null, 200, '{"items": [{"id": "sample", "bondId": "FK -> Bond.", "month": "2027-01", "amount": {"amountMinor": 0, "currency": "INR"}, "paid": true, "tdsApplied": true, "paymentType": null, "cycleNumber": null, "scheduledGross": null, "expectedNet": null, "interest": null, "principal": null, "tds": null, "creditDate": null, "remarksChip": null, "note": null, "exitDate": null, "liquidationProceeds": null, "exitReasonChip": null, "exitRemark": null, "updatedAt": "2026-12-01T10:00:00Z"}], "nextCursor": "Opaque pagination cursor"}',
    (api) async => (await api.getPayments(bondId: 'a b/c', cursor: 'a b/c', limit: 5)).value.toJson(),
  ));
  testWidgets('createPayment', (_) => check(
    'POST', '/bonds/a%20b%2Fc/payments', '{}', '{"month": "2027-01", "amount": {"amountMinor": 1000, "currency": "INR"}, "paymentType": "interestAfterTds", "cycleNumber": 3, "scheduledGross": {"amountMinor": 1000, "currency": "INR"}, "expectedNet": {"amountMinor": 900, "currency": "INR"}, "interest": {"amountMinor": 1000, "currency": "INR"}, "tds": {"amountMinor": 100, "currency": "INR"}, "creditDate": "2027-01-05", "remarksChip": "onTime"}', 201, '{"id": "sample", "bondId": "FK -> Bond.", "month": "2027-01", "amount": {"amountMinor": 0, "currency": "INR"}, "paid": true, "tdsApplied": true, "paymentType": null, "cycleNumber": null, "scheduledGross": null, "expectedNet": null, "interest": null, "principal": null, "tds": null, "creditDate": null, "remarksChip": null, "note": null, "exitDate": null, "liquidationProceeds": null, "exitReasonChip": null, "exitRemark": null, "updatedAt": "2026-12-01T10:00:00Z"}',
    (api) async => (await api.createPayment(bondId: 'a b/c', body: CreatePaymentRequest.fromJson(json('{"month": "2027-01", "amount": {"amountMinor": 1000, "currency": "INR"}, "paymentType": "interestAfterTds", "cycleNumber": 3, "scheduledGross": {"amountMinor": 1000, "currency": "INR"}, "expectedNet": {"amountMinor": 900, "currency": "INR"}, "interest": {"amountMinor": 1000, "currency": "INR"}, "tds": {"amountMinor": 100, "currency": "INR"}, "creditDate": "2027-01-05", "remarksChip": "onTime"}')))).value.toJson(),
  ));
  testWidgets('updatePayment', (_) => check(
    'PATCH', '/payments/a%20b%2Fc', '{}', '{"remarksChip": "onTime", "paymentType": "interestAfterTds"}', 200, '{"id": "sample", "bondId": "FK -> Bond.", "month": "2027-01", "amount": {"amountMinor": 0, "currency": "INR"}, "paid": true, "tdsApplied": true, "paymentType": null, "cycleNumber": null, "scheduledGross": null, "expectedNet": null, "interest": null, "principal": null, "tds": null, "creditDate": null, "remarksChip": null, "note": null, "exitDate": null, "liquidationProceeds": null, "exitReasonChip": null, "exitRemark": null, "updatedAt": "2026-12-01T10:00:00Z"}',
    (api) async => (await api.updatePayment(paymentId: 'a b/c', body: UpdatePaymentRequest.fromJson(json('{"remarksChip": "onTime", "paymentType": "interestAfterTds"}')), ifMatch: '7')).value.toJson(),
  ));
  testWidgets('getCashflowMatrix', (_) => check(
    'GET', '/portfolio/cashflow', '{"cy": "a b/c"}', null, 200, '{"cy": "2026", "months": ["2026-12", "2027-01"], "rows": [{"issuer": "sample", "isin": "INE000A00001", "bondId": "bond-sample-1", "cells": [{"month": "2027-01", "kind": "sched", "date": "2027-01-05", "cycleNumber": 3, "scheduledGross": {"amountMinor": 45750, "currency": "INR"}, "expectedNet": {"amountMinor": 41175, "currency": "INR"}, "amount": null, "paymentId": null}]}], "totalInflow": [{"month": "2027-01", "amount": {"amountMinor": 45750, "currency": "INR"}}]}',
    (api) async => (await api.getCashflowMatrix(cy: 'a b/c')).value.toJson(),
  ));
  testWidgets('getPayoutSchedule', (_) => check(
    'GET', '/portfolio/schedule', '{"cy": "a b/c", "cursor": "a b/c", "limit": "5"}', null, 200, '{"items": [{"bondId": "bond-sample-1", "isin": "INE000A00001", "company": "sample", "month": "2027-01", "kind": "sched", "date": "2027-01-05", "amount": {"amountMinor": 45750, "currency": "INR"}, "paymentId": null}], "nextCursor": null}',
    (api) async => (await api.getPayoutSchedule(cy: 'a b/c', cursor: 'a b/c', limit: 5)).value.toJson(),
  ));
  testWidgets('getGoals', (_) => check(
    'GET', '/goals', '{"sort": "status", "cursor": "a b/c", "limit": "5"}', null, 200, '{"items": [{"id": "sample", "name": "sample", "monthlyAmount": {"amountMinor": 0, "currency": "INR"}, "startDate": "2026-12-03", "endDate": "2026-12-03", "targetAmount": {"amountMinor": 0, "currency": "INR"}, "totalMonths": 1, "savedAmount": null, "note": null, "status": "active", "health": null, "completedMonths": null, "missedMonthsCount": null, "paceText": null, "updatedAt": "2026-12-01T10:00:00Z"}], "nextCursor": "Opaque pagination cursor", "total": 2, "counts": {"all": 2, "active": 2, "achieved": 0, "archived": 0}}',
    (api) async => (await api.getGoals(sort: GetGoalsSort.status, cursor: 'a b/c', limit: 5)).value.toJson(),
  ));
  testWidgets('createGoal', (_) => check(
    'POST', '/goals', '{}', '{"name": "sample", "monthlyAmount": {"amountMinor": 0, "currency": "INR"}, "startDate": "2026-12-03", "endDate": "2026-12-03"}', 201, '{"id": "sample", "name": "sample", "monthlyAmount": {"amountMinor": 0, "currency": "INR"}, "startDate": "2026-12-03", "endDate": "2026-12-03", "targetAmount": {"amountMinor": 0, "currency": "INR"}, "totalMonths": 1, "savedAmount": null, "note": null, "status": "active", "health": null, "completedMonths": null, "missedMonthsCount": null, "paceText": null, "updatedAt": "2026-12-01T10:00:00Z"}',
    (api) async => (await api.createGoal(body: CreateGoalRequest.fromJson(json('{"name": "sample", "monthlyAmount": {"amountMinor": 0, "currency": "INR"}, "startDate": "2026-12-03", "endDate": "2026-12-03"}')))).value.toJson(),
  ));
  testWidgets('getGoalDetail', (_) => check(
    'GET', '/goals/a%20b%2Fc', '{}', null, 200, '{"goal": {"id": "sample", "name": "sample", "monthlyAmount": {"amountMinor": 0, "currency": "INR"}, "startDate": "2026-12-03", "endDate": "2026-12-03", "targetAmount": {"amountMinor": 0, "currency": "INR"}, "totalMonths": 1, "savedAmount": null, "note": null, "status": "active", "health": null, "completedMonths": null, "missedMonthsCount": null, "paceText": null, "updatedAt": "2026-12-01T10:00:00Z"}, "months": [{"month": "2026-12", "target": {"amountMinor": 0, "currency": "INR"}, "invested": {"amountMinor": 0, "currency": "INR"}, "returns": {"amountMinor": 0, "currency": "INR"}, "runningTotal": {"amountMinor": 0, "currency": "INR"}}], "totals": {"months": 12, "completed": 1, "target": {"amountMinor": 6000000, "currency": "INR"}, "invested": {"amountMinor": 20000000, "currency": "INR"}, "returns": {"amountMinor": 123000, "currency": "INR"}}, "linkedBonds": [{"bondId": "bond-sample-1", "name": "sample", "totalInterestReceived": {"amountMinor": 123000, "currency": "INR"}}], "missedMonthsCount": null}',
    (api) async => (await api.getGoalDetail(goalId: 'a b/c')).value.toJson(),
  ));
  testWidgets('updateGoal', (_) => check(
    'PATCH', '/goals/a%20b%2Fc', '{}', '{"monthlyAmount": {"amountMinor": 500000, "currency": "INR"}}', 200, '{"id": "sample", "name": "sample", "monthlyAmount": {"amountMinor": 0, "currency": "INR"}, "startDate": "2026-12-03", "endDate": "2026-12-03", "targetAmount": {"amountMinor": 0, "currency": "INR"}, "totalMonths": 1, "savedAmount": null, "note": null, "status": "active", "health": null, "completedMonths": null, "missedMonthsCount": null, "paceText": null, "updatedAt": "2026-12-01T10:00:00Z"}',
    (api) async => (await api.updateGoal(goalId: 'a b/c', body: UpdateGoalRequest.fromJson(json('{"monthlyAmount": {"amountMinor": 500000, "currency": "INR"}}')), ifMatch: '7')).value.toJson(),
  ));
  testWidgets('archiveGoal', (_) => check(
    'POST', '/goals/a%20b%2Fc/archive', '{}', null, 200, '{"id": "sample", "name": "sample", "monthlyAmount": {"amountMinor": 0, "currency": "INR"}, "startDate": "2026-12-03", "endDate": "2026-12-03", "targetAmount": {"amountMinor": 0, "currency": "INR"}, "totalMonths": 1, "savedAmount": null, "note": null, "status": "active", "health": null, "completedMonths": null, "missedMonthsCount": null, "paceText": null, "updatedAt": "2026-12-01T10:00:00Z"}',
    (api) async => (await api.archiveGoal(goalId: 'a b/c')).value.toJson(),
  ));
  testWidgets('getAlerts', (_) => check(
    'GET', '/alerts', '{"severity": "Danger", "cursor": "a b/c", "limit": "5"}', null, 200, '{"items": [{"id": "sample", "createdAt": "2026-12-03T10:00:00Z", "severity": "Danger", "title": "sample", "body": "sample", "message": "sample", "bondId": "bond-sample-1", "action": "open", "read": false, "direction": "downgrade", "ratingChange": {"isin": "INE000A00001", "company": "Example Infra Limited", "agency": "care", "agencyName": null, "signal": "lowered", "from": "AA", "to": "AA-", "on": "2026-10-14"}}], "nextCursor": "Opaque pagination cursor", "counts": {"all": 4, "danger": 1, "mismatch": 1, "payouts": 2}}',
    (api) async => (await api.getAlerts(severity: AlertSeverity.danger, cursor: 'a b/c', limit: 5)).value.toJson(),
  ));
  testWidgets('getAlert', (_) => check(
    'GET', '/alerts/a%20b%2Fc', '{}', null, 200, '{"id": "sample", "createdAt": "2026-12-03T10:00:00Z", "severity": "Danger", "title": "sample", "body": "sample", "message": "sample", "bondId": "bond-sample-1", "action": "open", "read": true, "direction": "downgrade", "ratingChange": {"isin": "INE000A00001", "company": "Example Infra Limited", "agency": "care", "agencyName": null, "signal": "lowered", "from": "AA", "to": "AA-", "on": "2026-10-14"}}',
    (api) async => (await api.getAlert(alertId: 'a b/c')).value.toJson(),
  ));
  testWidgets('dismissAlert', (_) => check(
    'POST', '/alerts/a%20b%2Fc', '{}', null, 204, null,
    (api) async => api.dismissAlert(alertId: 'a b/c').then((_) => null),
  ));
  testWidgets('markAllAlertsRead', (_) => check(
    'POST', '/alerts/read-all', '{}', null, 204, null,
    (api) async => api.markAllAlertsRead().then((_) => null),
  ));
  testWidgets('clearAlerts', (_) => check(
    'POST', '/alerts/clear', '{}', null, 204, null,
    (api) async => api.clearAlerts().then((_) => null),
  ));
  testWidgets('searchEntities', (_) => check(
    'GET', '/search', '{"q": "a b/c", "scope": "all", "cursor": "a b/c", "limit": "5"}', null, 200, '{"items": [{"entityType": "bond", "id": "sample", "title": "sample", "isin": "INE000A00001", "ratingChip": "AAA CRISIL", "status": "On-going", "watchState": "holding", "amount": {"amountMinor": 20000000, "currency": "INR"}, "payoutDate": "2027-01-05", "subtitle": null, "yieldPercent": null, "broker": null, "endDate": null, "linkedBondCount": null, "progressPercent": null, "mappedYield": null}, {"entityType": "goal", "id": "goal-sample-1", "title": "sample", "endDate": "2027-12-01", "linkedBondCount": 2, "progressPercent": 34, "subtitle": null, "isin": null, "ratingChip": null, "status": null, "watchState": null, "yieldPercent": null, "broker": null, "amount": null, "payoutDate": null, "mappedYield": null}], "nextCursor": "Opaque pagination cursor", "query": "sample", "scope": "all", "exactIsinDetected": false, "directFetchReady": false, "total": 2, "counts": {"portfolio": 1, "watchlist": 0, "goals": 1}, "exactIsinPreview": null}',
    (api) async => (await api.searchEntities(q: 'a b/c', scope: SearchEntitiesScope.all, cursor: 'a b/c', limit: 5)).value.toJson(),
  ));
  testWidgets('getPrefs', (_) => check(
    'GET', '/prefs', '{}', null, 200, '{"hideAmounts": false, "startupHideAmounts": false, "biometricLock": true, "lockTimeout": "immediate", "alertPayout": true, "alertRating": true, "alertSync": true, "emailAlert": false, "emailAddress": null, "autoFetch": false, "autoFetchComingSoon": true, "autoFetchLastSyncedAt": null, "lastBackupAt": null, "snapshotStatus": "fresh", "notificationRetentionDays": 90, "systemInformation": {"appVersion": "1.0.12", "platform": "android", "locale": "en-IN"}, "watchlistAutoDeleteDays": 3, "gmailConnected": false, "driveConnected": false, "extraLockOn": false, "driveEmailAddress": null, "lastEmailSentAt": null}',
    (api) async => (await api.getPrefs()).value.toJson(),
  ));
  testWidgets('updatePrefs', (_) => check(
    'PATCH', '/prefs', '{}', '{"lockTimeout": "fiveMinutes", "emailAddress": "alerts@example.com"}', 200, '{"hideAmounts": false, "startupHideAmounts": false, "biometricLock": true, "lockTimeout": "immediate", "alertPayout": true, "alertRating": true, "alertSync": true, "emailAlert": false, "emailAddress": null, "autoFetch": false, "autoFetchComingSoon": true, "autoFetchLastSyncedAt": null, "lastBackupAt": null, "snapshotStatus": "fresh", "notificationRetentionDays": 90, "systemInformation": {"appVersion": "1.0.12", "platform": "android", "locale": "en-IN"}, "watchlistAutoDeleteDays": 3, "gmailConnected": false, "driveConnected": false, "extraLockOn": false, "driveEmailAddress": null, "lastEmailSentAt": null}',
    (api) async => (await api.updatePrefs(body: UpdatePrefsRequest.fromJson(json('{"lockTimeout": "fiveMinutes", "emailAddress": "alerts@example.com"}')), ifMatch: '7')).value.toJson(),
  ));
  testWidgets('autoFetchConsent', (_) => check(
    'POST', '/prefs/auto-fetch/consent', '{}', '{"consent": true}', 200, '{"hideAmounts": false, "startupHideAmounts": false, "biometricLock": true, "lockTimeout": "immediate", "alertPayout": true, "alertRating": true, "alertSync": true, "emailAlert": false, "emailAddress": null, "autoFetch": false, "autoFetchComingSoon": true, "autoFetchLastSyncedAt": null, "lastBackupAt": null, "snapshotStatus": "fresh", "notificationRetentionDays": 90, "systemInformation": {"appVersion": "1.0.12", "platform": "android", "locale": "en-IN"}, "watchlistAutoDeleteDays": 3, "gmailConnected": false, "driveConnected": false, "extraLockOn": false, "driveEmailAddress": null, "lastEmailSentAt": null}',
    (api) async => (await api.autoFetchConsent(body: AutoFetchConsentRequest.fromJson(json('{"consent": true}')))).value.toJson(),
  ));
  testWidgets('autoFetchSync', (_) => check(
    'POST', '/prefs/auto-fetch/sync', '{}', null, 200, '{"state": "success", "success": true, "lastFetched": "2026-12-08T06:12:00Z", "stale": false, "error": null, "done": 12, "total": 12, "failed": 0, "failure": null, "waitSeconds": 42, "nseReading": false, "nseSilent": false, "latestTradingDay": "2026-12-07"}',
    (api) async => (await api.autoFetchSync()).value.toJson(),
  ));
  testWidgets('testEmailAlert', (_) => check(
    'POST', '/prefs/email/test', '{}', null, 200, '{"sent": true, "error": null}',
    (api) async => (await api.testEmailAlert()).value.toJson(),
  ));
  testWidgets('getAbout', (_) => check(
    'GET', '/about', '{}', null, 200, '{"version": "1.0.12", "tagline": "Offline bond portfolio tracker", "verifiedStable": true, "updateAvailable": true, "checkStatus": "updateAvailable", "lastCheckedAt": "2026-12-08T06:00:00Z", "latestVersion": "1.0.13", "releaseNotesLabel": "Release notes (v1.0.13 ›)", "releaseNotesUrl": "https://github.com/Adi-Mudi/dk-bond-tracker/releases", "releaseNotesBody": "sample", "sourceUrl": "https://github.com/dk-bond-tracker", "feedbackDeskSla": "24 banking hours", "license": "MIT Community", "updateDismissed": false, "remindTomorrowAt": null, "storageInformation": null, "downloadUrl": null}',
    (api) async => (await api.getAbout()).value.toJson(),
  ));
  testWidgets('dismissUpdate', (_) => check(
    'POST', '/about/update/dismiss', '{}', '{"mode": "remindTomorrow"}', 204, null,
    (api) async => api.dismissUpdate(body: DismissUpdateRequest.fromJson(json('{"mode": "remindTomorrow"}'))).then((_) => null),
  ));
  testWidgets('checkUpdates', (_) => check(
    'GET', '/updates', '{}', null, 200, '{"version": "1.0.12", "tagline": "Offline bond portfolio tracker", "verifiedStable": true, "updateAvailable": true, "checkStatus": "updateAvailable", "lastCheckedAt": "2026-12-08T06:00:00Z", "latestVersion": "1.0.13", "releaseNotesLabel": "Release notes (v1.0.13 ›)", "releaseNotesUrl": "https://github.com/Adi-Mudi/dk-bond-tracker/releases", "releaseNotesBody": "sample", "sourceUrl": "https://github.com/dk-bond-tracker", "feedbackDeskSla": "24 banking hours", "license": "MIT Community", "updateDismissed": false, "remindTomorrowAt": null, "storageInformation": null, "downloadUrl": null}',
    (api) async => (await api.checkUpdates()).value.toJson(),
  ));
  testWidgets('getSyncState', (_) => check(
    'GET', '/sync', '{}', null, 200, '{"state": "synced", "success": true, "lastFetched": "2026-12-08T06:12:00Z", "stale": false, "error": null, "done": 12, "total": 12, "failed": 0, "failure": null, "waitSeconds": 42, "nseReading": false, "nseSilent": false, "latestTradingDay": "2026-12-07"}',
    (api) async => (await api.getSyncState()).value.toJson(),
  ));
  testWidgets('triggerSync', (_) => check(
    'POST', '/sync', '{}', null, 200, '{"state": "success", "success": true, "lastFetched": "2026-12-08T06:12:00Z", "stale": false, "error": null, "done": 12, "total": 12, "failed": 0, "failure": null, "waitSeconds": 42, "nseReading": false, "nseSilent": false, "latestTradingDay": "2026-12-07"}',
    (api) async => (await api.triggerSync()).value.toJson(),
  ));
  testWidgets('disconnectGmail', (_) => check(
    'POST', '/gmail/disconnect', '{}', null, 204, null,
    (api) async => api.disconnectGmail().then((_) => null),
  ));
  testWidgets('disconnectDrive', (_) => check(
    'POST', '/drive/disconnect', '{}', null, 204, null,
    (api) async => api.disconnectDrive().then((_) => null),
  ));
  testWidgets('listBackups', (_) => check(
    'GET', '/backups', '{}', null, 200, '{"backups": [{"backupId": "01J8XK9Q2M4N6P8R0S2T4V6W8X", "createdAt": "2026-12-20T04:11:00Z", "appVersion": "1.3.0", "hasExtraLock": false, "isRestorable": true}]}',
    (api) async => (await api.listBackups()).value.toJson(),
  ));
  testWidgets('createBackup', (_) => check(
    'POST', '/backups', '{}', '{"automatic": false}', 200, '{"made": true, "backup": {"backupId": "01J8XK9Q2M4N6P8R0S2T4V6W8X", "createdAt": "2026-12-20T04:11:00Z", "appVersion": "1.3.0", "hasExtraLock": false, "isRestorable": true}}',
    (api) async => (await api.createBackup(body: CreateBackupRequest.fromJson(json('{"automatic": false}')))).value.toJson(),
  ));
  testWidgets('restoreBackup', (_) => check(
    'POST', '/backups/a%20b%2Fc/restore', '{}', '{"password": null}', 200, '{"createdAt": "2026-12-20T04:11:00Z", "bonds": 14, "goals": 3}',
    (api) async => (await api.restoreBackup(backupId: 'a b/c', body: RestoreBackupRequest.fromJson(json('{"password": null}')))).value.toJson(),
  ));
  testWidgets('setExtraLock', (_) => check(
    'POST', '/backups/extra-lock', '{}', '{"password": "correct horse battery staple"}', 200, '{"made": true, "backup": {"backupId": "01J8XK9Q2M4N6P8R0S2T4V6W8X", "createdAt": "2026-12-20T04:11:00Z", "appVersion": "1.3.0", "hasExtraLock": true, "isRestorable": true}}',
    (api) async => (await api.setExtraLock(body: SetExtraLockRequest.fromJson(json('{"password": "correct horse battery staple"}')))).value.toJson(),
  ));
  testWidgets('removeExtraLock', (_) => check(
    'POST', '/backups/extra-lock/remove', '{}', null, 200, '{"made": true, "backup": {"backupId": "01J8XK9Q2M4N6P8R0S2T4V6W8X", "createdAt": "2026-12-20T04:11:00Z", "appVersion": "1.3.0", "hasExtraLock": false, "isRestorable": true}}',
    (api) async => (await api.removeExtraLock()).value.toJson(),
  ));
  testWidgets('checkExtraLock', (_) => check(
    'POST', '/backups/extra-lock/check', '{}', '{"password": "correct horse battery staple"}', 200, '{"isCorrect": true}',
    (api) async => (await api.checkExtraLock(body: CheckExtraLockRequest.fromJson(json('{"password": "correct horse battery staple"}')))).value.toJson(),
  ));
  testWidgets('sendFeedback', (_) => check(
    'POST', '/feedback', '{}', '{"message": "sample", "route": "email"}', 202, null,
    (api) async => api.sendFeedback(body: SendFeedbackRequest.fromJson(json('{"message": "sample", "route": "email"}'))).then((_) => null),
  ));
  testWidgets('retryFeedback', (_) => check(
    'POST', '/feedback/retry', '{}', null, 204, null,
    (api) async => api.retryFeedback().then((_) => null),
  ));
  testWidgets('getHealth', (_) => check(
    'GET', '/health', '{}', null, 200, '{"status": "ok", "version": "0.3.2"}',
    (api) async => (await api.getHealth()).value.toJson(),
  ));
}
