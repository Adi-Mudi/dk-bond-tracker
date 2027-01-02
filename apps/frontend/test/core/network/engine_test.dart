import 'dart:async';
import 'dart:io';

import 'package:app/core/network/engine.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import 'identity_help.dart';
import 'web_double.dart';

void main() {
  late Directory dir;
  setUp(() => dir = Directory.systemTemp.createTempSync('engine'));
  tearDown(() => dir.deleteSync(recursive: true));

  File key() => File('${dir.path}/run/nonce');
  File door() => File('${dir.path}/run/port');
  Future<void> writeKey(String value, [String port = '40001']) async {
    key().createSync(recursive: true);
    key().writeAsStringSync(value);
    door().writeAsStringSync(port);
  }

  Engine engine(
    Future<void> Function(Map<String, String>) run,
    MockClientHandler answer, {
    Future<List<int>> Function(Directory)? newLock,
    Duration limit = const Duration(milliseconds: 200),
  }) => Engine(
    dataDir: dir,
    run: run,
    newLock: newLock ?? emptyIdentity,
    trust: (_) {},
    client: MockClient(answer),
    poll: const Duration(milliseconds: 5),
    limit: limit,
  );

  test(
    'uses the new key once, deletes the file and waits until ready',
    () async {
      await writeKey('old');
      final keys = <String?>[];
      Map<String, String>? env;
      final e = engine(
        (v) async {
          env = v;
          expect(
            (key().existsSync(), door().existsSync()),
            (false, false),
            reason: 'the old key and the old port are removed first',
          );
          // As on the phone: run returns at once, the engine is ready later.
          Timer(const Duration(milliseconds: 30), () => writeKey('new'));
        },
        (r) async {
          keys.add(r.headers['X-DKBT-Nonce']);
          return keys.length < 3
              ? http.Response('', 500)
              : http.Response('{"status":"ok","version":"1.2.3"}', 200);
        },
        limit: const Duration(seconds: 10), // a busy computer is slow
      );
      expect(await e.start(release: true), '1.2.3');
      expect(keys, ['new', 'new', 'new']);
      expect(key().existsSync(), isFalse);
      expect(env, {'DKBT_DATA_DIR': dir.path, 'DKBT_BUILD': 'release'});
    },
  );

  test(
    'FEAT118 XC6 TC28 the certificate is new before each start of the engine',
    () async {
      final order = <String>[];
      final folders = <String>{}; // each start has a folder of its own
      final e = engine(
        (_) async {
          order.add('engine');
          File('${dir.path}/run/stopped').createSync(recursive: true);
        },
        (_) async => http.Response('', 500),
        newLock: (folder) {
          order.add('lock ${folders.add(folder.path)}');
          return emptyIdentity(folder);
        },
      );
      for (var turn = 0; turn < 2; turn++) {
        await expectLater(
          e.start(release: true),
          throwsA(isA<EngineNotReady>()),
        );
      }
      expect(order, ['lock true', 'engine', 'lock true', 'engine']);
    },
  );

  test('FEAT118 XC6 TC28 without a certificate no engine is asked, and it is '
      'tried again', () async {
    var asked = 0;
    var works = false;
    final e = engine(
      (_) async {
        // Worse than it can be: an engine with a port although it has no lock.
        await writeKey('new');
        if (!works) File('${dir.path}/run/stopped').createSync();
      },
      (_) async {
        asked++;
        return http.Response('{"status":"ok","version":"1.0.0"}', 200);
      },
      newLock: (folder) async {
        if (!works) throw PlatformException(code: 'identity');
        return emptyIdentity(folder);
      },
    );
    await expectLater(
      e.start(release: true),
      throwsA(
        isA<EngineNotReady>().having(
          (x) => x.reason,
          'reason',
          'no_certificate',
        ),
      ),
    );
    expect(asked, 0);
    expect(File('${dir.path}/run/space').existsSync(), isFalse);
    works = true;
    expect(await e.start(release: true), '1.0.0');
    expect(asked, 1);
  });

  test('FEAT118 XC6 TC48 a phone that is full before the certificate is '
      'written is told as full', () async {
    var asked = 0;
    Directory('${dir.path}/run').createSync();
    // Linux says of this file that there is no space left, as a full phone does.
    Link('${dir.path}/run/space').createSync('/dev/full');
    final e = engine((_) async {}, (_) async {
      asked++;
      return http.Response('', 500);
    }, newLock: (_) async => throw PlatformException(code: 'identity'));
    await expectLater(
      e.start(release: true),
      throwsA(
        isA<EngineNotReady>().having((x) => x.reason, 'reason', storageFull),
      ),
    );
    expect(asked, 0);
  });

  test('stops waiting when the engine cannot be started', () async {
    final e = engine(
      (_) async => throw Exception('stopped'),
      (_) async => http.Response('', 500),
    );
    await expectLater(e.start(release: false), throwsA(isA<EngineNotReady>()));
  });

  test('gives up after the limit', () async {
    final e = engine(
      (_) async {},
      (_) async => throw const SocketException('refused'),
    );
    await expectLater(e.start(release: false), throwsA(isA<EngineNotReady>()));
  });

  test(
    'FEAT118 XC9 TC52 a slow engine is waited for again, not started twice',
    () async {
      var runs = 0;
      var ready = false;
      final e = engine(
        (_) async => runs++,
        (_) async => ready
            ? http.Response('{"status":"ok","version":"1.0.0"}', 200)
            : http.Response('', 503),
      );
      await expectLater(e.start(release: true), throwsA(isA<EngineNotReady>()));
      await writeKey('late');
      ready = true;
      expect(await e.start(release: true), '1.0.0');
      expect(runs, 1);
    },
  );

  test('a stopped engine is noticed at once and started again', () async {
    var runs = 0;
    final marker = File('${dir.path}/run/stopped');
    final e = engine(
      (_) async {
        if (++runs == 1) {
          marker.createSync(recursive: true);
        } else {
          expect(marker.existsSync(), isFalse);
          await writeKey('new');
        }
      },
      (_) async => http.Response('{"status":"ok","version":"1.0.0"}', 200),
      limit: const Duration(seconds: 10),
    );
    final clock = Stopwatch()..start();
    await expectLater(e.start(release: true), throwsA(isA<EngineNotReady>()));
    expect(clock.elapsed, lessThan(const Duration(seconds: 5)));
    expect(await e.start(release: true), '1.0.0');
    expect(runs, 2);
  });

  test('an engine that started again by itself leaves a new key', () async {
    final e = engine(
      (_) => writeKey('first'),
      (_) async => http.Response('{"status":"ok","version":"1.0.0"}', 200),
    );
    await e.start(release: true);
    expect(e.door, (port: 40001, nonce: 'first'));
    await writeKey('second', '40002');
    expect(e.door, (port: 40002, nonce: 'second'));
    expect((key().existsSync(), door().existsSync()), (false, false));
    expect(e.door, (port: 40002, nonce: 'second'));
  });

  test('FEAT118 XC9 TC44 a new start forgets the old port and the old key, '
      'also when the new engine tells none', () async {
    final asked = <int>[];
    var runs = 0;
    final e = engine(
      (_) async {
        if (++runs == 1) await writeKey('first');
      },
      (r) async {
        asked.add(r.url.port);
        return http.Response('{"status":"ok","version":"1.0.0"}', 200);
      },
    );
    await e.start(release: true);
    expect(e.door, (port: 40001, nonce: 'first'));
    File('${dir.path}/run/stopped').createSync();
    await expectLater(
      e.start(release: true),
      throwsA(
        isA<EngineNotReady>().having((x) => x.reason, 'reason', 'no_answer'),
      ),
    );
    expect(asked, [40001]);
    expect((runs, e.door), (2, null));
  });

  for (final (name, text) in [
    ('missing', null),
    ('empty', ''),
    ('no number', 'port'),
    ('too low', '80'),
    ('too high', '65536'),
  ]) {
    test('FEAT118 XC9 TC47 the told port is $name: the app waits, asks nobody '
        'and reads no key', () async {
      var asked = 0;
      final e = engine(
        (_) async {
          key().createSync(recursive: true);
          key().writeAsStringSync('new');
          if (text != null) door().writeAsStringSync(text);
        },
        (_) async {
          asked++;
          return http.Response('{"status":"ok","version":"1.0.0"}', 200);
        },
      );
      await expectLater(
        e.start(release: true),
        throwsA(
          isA<EngineNotReady>().having((x) => x.reason, 'reason', 'no_answer'),
        ),
      );
      expect((asked, e.door, key().existsSync()), (0, null, true));
    });
  }

  test('FEAT118 XC9 TC47 a port without its key is not used', () async {
    final e = engine((_) async {
      door().createSync(recursive: true);
      door().writeAsStringSync('40001');
    }, (_) async => http.Response('{"status":"ok","version":"1.0.0"}', 200));
    await expectLater(e.start(release: true), throwsA(isA<EngineNotReady>()));
    expect((e.door, door().existsSync()), (null, true));
  });

  for (final (full, raises, want) in [
    (true, false, 'storage_full'),
    (true, true, 'storage_full'),
    (false, false, 'stopped'),
  ]) {
    test('FEAT237 AC-8 TC42 full storage: $full, raises: $raises', () async {
      var runs = 0;
      final e = engine((_) async {
        final again = ++runs > 1;
        expect(File('${dir.path}/run/storage_full').existsSync(), isFalse);
        for (final sign in [if (full && !again) 'storage_full', 'stopped']) {
          File('${dir.path}/run/$sign').createSync(recursive: true);
        }
        if (raises) throw StateError('engine did not start, code 3');
      }, (_) async => http.Response('', 500));
      Matcher because(Object reason) => throwsA(
        isA<EngineNotReady>().having((x) => x.reason, 'reason', reason),
      );
      await expectLater(e.start(release: true), because(want));
      await expectLater(e.start(release: true), because(isNot('storage_full')));
    });
  }
}
