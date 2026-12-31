import 'dart:convert';

import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/risk_wait.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';
import 'package:app/core/utils/state.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import 'feat009_fetch_test.dart' show FakeEngine, answer, found, noPlan;

const care = Agency('care');

Map<String, Object?> bond([Map<String, Object?> more = const {}]) => {
  'id': 'b1',
  'isin': found,
  'company': 'Example Finance Limited',
  'companyKey': 'finance',
  'name': 'Example Finance Limited',
  'watchState': 'watching',
  'status': 'On-going',
  'listingStatus': 'listed',
  'createdAt': '2026-12-27T05:00:00Z',
  'updatedAt': '2026-12-27T05:00:00Z',
  'noEndDate': false,
  'missing': <Object?>[],
  'payoutPlan': noPlan,
  'liquidityGrade': null,
  'hasNewDetails': false,
  ...more,
};

const Map<String, Object?> unchanged = {
  'company': null,
  'rating': null,
  'couponPercent': null,
  'faceValue': null,
  'payoutCycle': null,
  'issuerType': null,
  'listingStatus': null,
  'maturityDate': null,
  'noEndDate': false,
  'creditDay': null,
  'secured': null,
  'coverPercent': null,
};

Map<String, Object?> refused(
  String reason, [
  Map<String, Object?> more = const {},
]) => {
  'code': 'conflict',
  'title': 'Conflict',
  'status': 409,
  'refusal': {'reason': reason, 'missing': <Object?>[], ...more},
};

http.Response reply(
  Object? body, {
  int status = 200,
  Map<String, String> headers = const {},
}) => http.Response(
  body == null ? '' : jsonEncode(body),
  status,
  headers: {
    'content-type': status < 400
        ? 'application/json'
        : 'application/problem+json',
    ...headers,
  },
);

