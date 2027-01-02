// The engine loads its parts while Android makes the certificate (FEAT-236
// XC-12, AF-09). What ADR-0068 promises stays: each start has its own new key
// and certificate, and the app asks nobody before it trusts this one alone.
import 'dart:async';
import 'dart:io';

import 'package:app/core/network/engine.dart';
import 'package:app/core/network/web_client.dart' as http;
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'identity_help.dart';
import 'web_double.dart';

void main() {
  late Directory dir;
  setUp(() => dir = Directory.systemTemp.createTempSync('together'));
  tearDown(() => dir.deleteSync(recursive: true));

  File file(String name) => File('${dir.path}/run/$name');
  void leave(String name, [String text = '']) => file(name)
    ..createSync(recursive: true)
    ..writeAsStringSync(text);
  void tell() {
    leave('nonce', 'key');
    leave('port', '40001');
  }

  Matcher because(String reason) =>
      throwsA(isA<EngineNotReady>().having((e) => e.reason, 'reason', reason));

  Engine engine({
    required Future<void> Function() run,
    Future<void> Function()? newLock,
    void Function(List<int>)? trust,
    Future<List<int>> Function(Directory)? make,
    bool Function()? answers,
    void Function()? asked,
    Duration limit = const Duration(seconds: 5),
  }) => Engine(
    dataDir: dir,
    run: (_) => run(),
    newLock:
        make ??
        (folder) async {
          await newLock!();
          return emptyIdentity(folder);
        },
    trust: trust ?? (_) {},
    client: MockClient((_) async {
      asked?.call();
      if (!(answers?.call() ?? true)) throw http.ClientException('not ours');
      return http.Response('{"status":"ok","version":"1.0.0"}', 200);
    }),
    poll: const Duration(milliseconds: 20),
    limit: limit,
  );

  test('FEAT236 XC12 TC77 the engine starts while its certificate is made, '
      'and is asked only when the app trusts it', () async {
    final order = <String>[];
    final made = Completer<void>();
    final e = engine(
      run: () async {
        order.add('engine');
        tell(); // earlier than it can be: even then nobody is asked
      },
      newLock: () async {
        order.add('certificate begins');
        await made.future;
        order.add('certificate is there');
      },
      asked: () => order.add('asked'),
    );
    final ready = e.start(release: true);
    await Future<void>.delayed(const Duration(milliseconds: 200));
    expect(order.toSet(), {'engine', 'certificate begins'});
    made.complete();
    expect(await ready, '1.0.0');
    expect(order.sublist(2), ['certificate is there', 'asked']);
  });

  test('FEAT236 XC12 TC78 each start has a new certificate, and a file of the '
      'start before is gone before the engine runs', () async {
    final seen = <bool>[];
    var locks = 0;
    final e = engine(
      run: () async {
        seen.add(
          file('identity').existsSync() || file('no_identity').existsSync(),
        );
        leave('stopped');
      },
      newLock: () async => locks++,
    );
    for (var turn = 1; turn <= 3; turn++) {
      leave('identity', 'of the start before');
      leave('no_identity');
      await expectLater(e.start(release: true), because('stopped'));
      expect(locks, turn);
    }
    expect(seen, [false, false, false]);
  });

  test('FEAT236 XC12 TC79 a fault while the certificate is made ends the '
      'engine and the start, and Try again makes a new one', () async {
    var runs = 0, locks = 0, asked = 0;
    var works = false;
    final e = engine(
      run: () async {
        runs++;
        if (works) return tell();
        // As the engine does it: it waits for its certificate or for this sign.
        Timer.periodic(const Duration(milliseconds: 5), (timer) {
          if (!file('no_identity').existsSync()) return;
          timer.cancel();
          leave('stopped');
        });
      },
      newLock: () async {
        locks++;
        if (!works) throw PlatformException(code: 'identity');
      },
      asked: () => asked++,
    );
    final clock = Stopwatch()..start();
    await expectLater(e.start(release: true), because('no_certificate'));
    expect(clock.elapsed, lessThan(const Duration(seconds: 4)));
    expect((runs, locks, asked), (1, 1, 0));
    works = true;
    expect(await e.start(release: true), '1.0.0');
    expect((runs, locks, asked), (2, 2, 1));
  });

  test('FEAT236 XC12 TC79 a certificate that comes after the engine has '
      'stopped belongs to no later start', () async {
    final made = Completer<void>();
    var over = false;
    final e = engine(
      run: () async => leave('stopped'),
      newLock: () => made.future,
    );
    final ends = expectLater(
      e.start(release: true).whenComplete(() => over = true),
      because('stopped'),
    );
    await Future<void>.delayed(const Duration(milliseconds: 200));
    expect(over, isFalse);
    made.complete();
    await ends;
  });

  test('FEAT236 XC12 TC87 an engine that did not start is forgotten', () async {
    var works = false;
    final e = engine(
      run: () async => works ? tell() : throw StateError('no engine'),
      newLock: () async {},
    );
    await expectLater(e.start(release: true), because('not_started'));
    works = true;
    expect(await e.start(release: true), '1.0.0');
  });

  test(
    'FEAT236 XC12 TC87 the trust of the start before does not count',
    () async {
      final made = Completer<void>();
      var starts = 0, asked = 0;
      final e = engine(
        run: () async {
          starts++;
          tell();
        },
        newLock: () async => starts < 2 && asked == 0 ? null : made.future,
        asked: () => asked++,
      );
      expect(await e.start(release: true), '1.0.0');
      expect(asked, 1);
      leave('stopped');
      final ready = e.start(release: true);
      await Future<void>.delayed(const Duration(milliseconds: 200));
      expect((starts, asked), (2, 1));
      made.complete();
      expect(await ready, '1.0.0');
    },
  );

  test('FEAT236 XC12 TC87 a missing certificate is not told of a later '
      'start', () async {
    var works = false;
    final e = engine(
      run: () async =>
          Timer(const Duration(milliseconds: 50), () => leave('stopped')),
      newLock: () async =>
          works ? null : throw PlatformException(code: 'identity'),
    );
    await expectLater(e.start(release: true), because('no_certificate'));
    works = true;
    await expectLater(e.start(release: true), because('stopped'));
  });
}
