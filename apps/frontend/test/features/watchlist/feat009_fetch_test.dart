// FEAT-009 ISIN lookup + Fetch — the screen half of the acceptance tests (docs/specs/FEAT-009.json §8).
//
// The engine half is apps/backend/tests/test_feat009_lookup.py.
@Tags(['feat009'])
library;

import 'dart:async';
import 'dart:convert';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/connection.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/data/repositories/bond_companies_repository.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/domain/entities/lock_setting.dart';
import 'package:app/features/settings/domain/repositories/app_lock_repository.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/company_bonds.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:app/core/utils/state.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import 'watchlist_fake.dart';
import '../../core/network/web_double.dart';

const found = 'INE002Z08143';
const unknown = 'INE000A00006';
const fieldMessage = 'The ISIN is not complete. Enter all 12 characters.';
const mistyped = 'The last number does not fit. Check the ISIN, or tap Fetch.';
const noInternet = 'No internet. Turn on Wi-Fi or mobile data.';
const noAnswer = 'Bond websites down. Tap Fetch again in 60 seconds.';
const appError = 'The app had a problem. Please try again.';
const foundLabel = 'Found';

const siteFacts = [
  'company',
  'rating',
  'agency',
  'issuerType',
  'couponPercent',
  'faceValue',
  'payoutCycle',
  'secured',
  'assetCover',
  'maturityDate',
  'creditDay',
  'listingStatus',
  'earlyEnd',
  'paidLast',
];

/// A bond of which nothing is known (contract payout-plan.json).
const noPlan = <String, Object?>{
  'maturityDate': null,
  'noEndDate': false,
  'ended': false,
  'monthsLeft': null,
  'daysLeft': null,
  'endsSoon': false,
  'paymentsLeft': null,
  'nextInterestDate': null,
  'nextInterestEstimated': null,
};

/// No day of NSE was read yet (contract liquidity.json).
const noLiquidity = <String, Object?>{
  'reading': false,
  'grade': null,
  'daysKnown': 0,
  'daysTraded': 0,
  'lastTradedOn': null,
  'lastPrice': null,
  'bondsTraded': 0,
  'valueTraded': {'amountMinor': 0, 'currency': 'INR'},
  'trades': 0,
  'bondsPerTradedDay': null,
  'latestDays': <Object?>[],
  'asOf': null,
};

/// The answer of `lookupIsin` for [isin] (contract lookup.json).
Map<String, Object?> answer(String isin, {bool known = true, Object? rating}) =>
    {
      'isin': isin,
      'state': known ? 'found' : 'notFound',
      'company': known ? 'WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED' : null,
      'rating': known ? rating : null,
      'agency': null,
      'agencyName': null,
      'issuerType': known ? 'ncd' : null,
      'couponPercent': known ? 9.5 : null,
      'faceValue': known ? {'amountMinor': 10000, 'currency': 'INR'} : null,
      'payoutCycle': null,
      'secured': null,
      'assetCover': null,
      'maturityDate': known ? '2028-09-30' : null,
      'noEndDate': false,
      'creditDay': null,
      'listingStatus': null,
      'unrated': null,
      'agencyRatings': <Object?>[],
      'agenciesDiffer': false,
      'ratingSignals': <Object?>[],
      'ratingHistory': <Object?>[],
      'negativeWatches': <Object?>[],
      'nextInterestDate': null,
      'nextInterestEstimated': null,
      'duplicateInWatchlist': known ? false : null,
      'existingBroker': null,
      'isinLocked': false,
      'identitySource': 'fetch',
      'staleData': false,
      'earlyEnd': null,
      'paidLast': null,
      'deepDiscount': false,
      'payoutPlan': noPlan,
      'liquidity': noLiquidity,
      'factSources': {for (final fact in siteFacts) fact: null},
      'factDays': {for (final fact in siteFacts) fact: null},
      'fetchedAt': known ? '2026-12-24T10:00:00Z' : null,
    };

http.Response ok(Map<String, Object?> body) => http.Response(
  jsonEncode(body),
  200,
  headers: {'content-type': 'application/json'},
);

http.Response problem(int status, String code, {String? detail, int? wait}) =>
    http.Response(
      jsonEncode({
        'code': code,
        'title': 't',
        'status': status,
        'detail': ?detail,
      }),
      status,
      headers: {
        'content-type': 'application/problem+json',
        if (wait != null) 'retry-after': '$wait',
      },
    );

/// A fake engine: [reply] answers each lookup; every request is kept in [seen].
class FakeEngine {
  FakeEngine(this.reply);

  Future<http.Response> Function(http.Request request) reply;
  final seen = <http.Request>[];
  List<String> nonces = ['first'];
  var nonceReads = 0;

  int get lookups => seen.where((r) => r.url.path == '/watch/lookup').length;

  EngineApi api() => EngineApi(
    ApiClient(
      nonce: () => nonces[(nonceReads++).clamp(0, nonces.length - 1)],
      pause: (_) async {},
      client: MockClient((request) {
        seen.add(request);
        return reply(request);
      }),
    ),
  );
}