void main() {
  late FakeEngine engine;
  WatchlistStore store(Future<http.Response> Function(http.Request) answers) {
    engine = FakeEngine(answers);
    return WatchlistStore(engine.api(), pause: (_) async {});
  }

  Map<String, dynamic> sent() =>
      jsonDecode(engine.seen.last.body) as Map<String, dynamic>;

  Future<SaveOutcome> save(
    WatchlistStore store, {
    OwnValues own = OwnValues.none,
    OwnerInput input = const OwnerInput(),
    WaitGroup? confirmed,
    bool emptied = false,
  }) => store.save(
    isin: found,
    own: own,
    input: input,
    confirmed: confirmed,
    key: 'one-key-of-this-save',
    emptied: emptied,
  );

  test('FEAT021 AC1 TC37 Save sends only what the owner gave', () async {
    final list = store((_) async => reply(bond(), status: 201));
    expect(await save(list), isA<Saved>());
    expect(engine.seen.last.method, 'POST');
    expect(sent(), {'isin': found, 'watchState': 'watching'});
    await save(
      list,
      own: OwnValues.none.put(Fact.rating, (grade: 'AA', agency: care)).put(
        Fact.maturityDate,
        (day: null),
      ),
      input: const OwnerInput(
        expectedYield: 9.65,
        targetMinor: 20000000,
        quantity: 200,
        broker: 'Grip',
        note: 'news',
      ),
      confirmed: WaitGroup.high,
    );
    expect(sent()['confirmedRisk'], 'high');
    expect((sent()['amount'] as Map)['amountMinor'], 20000000);
    expect(sent()['qty'], 200);
    expect(sent()['sourceNote'], 'news');
    final own = sent()['ownValues'] as Map;
    expect(own['rating'], 'AA');
    expect(own['agency'], 'care');
    expect(own['noEndDate'], isTrue);
    await save(list, confirmed: WaitGroup.riskier);
    expect(sent()['confirmedRisk'], 'raised');
  });

  test('FEAT011 AC2 TC37 the last own value taken away is told', () async {
    final list = store((_) async => reply(bond(), status: 201));
    await save(list, emptied: true);
    final own = sent()['ownValues'] as Map;
    expect(own['couponPercent'], isNull);
    expect(own['company'], isNull);
    final typed = StateBox();
    addTearDown(typed.dispose);
    final edits = typed.read(ownValuesProvider.notifier);
    expect(typed.read(ownValuesProvider).emptied, isFalse);
    edits
      ..start(found, OwnValues.none.put(Fact.coupon, 9.6))
      ..put(Fact.coupon, null);
    expect(typed.read(ownValuesProvider).emptied, isTrue);
    edits
      ..open(Fact.coupon)
      ..leave();
    expect(typed.read(ownValuesProvider).emptied, isTrue);
    edits.put(Fact.coupon, 9.7);
    expect(typed.read(ownValuesProvider).emptied, isFalse);
  });

  test('FEAT011 AC7 TC32 every refusal of the engine', () async {
    var body = refused('alreadyWatched', {'isin': found, 'broker': 'Grip'});
    final list = store((_) async => reply(body, status: 409));
    final already = await save(list) as AlreadyWatched;
    expect((already.isin, already.broker), (found, 'Grip'));
    body = refused('companyWatched', {'isin': 'INE000X01234', 'company': 'X'});
    final company = await save(list) as CompanyWatched;
    expect((company.isin, company.company), ('INE000X01234', 'X'));
    body = refused('companyBought');
    expect(await save(list), isA<CompanyBought>());
    body = refused('inPortfolio');
    expect(await save(list), isA<InPortfolio>());
    body = refused('bondEnded', {'endedOn': '2024-03-14'});
    expect((await save(list) as BondEnded).day, DateTime(2024, 3, 14));
    body = refused('aReasonOfTomorrow');
    expect(await save(list), isA<SaveFailed>());
  });

  test('FEAT243 AC3 TC25 the engine asks for the confirmation', () async {
    var body = refused('riskNotConfirmed', {
      'risk': 'raised',
      'waitSeconds': 15,
      'rating': 'BBB',
      'agency': 'care',
      'unrated': false,
    });
    final list = store((_) async => reply(body, status: 409));
    expect((await save(list) as RiskNotConfirmed).rating, (
      group: WaitGroup.riskier,
      grade: 'BBB',
      agency: care,
      unrated: false,
      noEndDate: false,
    ));
    body = refused('riskNotConfirmed', {
      'risk': 'high',
      'waitSeconds': 30,
      'unrated': true,
    });
    final risky = (await save(list) as RiskNotConfirmed).rating;
    expect((risky.group, risky.unrated), (WaitGroup.high, true));
    body = refused('riskNotConfirmed', {
      'risk': 'high',
      'waitSeconds': 30,
      'rating': 'AAA',
      'agency': 'care',
      'unrated': false,
      'noEndDate': true,
    });
    final endless = (await save(list) as RiskNotConfirmed).rating;
    expect((endless.group, endless.noEndDate), (WaitGroup.high, true));
  });

  test('FEAT022 AC2 TC32 rows, counts and the next page', () async {
    final list = store(
      (_) async => reply({
        'items': [
          bond({'status': 'Danger', 'dangerReason': 'ratingLowered'}),
          bond({'status': 'Maturing', 'daysToMaturity': 62}),
          bond({'daysToMaturity': -1}),
          bond({'broker': ' '}),
        ],
        'nextCursor': 'more',
        'sort': 'expectedYield',
        'counts': {
          'all': 4,
          'danger': 1,
          'maturing': 1,
          'onGoing': 1,
          'matured': 1,
          'ratingLowered': 1,
          'newDetails': 3,
          'watching': 4,
          'holding': 0,
          'activeAccruing': 0,
          'maturingRedeemed': 0,
        },
      }),
    );
    final page = await list.bonds(after: 'here');
    expect(engine.seen.last.url.queryParameters, {
      'view': 'watching',
      'cursor': 'here',
      'limit': '100',
    });
    expect(
      [for (final row in page.rows) row.tier],
      [BondTier.danger, BondTier.maturing, BondTier.matured, BondTier.watching],
    );
    expect(page.rows.first.ratingLowered, isTrue);
    expect(page.rows.last.broker, isNull);
    expect((page.watching, page.lowered, page.next), (4, 1, 'more'));
    expect((page.fresh, page.rows.first.hasNews), (3, false));
    expect(page.groups, {for (final tier in BondTier.values) tier: 1});
    expect(page.sort, LedgerSort.expectedYield);
    for (final (group, status) in [
      (BondTier.danger, 'Danger'),
      (BondTier.maturing, 'Maturing'),
      (BondTier.watching, 'On-going'),
      (BondTier.matured, 'Matured'),
    ]) {
      await list.bonds(group: group, sort: LedgerSort.company);
      final asked = engine.seen.last.url.queryParameters;
      expect((asked['status'], asked['sort']), (status, 'company'));
    }
  });

  test('FEAT047 AC6 TC46 the old values and the open Details', () async {
    final list = store(
      (request) async => request.method == 'GET'
          ? reply({
              'bond': bond({'hasNewDetails': true}),
              'facts': answer(found),
              'brokers': <Object?>[],
              'before': {
                ...unchanged,
                'couponPercent': 9,
                'faceValue': {'amountMinor': 10000000, 'currency': 'INR'},
                'maturityDate': '2029-03-31',
                'coverPercent': 105.5,
              },
            })
          : http.Response('', 204),
    );
    final one = await list.bond('b1');
    expect(one.hasNews, isTrue);
    final before = one.before!;
    expect((before.couponPercent, before.faceValueMinor), (9, 10000000));
    expect(before.maturityDate, DateTime(2029, 3, 31));
    expect(before.assetCover!.percent, 105.5);
    expect((before.company, before.rating, before.secured), (null, null, null));
    await list.changesSeen('b1');
    final sent = engine.seen.last;
    expect((sent.method, sent.url.path), ('POST', '/watch/bonds/b1/seen'));
  });

  test('FEAT045 AC3 TC33 the chosen order is told to the engine', () async {
    final list = store((_) async => http.Response('', 204));
    for (final sort in LedgerSort.values) {
      await list.keepSort(sort);
      expect(engine.seen.last.url.path, endsWith('/watch/sort'));
      expect(sent(), {'sort': sort.name});
    }
  });

  test('FEAT035 AC3 TC4 Edit target sends the version and empties', () async {
    final list = store(
      (request) async => request.method == 'GET'
          ? reply(
              {
                'bond': bond({'broker': 'Grip', 'qty': 2}),
                'facts': answer(found),
                'brokers': <Object?>[],
                'before': unchanged,
              },
              headers: {'etag': '"v7"'},
            )
          : reply(bond()),
    );
    final one = await list.bond('b1');
    expect(one.version, '"v7"');
    expect((one.input.broker, one.input.quantity), ('Grip', 2));
    expect(one.site.couponPercent, 9.5);
    Future<SaveOutcome> change() => list.change(
      one,
      own: OwnValues.none,
      input: const OwnerInput(quantity: 3),
      key: 'one-key-of-this-save',
    );
    expect(await change(), isA<Saved>());
    final headers = {
      for (final MapEntry(:key, :value) in engine.seen.last.headers.entries)
        key.toLowerCase(): value,
    };
    expect(headers['if-match'], '"v7"');
    expect(sent()['qty'], 3);
    expect(sent(), containsPair('broker', null));
    for (final (status, code) in [(412, 'conflict'), (404, 'notFound')]) {
      engine.reply = (_) async => reply({
        'code': code,
        'title': code,
        'status': status,
      }, status: status);
      expect(await change(), isA<ChangedMeanwhile>(), reason: code);
    }
  });

  test(
    'FEAT036 AC5 TC36 Remove: gone already is fine, a fault is not',
    () async {
      final list = store((_) async => http.Response('', 204));
      expect(await list.remove('b1'), isTrue);
      expect(engine.seen.last.method, 'DELETE');
      engine.reply = (_) async =>
          reply({'code': 'notFound', 'title': 'x', 'status': 404}, status: 404);
      expect(await list.remove('b1'), isTrue);
      engine.reply = (_) async => reply(refused('inPortfolio'), status: 409);
      expect(await list.remove('b1'), isFalse);
    },
  );

  test('FEAT006 AC4 TC32 only rating alerts of a bond are shown', () async {
    Map<String, Object?> alert(String id, Map<String, Object?> more) => {
      'id': id,
      'createdAt': '2026-12-27T05:00:00Z',
      'severity': 'Danger',
      'message': 'x',
      'read': false,
      ...more,
    };
    final list = store(
      (_) async => reply({
        'items': [
          alert('a1', {
            'bondId': 'b1',
            'ratingChange': {
              'isin': found,
              'company': 'Example Finance Limited',
              'agency': 'care',
              'signal': 'lowered',
              'from': 'AA',
              'to': 'AA-',
              'on': '2026-10-09',
            },
          }),
          alert('a2', {'bondId': 'b1'}),
        ],
        'nextCursor': null,
        'counts': {'all': 2, 'danger': 2, 'mismatch': 0, 'payouts': 0},
      }),
    );
    final one = (await list.alerts()).single;
    expect(one.id, 'a1');
    expect(one.signal.kind, SignalKind.lowered);
    expect(one.signal.on, DateTime(2026, 10, 9));
  });

  test('FEAT047 AC1 TC34 Sync starts, is asked each second and ends', () async {
    Map<String, Object?> state(String name, {bool success = false}) => {
      'state': name,
      'success': success,
      'lastFetched': success ? '2026-12-27T05:00:00Z' : null,
      'stale': false,
      'done': 0,
      'total': 2,
      'failed': 0,
      'waitSeconds': 0,
      'nseReading': false,
      'nseSilent': false,
      'latestTradingDay': null,
    };
    var asked = 0;
    final list = store((request) async {
      if (request.method == 'POST') return reply(state('syncing'), status: 202);
      asked++;
      return reply(
        asked < 3 ? state('syncing') : state('success', success: true),
      );
    });
    final done = await list.sync() as SyncDone;
    expect(done.at, DateTime.utc(2026, 12, 27, 5));
    expect(asked, 3);
    engine.reply = (_) async =>
        reply({...state('failure'), 'failure': 'noInternet'});
    expect((await list.sync() as SyncFailed).offline, isTrue);
    engine.reply = (_) async => reply(
      {'code': 'rateLimited', 'title': 'x', 'status': 429},
      status: 429,
      headers: {'retry-after': '42'},
    );
    expect((await list.sync() as SyncTooEarly).seconds, 42);
  });

  test('FEAT047 AC9 TC78 the silence of NSE and its day are read', () async {
    final list = store(
      (_) async => reply({
        'state': 'synced',
        'success': true,
        'stale': false,
        'done': 0,
        'total': 0,
        'failed': 0,
        'waitSeconds': 0,
        'nseReading': true,
        'nseSilent': true,
        'latestTradingDay': '2026-12-29',
      }),
    );
    final now = await list.nseDays();
    expect((now.reading, now.silent, now.latest?.day), (true, true, 29));
  });
}
