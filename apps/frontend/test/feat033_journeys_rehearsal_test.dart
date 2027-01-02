// traces: FEAT-033, FEAT-060, FEAT-070, FEAT-088, FEAT-095, FEAT-098, FEAT-157
// The journeys of Portfolio and Goals on this computer: the same steps, the
// same pages and the real engine as on the emulators, in a process of its own.
// So a wrong step is found here in seconds.
import 'dart:async';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/connection.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/web_client.dart' as http;
import 'package:app/core/router/amounts_shown.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/main.dart' as app;
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../integration_test/journeys_test.dart' as journeys;
import '../integration_test/portfolio_goals_journeys.dart' as own;
import 'core/network/identity_help.dart';
import 'features/goals/goals_host.dart' show loadFonts;

const _python = '../../.venv/bin/python';

void main() {
  LiveTestWidgetsFlutterBinding.ensureInitialized();
  HttpOverrides.global = null;
  WidgetController.hitTestWarningShouldBeFatal = true;

  final folder = Directory.systemTemp.createTempSync('feat033-journeys-');
  journeys.data = Directory('${folder.path}/data')..createSync();
  late Engine engine;
  late Process process;
  late Future<void> Function() killEngine;
  Future<String>? started;

  // As on a phone, the keyboard takes its space while a text is typed.
  TestWidgetsFlutterBinding.instance.addPersistentFrameCallback((_) {
    final view = TestWidgetsFlutterBinding.instance.platformDispatcher.views
        .whereType<TestFlutterView>()
        .first;
    final keys = TestWidgetsFlutterBinding.instance.testTextInput;
    final isOpen = keys.isRegistered && keys.isVisible;
    final space = isOpen ? 300.0 : 0.0;
    if (view.viewInsets.bottom != space) {
      Future.microtask(() => view.viewInsets = FakeViewPadding(bottom: space))
          .ignore();
    }
  });

  setUpAll(() async {
    await loadFonts();
    final packed = Process.runSync(_python, [
      '-B',
      '../../config/scripts/pack_engine.py',
      'pack',
      '${folder.path}/engine',
      'journeys',
    ]);
    expect(packed.exitCode, 0, reason: '${packed.stderr}');
    final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    final port = socket.port;
    await socket.close();
    final line = http.EngineLine();
    Engine newEngine() => Engine(
      dataDir: journeys.data,
      port: port,
      client: line,
      newLock: (_) async =>
          line.trust((await giveIdentity(journeys.data)).codeUnits),
      run: (environment) async {
        process = await Process.start(
          File(_python).absolute.path,
          ['-B', 'main.py'],
          workingDirectory: '${folder.path}/engine',
          environment: {...environment, 'DKBT_BOOT_COUNT': '7'},
        );
        unawaited(process.stdout.drain<void>());
        unawaited(process.stderr.drain<void>());
      },
    );
    engine = newEngine();
    killEngine = () async {
      process.kill(ProcessSignal.sigkill);
      await process.exitCode;
      engine = newEngine();
      started = null;
    };
    // Each start of the app is a new one, with the engine that runs already.
    journeys.startApp = () => runApp(
      StateScope(
        key: UniqueKey(),
        overrides: [
          apiProvider.overrideWithValue(
            EngineApi(
              ApiClient(
                nonce: () => engine.nonce,
                port: port,
                client: line,
                ready: () async => started,
              ),
            ),
          ),
          // As in main.dart: the engine keeps the choice of the eye.
          eyeMemoryProvider.overrideWith(
            (ref) => EyeMemory(ref.watch(apiProvider)),
          ),
          connectedProvider.overrideWithValue(() async => true),
        ],
        child: app.DkBondAlertApp(
          startEngine: () => started ??= engine.start(release: false),
          unlock: (_, {required tapped}) async => true,
        ),
      ),
    );
  });

  setUp(() {
    final view = TestWidgetsFlutterBinding.instance.platformDispatcher.views
        .whereType<TestFlutterView>()
        .first;
    view
      ..devicePixelRatio = 1
      // Lower than a phone: a list builds only the cards on the screen.
      ..physicalSize = const Size(412, 500);
  });

  tearDownAll(() async {
    process.kill(ProcessSignal.sigkill);
    await process.exitCode;
    folder.deleteSync(recursive: true);
  });

  testWidgets('FEAT033 TC36 the bond of the journeys is saved', (tester) async {
    journeys.websites();
    await journeys.openWatchlist(tester);
    // The bonds of the journeys before stand above it, as on the phone.
    await journeys.saveBond(tester, journeys.fine);
    await journeys.see(tester, 'Saved to Watchlist');
    await journeys.saveBond(tester, journeys.fine, rate: '9.75', at: 'Grip');
    await journeys.see(tester, 'All 2');
    await journeys.saveBond(tester, journeys.third, rate: '8.85', at: 'Grip');
    await journeys.see(tester, 'All 3');
    expect(find.text(own.boughtBond), findsNothing, reason: 'below the screen');
  });

  own.portfolioAndGoals();

  testWidgets('FEAT060 TC46 a typed name stays while the app is open', (
    tester,
  ) async {
    await own.typeAndLeave(tester);
  });

  testWidgets('FEAT060 TC46 the engine is killed without a warning', (
    tester,
  ) async {
    await tester.runAsync(killEngine);
  });
  own.afterKill();
}