/// The app lock is on. It asks no engine, so that a test counts only the questions of its page.
class LockIsOn extends Fake implements AppLockRepository {
  @override
  Future<LockSetting> read() async => const LockSetting(isOn: true);
}

/// Opens the app, the Watchlist page and its add form.
Future<void> openAddForm(
  WidgetTester tester,
  FakeEngine engine, {
  CompanyBonds? bonds = CompanyBonds.none,
  Future<bool> Function()? connected,
  TextScaler? letters,
  bool? still,
  VoidCallback? beforeAdd,
  DateTime Function()? now,
  FakeWatchlist? watchlist,
}) async {
  await tester.pumpWidget(
    StateScope(
      overrides: [
        apiProvider.overrideWithValue(engine.api()),
        watchlistRepositoryProvider.overrideWithValue(
          watchlist ?? FakeWatchlist(),
        ),
        appLockRepositoryProvider.overrideWithValue(LockIsOn()),
        connectedProvider.overrideWithValue(connected ?? () async => true),
        nowProvider.overrideWithValue(now ?? tester.binding.clock.now),
        if (bonds != null)
          companyBondsProvider.overrideWith((ref) async => bonds),
      ],
      child: Builder(
        builder: (context) => MediaQuery(
          data: MediaQuery.of(context)
              .copyWith(textScaler: letters, disableAnimations: still),
          child: DkBondAlertApp(
            startEngine: () async => '0.5.1',
            unlock: (_, {required tapped}) async => true,
          ),
        ),
      ),
    ),
  );
  await tester.pumpAndSettle();
  await tester.tap(find.text('Watchlist').last);
  await tester.pumpAndSettle();
  beforeAdd?.call();
  await tester.tap(find.byType(FloatingActionButton));
  await tester.pumpAndSettle();
}

Finder get isinField => find.bySemanticsLabel(RegExp('^ISIN'));
Finder get missingFact =>
    find.descendant(of: find.byType(BondFactsView), matching: find.text('—'));
Finder get isinInput => find.descendant(
  of: find.byWidgetPredicate(
    (part) => part is AppTextField && part.spokenName == 'ISIN',
  ),
  matching: find.byType(EditableText),
);
Finder get fetch => find.widgetWithText(FilledButton, 'Fetch');
Finder get clear => find.byTooltip('Clear ISIN');
Finder get retry => find.widgetWithText(FilledButton, 'Try again');
Finder get company =>
    find.text('WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED');

Future<void> fetchIsin(WidgetTester tester, String typed) async {
  await tester.enterText(isinField, typed);
  await tester.ensureVisible(fetch);
  await tester.pumpAndSettle();
  await tester.tap(fetch);
  await tester.pump();
}

