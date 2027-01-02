import 'dart:async';
import 'dart:convert';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import 'web_double.dart';

void main() {
  late List<http.Request> seen;
  late List<Duration> pauses;

  /// An engine that gives these answers one after the other; null means it cannot be reached.
  EngineApi api(List<http.Response?> answers) {
    seen = [];
    pauses = [];
    return EngineApi(
      ApiClient(
        door: () => (port: 5000, nonce: 'key'),
        pause: (d) async => pauses.add(d),
        client: MockClient((request) async {
          seen.add(request);
          return answers[seen.length - 1] ?? (throw http.ClientException('no'));
        }),
      ),
    );
  }

  http.Response problem(
    int status,
    String code, [
    Map<String, String> headers = const {},
  ]) => http.Response(
    jsonEncode({'code': code, 'title': 't', 'status': status}),
    status,
    headers: headers,
  );

  final synced = http.Response(
    '{"state":"synced","success":true,"lastFetched":null,"stale":false,"error":null,'
    '"done":0,"total":0,"failed":0,"failure":null,"waitSeconds":0,'
    '"nseReading":false,"nseSilent":false,"latestTradingDay":null}',
    200,
    headers: {'etag': '"7"'},
  );

  Future<ApiFailure> failure(Future<Object?> call) async {
    try {
      await call;
    } on ApiFailure catch (e) {
      return e;
    }
    fail('no failure');
  }

  test('a repeat uses the same key and waits longer each time', () async {
    final done = http.Response('', 204);
    await api([null, null, done]).dismissAlert(alertId: 'a');
    final keys = seen.map((r) => r.headers['Idempotency-Key']).toSet();
    expect((seen.length, keys.length), (3, 1));
    expect(
      keys.single,
      matches(RegExp(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab]')),
    );
    expect(pauses.map((d) => d.inSeconds), [1, 2]);
  });

  test('two calls have two keys, and a given key is used', () async {
    final e = api([synced, synced, synced]);
    await e.triggerSync();
    await e.triggerSync();
    await e.triggerSync(idempotencyKey: 'mine');
    expect(seen.map((r) => r.headers['Idempotency-Key']).toSet().length, 3);
    expect(seen.last.headers['Idempotency-Key'], 'mine');
  });

  test('after three repeats the failure is given on', () async {
    final e = await failure(
      api([null, null, null, null]).dismissAlert(alertId: 'a'),
    );
    expect((e.problem, e.timedOut, seen.length), (null, false, 4));
  });

  test(
    'FEAT-009 TC-196: a call that asks a website is not repeated by the app',
    () async {
      for (final call in <Future<Object?> Function(EngineApi)>[
        (e) => e.triggerSync(),
        (e) => e.lookupIsin(isin: 'INE062A08413'),
        (e) => e.refreshWatchlist(),
      ]) {
        final e = await failure(call(api([null])));
        expect((e.problem, seen.length, pauses.length), (null, 1, 0));
        expect(seen.single.persistentConnection, isFalse);
      }
    },
  );

  test(
    'FEAT-009 TC-196: all tries together stay inside the time of the call',
    () async {
      await failure(api([null, null, null]).getSyncState());
      expect(seen.length, 3);
      final waited = pauses.fold(Duration.zero, (sum, one) => sum + one);
      expect(waited, lessThan(Wait.read.limit));
    },
  );

  testWidgets(
    'FEAT-009 TC-196: a repeat waits only for the time that is left',
    (tester) async {
      var calls = 0;
      final e = EngineApi(
        ApiClient(
          door: () => (port: 5000, nonce: 'key'),
          pause: (_) async {},
          client: MockClient((_) {
            calls++;
            return calls == 1
                ? Future.error(http.ClientException('no'))
                : Completer<http.Response>().future;
          }),
        ),
      );
      ApiFailure? got;
      unawaited(failure(e.getSyncState()).then((f) => got = f));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 3500));
      expect(got, isNull);
      await tester.pump(const Duration(milliseconds: 600));
      expect((got?.timedOut, calls), (true, 2));
    },
  );

  test('an error of the request is never repeated', () async {
    for (final (status, code) in [
      (400, 'validationError'),
      (409, 'conflict'),
      (502, 'fetchFailed'),
    ]) {
      final e = await failure(api([problem(status, code)]).triggerSync());
      expect((e.code.wire, seen.length), (code, 1));
    }
    final e = await failure(
      api([
        problem(429, 'rateLimited', {'retry-after': '30'}),
      ]).triggerSync(),
    );
    expect(e.retryAfter, const Duration(seconds: 30));
    final unknown = await failure(api([problem(409, 'newCode')]).triggerSync());
    expect(unknown.code, ErrorCode.unrecognized);
  });

  test(
    'an answer that breaks the contract is a failure, not a crash',
    () async {
      for (final text in ['', 'no json', '{}', '[]']) {
        final e = await failure(api([http.Response(text, 200)]).getSyncState());
        expect(e.problem, isNull);
      }
      final e = await failure(api([http.Response('<html>', 404)]).getAbout());
      expect(e.toString(), 'ApiFailure(no answer, -)');
    },
  );

  test('a value of a newer contract does not break the app', () {
    expect(AlertSeverity.parse('newValue'), AlertSeverity.unrecognized);
    expect(BondStatus.parse(null), BondStatus.unrecognized);
    expect(BondStatus.parse('On-going'), BondStatus.onGoing);
  });

  testWidgets('each kind of call has its own time limit', (tester) async {
    for (final (seconds, call) in <(int, Future<Object?> Function(EngineApi))>[
      (5, (e) => e.getSyncState()),
      (10, (e) => e.dismissAlert(alertId: 'a')),
      (30, (e) => e.triggerSync()),
      (
        300,
        (e) =>
            e.createBackup(body: const CreateBackupRequest(automatic: false)),
      ),
      (
        300,
        (e) => e.restoreBackup(
          backupId: 'a',
          body: const RestoreBackupRequest(password: null),
        ),
      ),
      (
        300,
        (e) => e.setExtraLock(body: const SetExtraLockRequest(password: 'x')),
      ),
      (300, (e) => e.removeExtraLock()),
    ]) {
      var calls = 0;
      final e = EngineApi(
        ApiClient(
          door: () => (port: 5000, nonce: 'key'),
          client: MockClient((_) {
            calls++;
            return Completer<http.Response>().future;
          }),
        ),
      );
      ApiFailure? got;
      unawaited(failure(call(e)).then((f) => got = f));
      await tester.pump(Duration(seconds: seconds - 1));
      expect(got, isNull);
      await tester.pump(const Duration(seconds: 1));
      expect((got?.timedOut, calls), (true, 1));
    }
  });

  test('a partial change tells "empty it" from "keep it"', () {
    expect(const UpdateBondRequest(qty: Sent(null)).toJson(), {'qty': null});
    expect(const UpdateBondRequest(qty: Sent(3)).toJson(), {'qty': 3});
    expect(const UpdateBondRequest().toJson(), isEmpty);
  });

  test(
    'a call that failed for good is told once, without private text',
    () async {
      final told = <Object?>[];
      final failing = EngineApi(
        ApiClient(
          door: () => (port: 5000, nonce: 'key'),
          pause: (_) async {},
          client: MockClient((_) async => problem(404, 'notFound')),
          onFailure: (operation, status, failure, _) =>
              told.add((operation, status, failure.problem?.code.wire)),
        ),
      );
      await failure(failing.getBond(bondId: 'secret'));
      expect(told, [('getBond', 404, 'notFound')]);
    },
  );

  test('after a 401 the key is read again, once', () async {
    final keys = ['old', 'new', 'newer'].iterator;
    final sent = <String?>[];
    final e = await failure(
      EngineApi(
        ApiClient(
          door: () => (port: 5000, nonce: (keys..moveNext()).current),
          client: MockClient((request) async {
            sent.add(request.headers['X-DKBT-Nonce']);
            return problem(401, 'authRequired');
          }),
        ),
      ).triggerSync(),
    );
    expect((e.code, sent.join(',')), (ErrorCode.authRequired, 'old,new'));
  });

  test('a call waits until the engine is ready', () async {
    final started = Completer<void>();
    var calls = 0;
    final early = EngineApi(
      ApiClient(
        door: () => (port: 5000, nonce: 'key'),
        ready: () => started.future,
        client: MockClient((_) async {
          calls++;
          return synced;
        }),
      ),
    ).getSyncState();
    await Future<void>.delayed(Duration.zero);
    expect(calls, 0);
    started.complete();
    await early;
    expect(calls, 1);
  });

  test('without an engine a call fails and asks nothing', () async {
    var calls = 0;
    final e = await failure(
      EngineApi(
        ApiClient(
          door: () => (port: 5000, nonce: 'key'),
          ready: () async => throw Exception('no engine'),
          client: MockClient((_) async {
            calls++;
            return synced;
          }),
        ),
      ).getSyncState(),
    );
    expect((e.problem, calls), (null, 0));
  });

  test('FEAT118 XC9 TC47 without a port the call fails, it does not crash, '
      'and nobody is asked', () async {
    var calls = 0;
    final e = await failure(
      EngineApi(
        ApiClient(
          door: () => null,
          client: MockClient((_) async {
            calls++;
            return synced;
          }),
        ),
      ).getSyncState(),
    );
    expect((e.problem, calls), (null, 0));
  });

  test('FEAT118 XC9 TC45 every try asks for the port and the key again, after '
      'the engine is ready', () async {
    final order = <String>[];
    var port = 40000;
    await EngineApi(
      ApiClient(
        ready: () async => order.add('ready'),
        door: () => (port: ++port, nonce: 'key $port'),
        pause: (_) async {},
        client: MockClient((request) async {
          order.add('${request.url.port} ${request.headers['X-DKBT-Nonce']}');
          return order.length < 3 ? throw http.ClientException('no') : synced;
        }),
      ),
    ).getSyncState();
    expect(order, ['ready', '40001 key 40001', '40002 key 40002']);
  });

  test('an internal error is not asked again', () async {
    final failed = await failure(
      api([problem(500, 'internalError'), synced]).triggerSync(),
    );
    expect(failed.problem?.status, 500);
    expect(seen, hasLength(1));
  });
}
