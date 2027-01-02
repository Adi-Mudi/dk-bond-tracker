@Tags(['feat009'])
library;

import 'dart:async';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/connection.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:app/core/utils/state.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import '../../core/network/identity_help.dart';
import 'watchlist_fake.dart';

const known = 'INE002Z08143';
const unknown = 'INE000A00006';
const busy = 'INE001A07017';
const broken = 'INE001B07015';

class RealEngine {
  RealEngine(this.folder, this.port);

  final Directory folder;
  final int port;
  final line = http.EngineLine();
  late final engine = Engine(
    dataDir: folder,
    port: port,
    client: line,
    newLock: (_) async => line.trust((await giveIdentity(folder)).codeUnits),
    run: launch,
  );
  Process? process;

  static Future<RealEngine> create() async {
    final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    final port = socket.port;
    await socket.close();
    return RealEngine(
      Directory.systemTemp.createTempSync('feat009-engine-'),
      port,
    );
  }

  Future<void> launch(Map<String, String> environment) async {
    final started = process = await Process.start('../../.venv/bin/python', [
      '-B',
      '../../tests/helpers/engine_with_saved_answers.py',
    ], environment: environment);
    unawaited(started.stdout.drain<void>());
    unawaited(started.stderr.drain<void>());
  }

  Future<void> stop() async {
    process?.kill();
    await process?.exitCode;
  }
}

Finder get isinField => find.bySemanticsLabel(RegExp('^ISIN'));
Finder get fetch => find.widgetWithText(FilledButton, 'Fetch');

void main() {
  late RealEngine real;
  late String version;

  /// Does one step and gives the real engine time for its answer.
  Future<void> until(
    WidgetTester tester,
    Finder answer,
    Future<void> Function() step,
  ) => tester.runAsync(() async {
    await step();
    final clock = Stopwatch()..start();
    do {
      await Future<void>.delayed(const Duration(milliseconds: 50));
      await tester.pump();
    } while (answer.evaluate().isEmpty && clock.elapsed.inSeconds < 10);
  });

  Future<void> open(WidgetTester tester) async {
    HttpOverrides.global = null;
    await tester.runAsync(() async {
      real = await RealEngine.create();
      version = await real.engine.start(release: false);
    });
    addTearDown(() async {
      await tester.runAsync(real.stop);
      real.folder.deleteSync(recursive: true);
    });
    final app = StateScope(
      overrides: [
        apiProvider.overrideWithValue(
          EngineApi(
            ApiClient(
              nonce: () => real.engine.nonce,
              port: real.port,
              client: real.line,
            ),
          ),
        ),
        connectedProvider.overrideWithValue(() async => true),
        watchlistRepositoryProvider.overrideWithValue(FakeWatchlist()),
      ],
      child: DkBondAlertApp(
        startEngine: () async => version,
        unlock: (_, {required tapped}) async => true,
      ),
    );
    // The app opens when the real engine has told the setting of the lock.
    final watchlist = find.text('Watchlist');
    await until(tester, watchlist, () => tester.pumpWidget(app));
    await tester.pumpAndSettle();
    await tester.tap(watchlist.last);
    await tester.pumpAndSettle();
    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
  }

  Future<void> ask(WidgetTester tester, String isin, Finder answer) async {
    await tester.enterText(isinField, isin);
    await tester.ensureVisible(fetch);
    await tester.pumpAndSettle();
    await until(tester, answer, () => tester.tap(fetch));
    await tester.pump(const Duration(milliseconds: 400));
    expect(answer, findsWidgets);
  }

  testWidgets('FEAT-009 TC-124 the form shows what the real engine found', (
    tester,
  ) async {
    await open(tester);
    expect(version, startsWith('0.10.0'));
    await ask(tester, known, find.text('Found'));
    expect(
      find.textContaining('WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED'),
      findsWidgets,
    );
    for (final sign in ['Unrated', 'Unsecured', 'At maturity']) {
      expect(find.textContaining(sign), findsWidgets, reason: sign);
    }
  });

  testWidgets('FEAT-009 TC-125 every other answer of the real engine has its '
      'message', (tester) async {
    await open(tester);
    await ask(tester, unknown, find.text('Not Found'));
    await ask(
      tester,
      broken,
      find.textContaining('Bond websites down. Tap Fetch again in'),
    );
  });

  testWidgets('FEAT-009 TC-125 a busy website of the real engine has its '
      'message', (tester) async {
    await open(tester);
    await ask(
      tester,
      busy,
      find.textContaining('A bond website asked us to wait.'),
    );
  });

  testWidgets('FEAT-009 TC-126 the form goes on after the engine started '
      'again with a new key', (tester) async {
    await open(tester);
    await ask(tester, unknown, find.text('Not Found'));
    await tester.runAsync(() async {
      await real.stop();
      await real.engine.newLock(real.folder); // as at each start
      await real.launch({
        'DKBT_DATA_DIR': real.folder.path,
        'DKBT_PORT': '${real.port}',
        'DKBT_BUILD': 'debug',
      });
      // The app waits until the engine is ready before it sends a Fetch.
      await real.engine.start(release: false);
    });
    await ask(tester, known, find.text('Found'));
  });
}