void main() {
  late FakeEngine engine;

  setUp(() {
    engine = FakeEngine(
      (request) async => ok(
        answer(
          request.url.queryParameters['isin']!,
          known: request.url.queryParameters['isin'] == found,
        ),
      ),
    );
  });

  testWidgets('FEAT009 AC1 TC1 found shows the facts without a tag', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text(foundLabel), findsOneWidget);
    expect(find.text(found), findsOneWidget);
    expect(find.byIcon(Icons.lock), findsNothing);
    expect(
      find.text('WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED'),
      findsOneWidget,
    );
    expect(find.text('30 Sep 2028'), findsOneWidget);
    expect(find.text('₹\u00a0100'), findsOneWidget);
    expect(find.text('9.50'), findsOneWidget);
    expect(find.text('Choose'), findsNWidgets(3));
    expect(find.text('e.g. 31'), findsOne);
    expect(missingFact, findsNothing);
    expect(find.text('auto'), findsNothing);
  });

  testWidgets('FEAT009 AC1 TC2 spaces and small letters are cleaned', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, ' ine002z08143 ');
    await tester.pumpAndSettle();
    expect(engine.seen.single.url.queryParameters['isin'], found);
    expect(find.text(foundLabel), findsOneWidget);
  });

  testWidgets('FEAT009 AC1 TC3 a rating the source lacks is not known', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    final rating = find.ancestor(
      of: find.text('Rating'),
      matching: find.byType(FactBox),
    );
    expect(
      find.descendant(of: rating, matching: find.text('Not known')),
      findsOneWidget,
    );
  });

  testWidgets('FEAT009 AC2 TC4 not found leaves the facts empty', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, unknown);
    await tester.pumpAndSettle();
    expect(find.text('Not Found'), findsOneWidget);
    expect(find.text('30 Sep 2028'), findsNothing);
    expect(find.text('Not known'), findsNothing);
    await tester.enterText(isinField, 'INE601U07236');
    expect(find.text('INE601U07236'), findsOneWidget);
  });

  testWidgets('FEAT009 AC2 TC5 not found removes the earlier facts', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await fetchIsin(tester, unknown);
    await tester.pumpAndSettle();
    expect(
      find.text('WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED'),
      findsNothing,
    );
  });

  testWidgets('FEAT009 AC3 TC6 offline keeps the earlier facts', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    engine.reply = (_) async => problem(502, 'fetchFailed');
    await tester.tap(fetch);
    await tester.pumpAndSettle();
    expect(find.text('No answer'), findsOneWidget);
    expect(find.text(noAnswer), findsOneWidget);
    expect(retry, findsNothing);
    expect(
      find.text('WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED'),
      findsOneWidget,
    );
  });

  testWidgets('FEAT009 AC3 TC7 no answer within 30 s is offline', (
    tester,
  ) async {
    engine.reply = (_) => Completer<http.Response>().future;
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pump(const Duration(seconds: 30));
    await tester.pump();
    expect(find.text('No answer'), findsOneWidget);
  });

  testWidgets('FEAT009 AC3 TC8 a 500 shows the offline banner', (tester) async {
    engine.reply = (_) async => problem(500, 'internalError');
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text('App error'), findsOneWidget);
    expect(find.text(appError), findsOneWidget);
  });

  testWidgets('FEAT009 AC4 TC9 retry sends one lookup and finds the bond', (
    tester,
  ) async {
    engine.reply = (_) async => problem(500, 'internalError');
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    engine.reply = (_) async => ok(answer(found));
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(engine.lookups, 2);
    expect(find.text(foundLabel), findsOneWidget);
  });

  testWidgets('FEAT009 AC4 TC10 a double tap on Retry sends one lookup', (
    tester,
  ) async {
    engine.reply = (_) async => problem(500, 'internalError');
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    engine.reply = (_) =>
        Future.delayed(const Duration(seconds: 2), () => ok(answer(found)));
    final place = tester.getCenter(retry);
    await tester.tapAt(place);
    await tester.tapAt(place);
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tapAt(place);
    await tester.pump(const Duration(seconds: 3));
    expect(engine.lookups, 2);
  });

  for (final (tc, typed, message) in [
    ('TC11 11 characters', 'INE601U0723', fieldMessage),
    (
      'TC12 13 characters',
      'INE601U072361',
      'Too long. An ISIN has 12 characters. Delete the extra ones.',
    ),
    ('TC13 empty', '', fieldMessage),
    ('TC14 a letter last', 'INE601U0723A', 'Character 12 must be a number.'),
    ('edge9 an emoji', 'INE601U0723😀', 'Character 12 must be a number.'),
  ]) {
    testWidgets('FEAT009 AC5 $tc sends no lookup', (tester) async {
      await openAddForm(tester, engine);
      await fetchIsin(tester, typed);
      await tester.pumpAndSettle();
      expect(find.text(message), findsOneWidget);
      expect(engine.lookups, 0);
    });
  }

  testWidgets('FEAT009 AC5 TC123 the cursor goes to an ISIN not complete', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    final field = tester.widget<EditableText>(isinInput);
    expect(field.focusNode.hasFocus, isFalse);
    await tester.tap(fetch);
    await tester.pump();
    expect(field.focusNode.hasFocus, isTrue);
    expect(find.text(fieldMessage), findsOneWidget);
    expect(engine.lookups, 0);
  });

  testWidgets('FEAT009 AC6 TC15 one lookup at a time', (tester) async {
    engine.reply = (_) =>
        Future.delayed(const Duration(seconds: 2), () => ok(answer(found)));
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.text('Checking'), findsOneWidget);
    await tester.tap(fetch, warnIfMissed: false);
    await tester.pump(const Duration(seconds: 1));
    expect(find.text('Checking'), findsOneWidget);
    await tester.pump(const Duration(seconds: 2));
    expect(engine.lookups, 1);
    expect(find.text(foundLabel), findsOneWidget);
  });

  testWidgets('FEAT009 AC6 TC16 a finished lookup does not block the next', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await fetchIsin(tester, unknown);
    await tester.pumpAndSettle();
    expect(engine.lookups, 2);
  });

  for (final (tc, at, sent) in [
    ('TC17 at 10 s', 10, false),
    ('TC18 at 46 s', 46, true),
    ('TC19 at 44 s', 44, false),
  ]) {
    testWidgets('FEAT009 AC7 $tc', (tester) async {
      engine.reply = (_) async => problem(429, 'rateLimited', wait: 45);
      await openAddForm(tester, engine, still: true);
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      expect(
        find.text('A bond website asked us to wait. Try again in 45 seconds.'),
        findsOneWidget,
      );
      engine.reply = (_) async => ok(answer(found));
      await tester.pump(Duration(seconds: at));
      // FR-006: the message counts the seconds left (spec §9, 2026-12-23)
      if (!sent) {
        final left = 45 - at;
        expect(
          find.text(
            'A bond website asked us to wait. '
            'Try again in $left ${left == 1 ? 'second' : 'seconds'}.',
          ),
          findsOneWidget,
        );
      }
      await tester.tap(fetch, warnIfMissed: false);
      await tester.pumpAndSettle();
      expect(engine.lookups, sent ? 2 : 1);
    });
  }

  testWidgets('FEAT009 AC8 TC20 after a 401 the new key is read once', (
    tester,
  ) async {
    engine
      ..nonces = ['old', 'new']
      ..reply = (request) async => request.headers['X-DKBT-Nonce'] == 'new'
          ? ok(answer(found))
          : problem(401, 'authRequired');
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(engine.lookups, 2);
    expect(engine.seen.last.headers['X-DKBT-Nonce'], 'new');
    expect(find.text(foundLabel), findsOneWidget);
  });

  testWidgets('FEAT009 AC8 TC21 a second 401 is not sent a third time', (
    tester,
  ) async {
    engine.reply = (_) async => problem(401, 'authRequired');
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(engine.lookups, 2);
    expect(find.text('App error'), findsOneWidget);
    expect(find.text(appError), findsOneWidget);
  });

  testWidgets('FEAT009 XC4 TC25 the problem detail is never shown', (
    tester,
  ) async {
    engine.reply = (_) async => problem(
      502,
      'fetchFailed',
      detail: 'The provider did not answer in time.',
    );
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text(noAnswer), findsOneWidget);
    expect(find.textContaining('provider'), findsNothing);
  });

  testWidgets('FEAT009 XC7 TC36 Coupon stays read-only', (tester) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Coupon (%)'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Coupon (%)'));
    await tester.pump();
    expect(tester.testTextInput.isVisible, isFalse);
    expect(find.text('9.50'), findsOneWidget);
  });

  testWidgets(
    'FEAT009 XC8 TC35 a 400 from the engine shows the field message',
    (tester) async {
      engine.reply = (_) async => problem(400, 'validationError');
      await openAddForm(tester, engine);
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      expect(find.text(fieldMessage), findsOneWidget);
      expect(find.text('No answer'), findsNothing);
      expect(engine.lookups, 1);
    },
  );

  testWidgets('FEAT009 XC10 TC31 Fetch and Retry are at least 48 dp', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412 * 3, 915 * 3);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    engine.reply = (_) async => problem(500, 'internalError');
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    for (final button in [fetch, retry]) {
      final size = tester.getSize(button);
      expect(size.width >= 48 && size.height >= 48, isTrue);
    }
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'FEAT009 edge22 the typed ISIN stays when the app goes to the background',
    (tester) async {
      await openAddForm(tester, engine);
      await tester.enterText(isinField, found);
      for (final state in [
        AppLifecycleState.inactive,
        AppLifecycleState.hidden,
        AppLifecycleState.paused,
        AppLifecycleState.hidden,
        AppLifecycleState.inactive,
        AppLifecycleState.resumed,
      ]) {
        tester.binding.handleAppLifecycleStateChanged(state);
        await tester.pumpAndSettle();
      }
      expect(find.text(found), findsOneWidget);
    },
  );

  testWidgets('FEAT009 edge11 a 29 February maturity', (tester) async {
    engine.reply = (_) async =>
        ok({...answer(found), 'maturityDate': '2028-02-29'});
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text('29 Feb 2028'), findsOneWidget);
  });

  testWidgets('FEAT009 edge14 Fetch in each state', (tester) async {
    bool enabled() => tester.widget<FilledButton>(fetch).onPressed != null;
    final gate = Completer<http.Response>();
    engine.reply = (_) => gate.future;
    await openAddForm(tester, engine);
    expect(enabled(), isTrue); // before Fetch
    await fetchIsin(tester, found);
    expect(enabled(), isFalse); // Checking
    gate.complete(ok(answer(found)));
    await tester.pumpAndSettle();
    expect(enabled(), isTrue); // Found
    engine.reply = (_) async => ok(answer(unknown, known: false));
    await fetchIsin(tester, unknown);
    await tester.pumpAndSettle();
    expect(enabled(), isTrue); // Not Found
    engine.reply = (_) async => problem(502, 'fetchFailed');
    await tester.tap(fetch);
    await tester.pumpAndSettle();
    expect(
      (enabled(), find.text('Try again').evaluate().length),
      (false, 0),
    ); // No answer
    await tester.pump(const Duration(seconds: 60));
    expect(enabled(), isTrue); // the countdown is over
    engine.reply = (_) async => problem(500, 'internalError');
    await tester.tap(fetch);
    await tester.pumpAndSettle();
    expect(
      (enabled(), find.text('Try again').evaluate().length),
      (true, 1),
    ); // App error
    engine.reply = (_) async => problem(429, 'rateLimited', wait: 45);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(enabled(), isFalse); // wait time
    await tester.pump(const Duration(seconds: 46));
    expect(enabled(), isTrue);
  });

  testWidgets(
    'FEAT009 edge19 offline while Checking shows no duplicate banner',
    (tester) async {
      engine.reply = (_) => Future.delayed(
        const Duration(seconds: 1),
        () => problem(502, 'fetchFailed'),
      );
      var connected = true;
      await openAddForm(tester, engine, connected: () async => connected);
      await fetchIsin(tester, found);
      connected = false;
      await tester.pump(const Duration(seconds: 30));
      await tester.pumpAndSettle();
      expect(find.text('Offline'), findsOneWidget);
      expect(find.text(noInternet), findsOneWidget);
      expect(find.textContaining('already in watchlist'), findsNothing);
    },
  );

  testWidgets('FEAT009 edge22 rotation keeps the ISIN and the facts', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    tester.view.physicalSize = const Size(915 * 3, 412 * 3);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    await tester.pumpAndSettle();
    expect(company, findsOneWidget);
    expect(
      find.text('WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED'),
      findsOneWidget,
    );
  });

  testWidgets('FEAT009 the plus button opens the form; the typed ISIN stays', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, found);
    await tester.tap(find.text('LEDGER'));
    await tester.pumpAndSettle();
    expect(find.text('Quick ISIN Lookup'), findsNothing);
    await tester.tap(find.text('Dashboard'));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
    expect(find.text('Quick ISIN Lookup'), findsOneWidget);
    expect(find.text(found), findsOneWidget);
    expect(engine.lookups, 0);
  });

  testWidgets('FEAT009 edge8 leaving while Checking keeps the answer', (
    tester,
  ) async {
    engine.reply = (_) =>
        Future.delayed(const Duration(seconds: 2), () => ok(answer(found)));
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.tap(find.text('Dashboard'));
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Watchlist').last);
    await tester.pumpAndSettle();
    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
    expect(find.text(foundLabel), findsOneWidget);
    expect(engine.lookups, 1);
  });

  testWidgets('FEAT009 every fact has its words', (tester) async {
    engine.reply = (_) async => ok({
      ...answer(found, rating: 'AA+'),
      'agency': 'indiaRatings',
      'couponPercent': 9.125,
      'faceValue': {'amountMinor': 1234567850, 'currency': 'INR'},
      'payoutCycle': 'halfYearly',
      'secured': true,
      'creditDay': 15,
      'listingStatus': 'listed',
    });
    await openAddForm(tester, engine);
    await tester.tap(find.byTooltip('Show amounts'));
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    for (final words in [
      'AA+',
      'India Ratings',
      '9.125',
      '₹\u00a01,23,45,678.50',
      'Half-yearly',
      'NCD',
      'Listed',
      '15',
    ]) {
      expect(find.text(words), findsOneWidget, reason: words);
    }
    expect(find.text('Secured'), findsOneWidget);
    expect(find.text('auto'), findsNothing);
    expect(missingFact, findsNothing);
  });

  testWidgets(
    'FEAT246 AC1 TC41 a value the app does not know is an empty box',
    (tester) async {
      engine.reply = (_) async => ok({
        ...answer(found),
        'agency': 'newAgency',
        'issuerType': 'newType',
        'payoutCycle': 'weekly',
        'listingStatus': 'unknown',
      });
      await openAddForm(tester, engine);
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      expect(find.text('Choose'), findsNWidgets(4));
      expect(find.text('e.g. 31'), findsOne);
    },
  );

  testWidgets('FEAT009 AC7 a wait without a time is 60 seconds', (
    tester,
  ) async {
    engine.reply = (_) async => problem(429, 'rateLimited');
    await openAddForm(tester, engine, still: true);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.textContaining('Try again in 60 seconds.'), findsOneWidget);
    await tester.pump(const Duration(seconds: 59));
    expect(find.textContaining('Try again in 1 second.'), findsOneWidget);
    await tester.pump(const Duration(seconds: 1));
    expect(find.textContaining('Try again'), findsNothing);
  });

  testWidgets('FEAT009 XC9 names, order and state for TalkBack', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    final order = tester.semantics
        .simulatedAccessibilityTraversal(
          startNode: find.semantics.byLabel('ISIN'),
        )
        .map(
          (node) => node.label.isEmpty
              ? node.tooltip
              : node.label.replaceAll('\n', ' '),
        )
        .toList();
    expect(order.first, 'ISIN');
    expect(order[1], 'Clear ISIN');
    expect(order[2], 'Fetch');
    expect(order[3], foundLabel);
    expect(order[4], 'A. IDENTITY');
    expect(
      order,
      contains('Company Name WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED'),
    );
    expect(order, contains('Face Value (₹) ₹\u00a0100'));
    expect(order, contains('Rating Not known'));
    expect(
      tester.getSemantics(find.text(foundLabel)),
      isSemantics(isLiveRegion: true),
    );
    handle.dispose();
  });

  testWidgets('FEAT009 XC11 keyboard, and a still mark without motion', (
    tester,
  ) async {
    tester.platformDispatcher.accessibilityFeaturesTestValue =
        const FakeAccessibilityFeatures(disableAnimations: true);
    addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
    engine.reply = (_) =>
        Future.delayed(const Duration(seconds: 2), () => ok(answer(found)));
    await openAddForm(tester, engine);
    await tester.enterText(isinField, found);
    await tester.pump();
    for (var key = 0; key < 2; key++) {
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pump();
    }
    await tester.sendKeyEvent(LogicalKeyboardKey.enter);
    await tester.pump();
    expect(engine.lookups, 1);
    expect(find.byIcon(Icons.hourglass_empty), findsOneWidget);
    expect(find.byType(CircularProgressIndicator), findsNothing);
    await tester.pump(const Duration(seconds: 3));
  });

  testWidgets('FEAT009 the form fits a small phone with double text size', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 568);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(company, findsOneWidget);
  });

  testWidgets('FEAT009 field and message stay above the keyboard', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await openAddForm(tester, engine);
    await tester.showKeyboard(isinField);
    tester.view.viewInsets = const FakeViewPadding(bottom: 260);
    await tester.pumpAndSettle();
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();
    expect(find.text(fieldMessage), findsOneWidget);
    expect(tester.getBottomLeft(find.text(fieldMessage)).dy, lessThan(380));
    expect(engine.lookups, 0);
  });

  testWidgets(
    'FEAT009 XC17 TC45 small letters turn into capitals while typing',
    (tester) async {
      await openAddForm(tester, engine);
      await tester.showKeyboard(isinField);
      tester.testTextInput.updateEditingValue(
        const TextEditingValue(
          text: 'ine0z',
          selection: TextSelection.collapsed(offset: 4),
        ),
      );
      await tester.pump();
      final field = tester.widget<EditableText>(isinInput);
      expect(field.controller.text, 'INE0Z');
      expect(field.controller.selection.baseOffset, 4);
      expect(engine.lookups, 0);
    },
  );

  testWidgets('FEAT009 the search key while Checking changes nothing', (
    tester,
  ) async {
    engine.reply = (_) =>
        Future.delayed(const Duration(seconds: 2), () => ok(answer(found)));
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.enterText(isinField, ' $unknown ');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pump();
    expect(find.text(' $unknown '), findsOneWidget);
    expect(engine.lookups, 1);
    await tester.pump(const Duration(seconds: 3));
  });

  testWidgets(
    'FEAT009 XC11 Tab goes from the ISIN to the cross, Fetch and Try again',
    (tester) async {
      engine.reply = (_) async => problem(500, 'internalError');
      await openAddForm(tester, engine);
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      await tester.showKeyboard(isinField);
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pump();
      bool focused(Finder button) => Focus.of(
        tester.element(
          find.descendant(of: button, matching: find.byType(Text)),
        ),
      ).hasPrimaryFocus;
      expect(focused(fetch), isFalse);
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pump();
      expect(focused(fetch), isTrue);
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pump();
      expect(focused(retry), isTrue);
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pumpAndSettle();
      expect(engine.lookups, 2);
    },
  );

  testWidgets('FEAT009 XC16 TC41 the cross empties the ISIN and the facts', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    expect(clear, findsNothing);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await tester.tap(clear);
    await tester.pumpAndSettle();
    final field = tester.widget<EditableText>(isinInput);
    expect(field.controller.text, isEmpty);
    expect(field.focusNode.hasFocus, isTrue);
    expect(clear, findsNothing);
    expect(company, findsNothing);
    expect(find.text(foundLabel), findsNothing);
    expect(find.text('₹\u00a0100'), findsNothing);
    expect(engine.lookups, 1);
    await fetchIsin(tester, unknown);
    await tester.pumpAndSettle();
    expect(find.text('Not Found'), findsOneWidget);
    expect(engine.lookups, 2);
  });

  testWidgets('FEAT009 XC16 TC42 the cross removes the wrong-ISIN message', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE002Z08144');
    await tester.pump();
    expect(find.text(mistyped), findsOneWidget);
    await tester.tap(clear);
    await tester.pump();
    expect(find.text(mistyped), findsNothing);
    expect(find.byType(OutlinedButton), findsNothing);
    expect(engine.lookups, 0);
  });

  testWidgets('FEAT009 XC16 TC43 no cross while a lookup runs', (tester) async {
    engine.reply = (_) =>
        Future.delayed(const Duration(seconds: 2), () => ok(answer(found)));
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    expect(clear, findsNothing);
    await tester.pump(const Duration(seconds: 3));
    expect(clear, findsOneWidget);
  });

  testWidgets('FEAT009 XC16 TC44 the cross does not end a wait', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    engine.reply = (_) async => problem(429, 'rateLimited', wait: 5);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await tester.tap(clear);
    await tester.pump();
    expect(company, findsNothing);
    expect(find.textContaining('Try again in 5 seconds.'), findsOneWidget);
    expect(tester.widget<FilledButton>(fetch).onPressed, isNull);
    await tester.pump(const Duration(seconds: 2));
    expect(find.textContaining('Try again in 3 seconds.'), findsOneWidget);
    expect(company, findsNothing);
    await tester.pump(const Duration(seconds: 4));
    expect(tester.widget<FilledButton>(fetch).onPressed, isNotNull);
  });

  testWidgets('FEAT009 XC2 TC23 the eye never hides the public bond facts', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.byTooltip('Show amounts'), findsOneWidget);
    expect(find.text('₹\u00a0100'), findsOneWidget);
    expect(find.text('9.50'), findsOneWidget);
    await tester.tap(find.byTooltip('Show amounts'));
    await tester.pumpAndSettle();
    expect(find.text('₹\u00a0100'), findsOneWidget);
    await tester.tap(find.byTooltip('Hide amounts'));
    await tester.pumpAndSettle();
    expect(find.text('₹\u00a0100'), findsOneWidget);
    expect(find.text('9.50'), findsOneWidget);
  });

  testWidgets('FEAT009 XC18 TC48 a look-alike is shown, named and used', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE015X07125');
    await tester.pumpAndSettle();
    expect(engine.lookups, 0);
    expect(find.text(mistyped), findsOneWidget);
    expect(find.text('INE0I5X07125'), findsOneWidget);
    expect(find.text('Character 5: letter I, not number 1'), findsOneWidget);
    expect(find.byType(OutlinedButton), findsOneWidget);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await tester.tap(find.text('INE0I5X07125'));
    await tester.pumpAndSettle();
    expect(engine.seen.single.url.queryParameters['isin'], 'INE0I5X07125');
    final field = tester.widget<EditableText>(isinInput);
    expect(field.controller.text, 'INE0I5X07125');
    expect(find.byType(OutlinedButton), findsNothing);
  });

  testWidgets('FEAT009 XC18 TC49 no look-alike leaves only the message', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE934X79373');
    await tester.pumpAndSettle();
    expect(find.text(mistyped), findsOneWidget);
    expect(find.byIcon(Icons.error_outline), findsOneWidget);
    expect(find.textContaining('not in our list'), findsNothing);
    expect(find.byType(OutlinedButton), findsNothing);
    expect(engine.lookups, 0);
  });

  testWidgets('FEAT009 XC34 TC121 a doubtful ISIN is fetched and found', (
    tester,
  ) async {
    engine.reply = (_) async => ok(answer('INE015X07125'));
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE015X07125');
    await tester.pump();
    expect(find.text('12 of 12 · check'), findsOneWidget);
    await fetchIsin(tester, 'INE015X07125');
    await tester.pumpAndSettle();
    expect(engine.seen.single.url.queryParameters['isin'], 'INE015X07125');
    expect(find.text(foundLabel), findsOneWidget);
    expect(find.text(mistyped), findsNothing);
    expect(find.byType(OutlinedButton), findsNothing);
    expect(find.text('12 of 12'), findsOneWidget);
    await tester.enterText(isinField, 'INE015X07127');
    await tester.pump();
    expect(find.text(mistyped), findsOneWidget);
  });

  testWidgets('FEAT009 XC34 TC122 a doubtful ISIN no website knows', (
    tester,
  ) async {
    engine.reply = (_) async => ok(answer('INE015X07125', known: false));
    await openAddForm(tester, engine);
    await fetchIsin(tester, 'INE015X07125');
    await tester.pumpAndSettle();
    expect(engine.lookups, 1);
    expect(find.text('Not Found'), findsOneWidget);
    expect(find.text(mistyped), findsNothing);
    expect(find.text('INE0I5X07125'), findsOneWidget);
  });

  testWidgets('FEAT009 XC18 TC50 typing on removes the look-alikes', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, 'INE015X07125');
    await tester.enterText(isinField, 'INE015X0712');
    await tester.pump();
    expect(find.text(mistyped), findsNothing);
    expect(find.byType(OutlinedButton), findsNothing);
  });

  testWidgets('FEAT009 XC18 TC51 Not Found shows the look-alikes too', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, 'INE0O2Z08143');
    await tester.pumpAndSettle();
    expect(find.text('Not Found'), findsOneWidget);
    expect(find.text(found), findsOneWidget);
    await tester.enterText(isinField, 'INE');
    await tester.pump();
    expect(find.text('Not Found'), findsNothing);
    expect(find.byType(OutlinedButton), findsNothing);
  });

  testWidgets('FEAT009 XC18 TC52 look-alikes at 200 % on 320 dp', (
    tester,
  ) async {
    tester.view
      ..physicalSize = const Size(320, 640)
      ..devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    await openAddForm(tester, engine);
    await fetchIsin(tester, 'INE015X07125');
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(find.text('INE0I5X07125'), findsOneWidget);
  });

  for (final (typed, message) in [
    ('A', 'Indian ISINs start with IN. Change character 1 to I.'),
    ('IM', 'Indian ISINs start with IN. Change character 2 to N.'),
    ('US0378331005', 'Indian ISINs start with IN. Change character 1 to I.'),
    ('INX', 'Character 3 is wrong. Use E (company) or a number (government).'),
    ('INEO', 'After INE comes a number. Change character 4.'),
    ('INE0😀', 'Character 5 must be a letter or a number.'),
  ]) {
    testWidgets('FEAT009 XC19 TC55 $typed is marked while typing', (
      tester,
    ) async {
      await openAddForm(tester, engine);
      await tester.enterText(isinField, typed);
      await tester.pump();
      expect(find.text(message), findsOneWidget);
      await expectLater(tester, meetsGuideline(textContrastGuideline));
      await tester.tap(fetch);
      await tester.pumpAndSettle();
      expect(engine.lookups, 0);
      await tester.enterText(isinField, 'IN');
      await tester.pump();
      expect(find.text(message), findsNothing);
    });
  }

  testWidgets('FEAT009 XC19 TC56 only the wrong character is marked', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INX0');
    await tester.pump();
    final field = tester.state<EditableTextState>(isinInput);
    final marked = <String>[];
    field.buildTextSpan().visitChildren((span) {
      if (span.style?.backgroundColor != null) marked.add(span.toPlainText());
      return true;
    });
    expect(marked, ['X']);
  });

  testWidgets('FEAT009 XC19 TC57 the counter, and no error on the way', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    expect(find.textContaining(' of 12'), findsNothing);
    for (var length = 1; length < 12; length++) {
      await tester.enterText(isinField, found.substring(0, length));
      await tester.pump();
      expect(find.text('$length of 12'), findsOneWidget);
      expect(find.byIcon(Icons.check_circle), findsNothing);
      expect(find.textContaining('must be'), findsNothing);
      expect(find.text(mistyped), findsNothing);
    }
    await tester.enterText(isinField, found);
    await tester.pump();
    expect(find.text('12 of 12'), findsOneWidget);
    expect(find.byIcon(Icons.check_circle), findsOneWidget);
    expect(engine.lookups, 0);
  });

  testWidgets('FEAT009 XC19 TC58 the 12th character is checked by itself', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE015X07125');
    await tester.pump();
    expect(find.text(mistyped), findsOneWidget);
    expect(find.text('INE0I5X07125'), findsOneWidget);
    expect(find.byIcon(Icons.check_circle), findsNothing);
    expect(engine.lookups, 0);
  });

  testWidgets('FEAT009 XC20 TC60 an answer for an ISIN that was changed', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    engine.reply = (_) =>
        Future.delayed(const Duration(seconds: 2), () => ok(answer(found)));
    await fetchIsin(tester, found);
    expect(company, findsOneWidget);
    await tester.enterText(isinField, 'INE015X07125');
    await tester.pump();
    expect(company, findsNothing);
    await tester.pump(const Duration(seconds: 3));
    expect(find.text(foundLabel), findsNothing);
    expect(company, findsNothing);
    expect(find.text(mistyped), findsOneWidget);
    engine.reply = (_) => Future.delayed(
      const Duration(seconds: 2),
      () => ok(answer(unknown, known: false)),
    );
    await fetchIsin(tester, unknown);
    await tester.enterText(isinField, 'INE0');
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('Not Found'), findsNothing);
  });

  testWidgets('FEAT009 XC20 TC143 an answer for another ISIN is refused', (
    tester,
  ) async {
    engine.reply = (_) async => ok(answer(unknown));
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text(foundLabel), findsNothing);
    expect(find.text('30 Sep 2028'), findsNothing);
    expect(find.text('The app had a problem. Please try again.'), findsOne);
  });

  testWidgets('FEAT009 XC20 TC61 the state goes when the ISIN is changed', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text(foundLabel), findsOneWidget);
    await tester.enterText(isinField, 'INE0');
    await tester.pump();
    expect(find.text(foundLabel), findsNothing);
    expect(company, findsNothing);
    expect(find.text('30 Sep 2028'), findsNothing);
  });

  testWidgets('FEAT009 XC20 TC142 a look-alike in a wait drops the old facts', (
    tester,
  ) async {
    const doubtful = 'INE015X07125';
    engine.reply = (_) async => ok(answer(doubtful));
    await openAddForm(tester, engine);
    await fetchIsin(tester, doubtful);
    await tester.pumpAndSettle();
    expect(company, findsOneWidget);
    engine.reply = (_) async => problem(429, 'rateLimited', wait: 5);
    await fetchIsin(tester, doubtful);
    await tester.pump();
    expect(company, findsOneWidget);
    await tester.ensureVisible(find.text('INE0I5X07125'));
    await tester.tap(find.text('INE0I5X07125'));
    await tester.pump();
    expect(company, findsNothing);
    expect(find.textContaining('Try again in'), findsOneWidget);
    await tester.pump(const Duration(seconds: 6));
    expect(company, findsNothing);
  });

  testWidgets('FEAT009 XC18 TC62 a look-alike during a wait', (tester) async {
    engine.reply = (_) async => problem(429, 'rateLimited', wait: 5);
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.enterText(isinField, 'INE015X07125');
    await tester.pump();
    await tester.tap(find.text('INE0I5X07125'));
    await tester.pump();
    final field = tester.widget<EditableText>(isinInput);
    expect(field.controller.text, 'INE0I5X07125');
    expect(find.textContaining('Try again in'), findsOneWidget);
    expect(engine.lookups, 1);
    await tester.pump(const Duration(seconds: 6));
    expect(tester.widget<FilledButton>(fetch).onPressed, isNotNull);
  });

  testWidgets('FEAT009 XC19 TC63 an emoji of several parts is marked whole', (
    tester,
  ) async {
    const family = '\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}';
    await openAddForm(tester, engine);
    await tester.enterText(isinField, 'INE0$family');
    await tester.pump();
    final field = tester.state<EditableTextState>(isinInput);
    final marked = <String>[];
    field.buildTextSpan().visitChildren((span) {
      if (span.style?.backgroundColor != null) marked.add(span.toPlainText());
      return true;
    });
    expect(marked, [family]);
  });
}
