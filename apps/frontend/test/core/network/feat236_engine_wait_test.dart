// The app sees its ready engine at once (FEAT-236 XC-12, AF-09): it looks for
// the port file all the time and asks the engine no more often than before.
import 'dart:async';
import 'dart:io';

import 'package:app/core/constants/app_settings.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/web_client.dart' as http;
import 'package:flutter_test/flutter_test.dart';

import 'identity_help.dart';
import 'web_double.dart';

void main() {
  late Directory dir;
  setUp(() => dir = Directory.systemTemp.createTempSync('wait'));
  tearDown(() => dir.deleteSync(recursive: true));

  void tell() {
    File('${dir.path}/run/nonce')
      ..createSync(recursive: true)
      ..writeAsStringSync('key');
    File('${dir.path}/run/port').writeAsStringSync('40001');
  }

  Engine engine(
    MockClientHandler answer, {
    required Duration poll,
    required Duration limit,
  }) => Engine(
    dataDir: dir,
    run: (_) async => Timer(const Duration(milliseconds: 50), tell),
    newLock: emptyIdentity,
    trust: (_) {},
    client: MockClient(answer),
    poll: poll,
    limit: limit,
  );

  test(
    'FEAT236 XC12 TC75 the told port is seen between two questions',
    () async {
      var asked = 0;
      final e = engine(
        (_) async {
          asked++;
          return http.Response('{"status":"ok","version":"1.0.0"}', 200);
        },
        poll: const Duration(seconds: 3),
        limit: const Duration(seconds: 2),
      );
      expect(await e.start(release: true), '1.0.0');
      expect(asked, 1);
    },
  );

  test('FEAT236 XC12 TC76 an engine that is not ready is asked no more often '
      'than before', () async {
    var asked = 0;
    final e = engine(
      (_) async {
        asked++;
        return http.Response('', 503);
      },
      poll: const Duration(seconds: 3),
      limit: const Duration(milliseconds: 500),
    );
    await expectLater(e.start(release: true), throwsA(isA<EngineNotReady>()));
    expect(asked, 1);
    expect(AppSettings.startPoll, const Duration(milliseconds: 200));
  });
}
