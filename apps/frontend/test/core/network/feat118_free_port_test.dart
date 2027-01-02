// Two apps run together: each engine opens a free port, and its own app finds it
// (FEAT-118 XC-9, ADR-0073). Here the app side asks the real Python engine.
import 'dart:async';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/web_client.dart';
import 'package:flutter_test/flutter_test.dart';

import 'identity_help.dart';

/// One app: the start and the questions of main.dart, its engine as a process.
class OneApp {
  OneApp() {
    addTearDown(() async {
      await stop();
      line.close();
      folder.deleteSync(recursive: true);
    });
  }

  final folder = Directory.systemTemp.createTempSync('feat118-port-');
  final line = EngineLine();
  Process? _process;
  int starts = 0;

  late final engine = Engine(
    dataDir: folder,
    client: line,
    newLock: (_) async => line.trust((await giveIdentity(folder)).codeUnits),
    run: (given) async {
      starts++;
      // Only what the app gives: nothing in this test names a port.
      final around = {...Platform.environment}
        ..removeWhere((name, _) => name.startsWith('DKBT_'));
      final started = _process = await Process.start(
        '../../.venv/bin/python',
        ['-B', '../backend/run_dev.py'],
        environment: {...around, ...given},
        includeParentEnvironment: false,
      );
      unawaited(started.stdout.drain<void>());
      unawaited(started.stderr.drain<void>());
    },
  );

  Future<String> start() => engine.start(release: true);

  Future<void> stop() async {
    _process?.kill(ProcessSignal.sigkill);
    await _process?.exitCode;
  }

  /// As the engine of the phone at its end: its app may start a new one.
  Future<void> ends() async {
    await stop();
    File('${folder.path}/run/stopped').createSync();
  }

  EngineApi api({Future<void> Function(Duration)? pause}) => EngineApi(
    ApiClient(
      client: line,
      door: () => engine.door,
      pause: pause ?? (_) async {},
    ),
  );
}

/// Another program that took [port]: it speaks HTTPS with a certificate of its
/// own and keeps every question that reaches it.
Future<List<HttpRequest>> stranger(int port) async {
  final own = await newIdentity();
  final server = await HttpServer.bindSecure(
    '127.0.0.1',
    port,
    SecurityContext(withTrustedRoots: false)
      ..useCertificateChainBytes(own.both.codeUnits)
      ..usePrivateKeyBytes(own.both.codeUnits),
  );
  addTearDown(() => server.close(force: true));
  final asked = <HttpRequest>[];
  server.listen((request) {
    asked.add(request);
    request.response.close().ignore();
  }, onError: (_) {});
  return asked;
}

void main() {
  setUp(() {
    // The test tool gives every client a false answer; here the real one is asked.
    final before = HttpOverrides.current;
    HttpOverrides.global = null;
    addTearDown(() => HttpOverrides.global = before);
  });

  test('FEAT118 XC9 TC41 two apps are open together, each with its own '
      'engine', () async {
    final real = OneApp(), test = OneApp();
    await real.start();
    await test.start();
    await real.api().getSyncState();
    await test.api().getSyncState();
    expect(real.engine.door!.port, isNot(test.engine.door!.port));

    final mixed = EngineApi(
      ApiClient(
        client: real.line,
        door: () => test.engine.door,
        pause: (_) async {},
      ),
    );
    await expectLater(mixed.getSyncState(), throwsA(isA<ApiFailure>()));

    await real.stop();
    await test.api().getSyncState();
  });

  test('FEAT118 XC9 TC42 the app starts although port 5000 is taken', () async {
    List<HttpRequest>? asked;
    try {
      asked = await stranger(5000);
    } on SocketException {
      // Somebody on this computer has it already: just as good.
    }
    final app = OneApp();
    await app.start();
    await app.api().getSyncState();
    expect(app.engine.door!.port, isNot(5000));
    expect(asked ?? [], isEmpty);
  });

  test('FEAT118 XC9 TC44 TC46 a stranger took the old port: a new start has '
      'another one, and the stranger gets no key', () async {
    final app = OneApp();
    await app.start();
    final old = app.engine.door!;
    await app.ends();
    final asked = await stranger(old.port);

    // Before the new start the app still knows the old port, and is refused there.
    await expectLater(app.api().getSyncState(), throwsA(isA<ApiFailure>()));
    expect(asked, isEmpty);

    await app.start();
    await app.api().getSyncState();
    expect(app.engine.door!.port, isNot(old.port));
    expect(app.engine.door!.nonce, isNot(old.nonce));
    expect(asked, isEmpty);
  });

  test(
    'FEAT118 XC9 TC45 an engine that stops later is not started again by a '
    'question: it fails, and the stranger on the old port gets no key',
    () async {
      final app = OneApp();
      await app.start();
      final old = app.engine.door!;
      await app.ends();
      final asked = await stranger(old.port);
      await expectLater(
        app.api().getSyncState(),
        throwsA(isA<ApiFailure>().having((x) => x.problem, 'problem', isNull)),
      );
      expect((app.starts, asked.length, app.engine.door), (1, 0, old));
    },
  );

  test('FEAT118 XC9 TC45 a question that was asked before a new start and is '
      'repeated after it goes to the new port', () async {
    final app = OneApp();
    await app.start();
    final old = app.engine.door!;
    await app.ends();
    final asked = await stranger(old.port);
    var pauses = 0;
    await app
        .api(
          pause: (_) async {
            pauses++;
            // Not the app by itself: the owner tapped Try again meanwhile.
            await app.start();
          },
        )
        .getSyncState();
    expect((pauses, asked.length), (1, 0));
    expect(app.engine.door!.port, isNot(old.port));
  });
}
