// A start on a phone without space (FEAT-236 XC-12, issues 774 and 776): the app
// looks for space itself after each start that failed, and sees the end of its
// engine at run/running, which the app makes and the engine deletes.
import 'dart:async';
import 'dart:io';

import 'package:app/core/network/engine.dart';
import 'package:app/core/network/web_client.dart' as http;
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'identity_help.dart';
import 'small_phone.dart';
import 'web_double.dart';

const kb = 1024, mb = 1024 * 1024;

void main() {
  late Directory dir;
  late SmallPhone phone;
  setUp(() => dir = Directory.systemTemp.createTempSync('full-phone'));
  tearDown(() {
    IOOverrides.global = null;
    dir.deleteSync(recursive: true);
  });

  void onPhone(SmallPhone one) => IOOverrides.global = phone = one;
  File file(String name) => File('${dir.path}/run/$name');
  void ends() => file('running').deleteSync();
  void tell() {
    file('nonce').writeAsStringSync('key');
    file('port').writeAsStringSync('40001');
  }

  Matcher because(String reason) =>
      throwsA(isA<EngineNotReady>().having((e) => e.reason, 'reason', reason));

  Engine engine(
    Future<void> Function() run, {
    Future<void> Function()? newLock,
  }) => Engine(
    dataDir: dir,
    run: (_) => run(),
    newLock: (folder) async {
      await newLock?.call();
      return emptyIdentity(folder);
    },
    trust: (_) {},
    client: MockClient(
      (_) async => http.Response('{"status":"ok","version":"1.0.0"}', 200),
    ),
    poll: const Duration(milliseconds: 5),
    limit: const Duration(milliseconds: 200),
  );

  final engines = {
    'could not start': ('not_started', () => throw StateError('no engine')),
    'ended': ('stopped', ends),
    'still loads': ('no_answer', () {}),
  };
  for (final MapEntry(key: how, value: (word, act)) in engines.entries) {
    for (final certificate in ['before', 'after', 'never']) {
      for (final full in [true, false]) {
        test(
          'FEAT236 XC12 TC${full ? 103 : 104} the engine $how, its certificate '
          'comes $certificate, the phone is ${full ? '' : 'not '}full',
          () async {
            onPhone(SmallPhone(full ? 0 : 100 * mb));
            final late = Completer<void>();
            final e = engine(
              () async {
                if (certificate == 'before') {
                  await Future<void>.delayed(const Duration(milliseconds: 30));
                  expect(file('identity').existsSync(), isTrue);
                }
                act();
              },
              newLock: () =>
                  certificate == 'before' ? Future.value() : late.future,
            );
            await expectLater(
              e.start(release: true),
              because(full ? storageFull : word),
            );
            if (certificate == 'after') late.complete();
            await pumpEventQueue();
            expect(file('space').existsSync(), isFalse);
          },
        );
      }
    }
  }

  test('FEAT236 XC12 TC104 a certificate that could not be made keeps its word '
      'on a phone with space', () async {
    onPhone(SmallPhone(100 * mb));
    final e = engine(
      () async {},
      newLock: () async => throw PlatformException(code: 'identity'),
    );
    await expectLater(e.start(release: true), because('no_certificate'));
  });

  test('FEAT236 XC12 TC104 the word of the engine counts also on a phone with '
      'many free megabytes', () async {
    onPhone(SmallPhone(100 * mb));
    final e = engine(
      () async => file('running').renameSync(file(storageFull).path),
    );
    await expectLater(e.start(release: true), because(storageFull));
  });

  for (final (how, free, word) in [
    ('could not start', 1536 * kb, storageFull),
    ('could not start', 3 * mb, 'not_started'),
    ('ended', 1536 * kb, storageFull),
    ('ended', 2 * mb - 1, storageFull),
    ('ended', 2 * mb, 'stopped'),
    ('ended', 3 * mb, 'stopped'),
    ('still loads', 16 * kb - 1, storageFull),
    ('still loads', 16 * kb, 'no_answer'),
    ('still loads', 100 * kb, 'no_answer'),
  ]) {
    test('FEAT236 XC12 TC105 the engine $how and $free bytes are free: '
        '$word', () async {
      onPhone(SmallPhone(free));
      final act = engines[how]!.$2;
      final e = engine(() async => act());
      await expectLater(e.start(release: true), because(word));
      expect(phone.looks, [how == 'still loads' ? 16 * kb : 2 * mb]);
    });
  }

  test('FEAT236 XC12 TC105 a certificate that failed for want of 16 KB is told '
      'as full, also when there is space again at the end', () async {
    onPhone(SmallPhone(16 * kb - 1));
    final e = engine(() async {
      Timer(const Duration(milliseconds: 50), () => phone.free = 100 * mb);
    }, newLock: () async => throw PlatformException(code: 'identity'));
    await expectLater(e.start(release: true), because(storageFull));
  });

  for (final (number, word) in [(122, storageFull), (13, 'stopped')]) {
    test('FEAT236 XC12 TC105 the fault $number of the look is told as '
        '$word', () async {
      onPhone(SmallPhone(0, fault: number));
      await expectLater(
        engine(() async => ends()).start(release: true),
        because(word),
      );
    });
  }

  test('FEAT236 XC12 TC106 Try again on a full phone starts one new engine '
      'after the end of the old one, and none while it loads', () async {
    onPhone(SmallPhone(0));
    var runs = 0;
    final e = engine(() async => ++runs == 3 ? tell() : null);
    await expectLater(e.start(release: true), because(storageFull));
    await expectLater(e.start(release: true), because(storageFull));
    expect(runs, 1, reason: 'it still loads');
    ends();
    await expectLater(e.start(release: true), because(storageFull));
    expect(runs, 2);
    ends();
    phone.free = 100 * mb;
    expect(await e.start(release: true), '1.0.0');
    expect(runs, 3);
  });

  test('FEAT236 XC12 TC107 an old wait that ends while a new start runs looks '
      'for no space and writes nothing', () async {
    onPhone(SmallPhone(0));
    var runs = 0;
    final e = engine(() async => ++runs == 2 ? tell() : null);
    final old = expectLater(e.start(release: true), because('stopped'));
    await Future<void>.delayed(const Duration(milliseconds: 50));
    ends();
    expect(await e.start(release: true), '1.0.0');
    await old;
    expect(phone.looks, isEmpty);
  });

  for (final free in [0, 100 * mb]) {
    test('FEAT236 XC12 TC108 without run/running no engine is started, $free '
        'bytes free', () async {
      onPhone(SmallPhone(free, noSign: true));
      var runs = 0, locks = 0;
      final e = engine(() async {
        runs++;
        tell();
      }, newLock: () async => locks++);
      await expectLater(
        e.start(release: true),
        because(free == 0 ? storageFull : 'not_started'),
      );
      expect((runs, locks), (0, 0));
      phone.noSign = false;
      expect(await e.start(release: true), '1.0.0');
      expect((runs, locks), (1, 1));
    });
  }

  test('FEAT236 XC12 TC109 each start makes its file new and takes the old '
      'signs away before its engine runs', () async {
    const old = ['storage_full', 'no_identity', 'identity', 'space', 'running'];
    for (final name in old) {
      file(name)
        ..createSync(recursive: true)
        ..writeAsStringSync('old');
    }
    Map<String, int>? there;
    final e = engine(() async {
      there = {
        for (final name in old)
          if (file(name).existsSync()) name: file(name).lengthSync(),
      };
      tell();
    }, newLock: () => Future.delayed(const Duration(milliseconds: 20)));
    expect(await e.start(release: true), '1.0.0');
    expect(there, {'running': 0});
  });
}
