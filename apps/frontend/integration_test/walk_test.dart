// traces: FEAT-033
// The app for a walk by hand on a phone: it opens the whole app with an engine, a
// folder and a port of its own, as speed_test.dart does, and then stays open for
// real fingers and the real keyboard. Its first start puts 13 invented bonds on
// the Watchlist; their facts come from apps/backend/tests/journey_engine.py.
// config/scripts/walk_test.py proves it on an emulator. This build never lands.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/python_engine.dart';
import 'package:app/core/network/web_client.dart';
// walk only >
import 'package:app/core/router/amounts_shown.dart';
// < walk only
import 'package:app/core/storage/app_folder.dart';
import 'package:app/core/storage/secret_store.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/main.dart' as app;
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

/// Empty only in the older app of walk_test.py: that one fills the real folder.
const folder = String.fromEnvironment('DKBT_JOURNEYS_FOLDER');
const isOlder = folder == '';
const port = 5001;

/// ISIN, expected yield, broker, quantity, amount in rupees.
const bonds = [
  ('INE000A07019', 8.25, 'Zerodha', 1, 100000),
  ('INE000B07017', 8.7, 'Grip', 5, 50000),
  ('INE000C07015', 9.05, 'GoldenPi', 50, 50000),
  ('INE000D07013', 9.4, 'Grip', 10, 100000),
  ('INE000E07011', 9.75, 'Zerodha', 2, 200000),
  ('INE000F07018', 10.1, 'GoldenPi', 25, 25000),
  ('INE000G07016', 10.35, 'Grip', 3, 30000),
  ('INE000H07014', 10.9, 'Zerodha', 40, 40000),
  ('INE000I07012', 11.55, 'Grip', 2, 20000),
  ('INE000J07010', 12.05, 'GoldenPi', 1, 100000),
  ('INE000K07018', 8.1, 'Zerodha', 1, 1000000),
  ('INE000L07016', 12.65, 'Grip', 15, 15000),
  ('IN0099990015', 7.2, 'Zerodha', 100, 10000),
];

late final Directory data;
late Future<String> started;

final line = EngineLine();
final engine = Engine(
  dataDir: data,
  port: port,
  limit: const Duration(seconds: 90), // the first start on a slow phone
  run: runPython,
  newLock: (folder) async => line.trust(await newIdentity(folder)),
  client: line,
);

EngineApi api({Future<void> Function()? ready}) => EngineApi(
  ApiClient(client: line, nonce: () => engine.nonce, port: port, ready: ready),
);

/// The bonds of the first start, saved by the calls of the app itself. A start
/// that was cut off goes on with the rest; after that a removed bond stays away.
Future<void> fill() async {
  final done = File('${data.path}/walk-filled');
  if (done.existsSync()) return;
  final ask = api();
  final there = (await ask.getBonds(
    view: WatchState.watching,
    limit: 100,
  )).value;
  final saved = {for (final one in there.items) one.isin};
  for (final (isin, rate, broker, quantity, rupees) in bonds) {
    if (saved.contains(isin)) continue;
    await ask.lookupIsin(isin: isin);
    await ask.createBond(
      body: CreateBondRequest(
        isin: isin,
        watchState: WatchState.watching,
        expectedYieldPercent: Sent(rate),
        broker: Sent(broker),
        qty: Sent(quantity),
        amount: Sent(BondAmount(amountMinor: rupees * 100, currency: 'INR')),
        confirmedRisk: RiskLevel.high,
      ),
    );
  }
  done.createSync();
}

/// The older app keeps an invented secret, which must live through the walk.
Future<void> keepSecret() async {
  Future<Object?> ask(Map<String, String> question) async {
    final words = utf8.encode(jsonEncode({'name': 'walk_proof', ...question}));
    return jsonDecode(utf8.decode(await const SecretStore().answer(words)));
  }

  debugPrint('WALK: secret ${await ask({'do': 'get'})}');
  await ask({'do': 'put', 'value': 'invented'});
}

Future<String> start() async {
  try {
    final version = await engine.start(release: false);
    await fill();
    if (isOlder) await keepSecret();
    debugPrint('WALK: ready');
    return version;
  } on Object catch (fault) {
    debugPrint('WALK: no start: $fault');
    rethrow;
  }
}

/// The app of main.dart with the engine of the invented bonds and no lock page.
void startApp() => runApp(
  StateScope(
    overrides: [
      apiProvider.overrideWithValue(api(ready: () async => started)),
      // walk only >
      eyeMemoryProvider.overrideWith(
        (ref) => EyeMemory(ref.watch(apiProvider)),
      ),
      // < walk only
    ],
    child: app.DkBondAlertApp(
      startEngine: () => started = start(),
      // Nobody may ask for a finger here: a question is a fault, and is heard.
      unlock: (_, {required tapped}) async {
        debugPrint('WALK: the lock asked');
        return false;
      },
    ),
  ),
);

Future<void> main() async {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized()
    ..framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive
    ..shouldPropagateDevicePointerEvents = true;
  final support = await appFolder();
  data = isOlder ? support : Directory('${support.path}/$folder');
  data.createSync(recursive: true);
  testWidgets('the walk', (tester) async {
    // A fault of the app is written down, and the app stays open, as without a test:
    // in the zone of the test the first one would end it.
    FlutterError.onError = FlutterError.dumpErrorToConsole;
    PlatformDispatcher.instance.onError = (fault, trace) {
      debugPrint('WALK: fault $fault\n$trace');
      return true;
    };
    Zone.root.run(startApp);
    await Completer<void>().future;
  }, timeout: Timeout.none);
}
