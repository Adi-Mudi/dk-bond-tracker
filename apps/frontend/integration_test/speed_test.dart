// traces: FEAT-242, NFR-PERF-001, NFR-PERF-004
// The speed of the Watchlist in the whole app with its own engine, on a phone
// with invented bonds. config/scripts/journeys.sh puts the bonds into a folder
// of its own and starts the app once for each part. Every number is a line
// "SPEED <name> <value>"; the times are milliseconds.
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/connection.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/widgets/group_card.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_bond_row.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_order.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_view.dart';
import 'package:app/main.dart' as app;
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:app/core/utils/state.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:app/core/storage/app_folder.dart';
import 'package:app/core/network/python_engine.dart';
import 'package:app/core/network/web_client.dart';

const folder = String.fromEnvironment('DKBT_JOURNEYS_FOLDER');
const port = 5001;
const turns = 5;

late final Directory data;

/// The id of the app, as Android gives it at the start.
late final List<String> startWords;

final line = EngineLine();
final engine = Engine(
  dataDir: data,
  port: port,
  run: runPython,
  newLock: (folder) async => line.trust(await newIdentity(folder)),
  client: line,
);

void tell(String name, Object value) => debugPrint('SPEED $name $value');

/// The app of main.dart with the engine of the invented bonds and no lock page.
void startApp() {
  late Future<String> started;
  runApp(
    StateScope(
      overrides: [
        apiProvider.overrideWithValue(
          EngineApi(
            ApiClient(
              client: line,
              nonce: () => engine.nonce,
              port: port,
              ready: () async => started,
            ),
          ),
        ),
        connectedProvider.overrideWithValue(() async => true),
      ],
      child: app.DkBondAlertApp(
        startEngine: () => started = engine.start(release: false),
        unlock: (_, {required tapped}) async => true,
        startWords: startWords,
      ),
    ),
  );
}

/// Waits until [reached] and its picture is built. The app draws by itself.
Future<void> until(String what, bool Function() reached) async {
  final clock = Stopwatch()..start();
  while (!reached()) {
    if (clock.elapsed > const Duration(seconds: 60)) fail('$what: not reached');
    await Future<void>.delayed(const Duration(milliseconds: 4));
  }
  await WidgetsBinding.instance.endOfFrame;
}

bool shown(Finder what) => what.evaluate().isNotEmpty;

final cards = find.byType(CompanyCard);
final menuItem = find.text('Watchlist');
final details = find.byTooltip('More actions');
final list = find
    .descendant(of: find.byType(Ledger), matching: find.byType(Scrollable))
    .first;

Future<void> openWatchlist(WidgetTester tester, {bool told = false}) async {
  final onError = FlutterError.onError;
  startApp();
  FlutterError.onError = onError;
  await until('the menu', () => shown(menuItem));
  if (told) tell('menuAt', DateTime.now().millisecondsSinceEpoch);
  await tester.tap(menuItem.last);
  await until('the first card', () => shown(cards));
  if (told) tell('cardAt', DateTime.now().millisecondsSinceEpoch);
}

Future<void> rest() => Future<void>.delayed(const Duration(seconds: 1));

LedgerView view(WidgetTester tester) =>
    StateScope.containerOf(tester.element(find.byType(Ledger)))
        .read(ledgerProvider);

/// The milliseconds from a tap until [reached].
Future<int> timeOf(
  WidgetTester tester,
  Finder what,
  bool Function() reached,
) async {
  final clock = Stopwatch()..start();
  await tester.tap(what);
  await until('$what', reached);
  return clock.elapsedMilliseconds;
}

String brief(List<int> times) {
  final sorted = [...times]..sort();
  return 'middle ${sorted[sorted.length ~/ 2]} slowest ${sorted.last} all $times';
}

/// Every question that a page asks the engine, 20 times each, and then all of
/// them at once, as they come when a page opens during a sort. They go the way
/// of the app itself, from the question to the finished objects: a line that
/// only this test keeps open would hide what the owner waits for. The wait for
/// an answer (wait_ms.read in app-settings.json) must be longer than the slowest.
Future<void> askEngine(WidgetTester tester) async {
  final bond = view(tester).rows!.first;
  final api = StateScope.containerOf(tester.element(find.byType(Ledger)))
      .read(apiProvider);
  final questions = <String, Future<Object> Function()>{
    'getBonds': () => api.getBonds(view: WatchState.watching, limit: 100),
    'getWatchDetail': () => api.getWatchDetail(bondId: bond.id),
    'getWatchMonths': () => api.getWatchMonths(isin: bond.isin),
    'getLiquidity': () => api.getLiquidity(isin: bond.isin),
    'getAlerts': () => api.getAlerts(severity: AlertSeverity.danger),
    'getSyncState': api.getSyncState,
  };
  Future<int> timed(Future<Object> Function() ask) async {
    final clock = Stopwatch()..start();
    await ask();
    return clock.elapsedMilliseconds;
  }

  for (final MapEntry(key: name, value: ask) in questions.entries) {
    final times = <int>[];
    for (var turn = 0; turn < 20; turn++) {
      times.add(await timed(ask));
    }
    tell('engine $name', brief(times));
  }
  final together = <int>[];
  for (var turn = 0; turn < turns; turn++) {
    together.addAll(await Future.wait(questions.values.map(timed)));
  }
  tell('engine all at once', brief(together));
}

Future<void> sortAndFilter(WidgetTester tester) async {
  final times = <int>[];
  for (var turn = 0; turn < turns; turn++) {
    final wanted = turn.isEven ? LedgerSort.company : LedgerSort.expectedYield;
    final name = turn.isEven ? 'Company name' : 'Expected Yield';
    final menu = find.descendant(
      of: find.byType(SortMenu),
      matching: find.byType(TextButton),
    );
    final choice = find.widgetWithText(MenuItemButton, name);
    await tester.tap(menu);
    await until('the menu of the sort', () => shown(choice.hitTestable()));
    times.add(await timeOf(tester, choice, () => view(tester).sort == wanted));
    await rest();
  }
  tell('sort', brief(times));
  times.clear();
  for (var turn = 0; turn < turns; turn++) {
    final wanted = turn.isEven ? BondTier.danger : null;
    final chip = find.textContaining(
      RegExp(turn.isEven ? r'^Danger \d+$' : r'^All \d+$'),
    );
    times.add(await timeOf(tester, chip, () => view(tester).group == wanted));
    await rest();
  }
  tell('filter', brief(times));
  await timeOf(
    tester,
    find.textContaining(RegExp(r'^All \d+$')),
    () => view(tester).group == null,
  );
  await rest();
}

Future<void> openDetails(WidgetTester tester) async {
  final opened = <int>[];
  final closed = <int>[];
  for (var turn = 0; turn < turns; turn++) {
    final card = find.byType(BondRow).hitTestable().first;
    opened.add(
      await timeOf(
        tester,
        card,
        () => shown(details) && shown(find.byType(GroupCard)),
      ),
    );
    await rest();
    final clock = Stopwatch()..start();
    await tester.binding.handlePopRoute();
    await until('the list', () => shown(cards));
    closed.add(clock.elapsedMilliseconds);
    await rest();
  }
  tell('details', brief(opened));
  tell('back', brief(closed));
}

/// Throws the list like a finger until its end, and loads every further page.
Future<void> scroll(WidgetTester tester, int size) async {
  final frames = <FrameTiming>[];
  final more = find.widgetWithText(OutlinedButton, 'Load More');
  final loads = <int>[];
  final place = tester.state<ScrollableState>(list).position;
  SchedulerBinding.instance.addTimingsCallback(frames.addAll);
  while (true) {
    while (place.extentAfter > 0) {
      await tester.fling(list, const Offset(0, -500), 6000);
      await until('the end of a throw', () => !place.isScrollingNotifier.value);
    }
    if (view(tester).next == null) break;
    final before = view(tester).rows!.length;
    loads.add(
      await timeOf(tester, more, () => view(tester).rows!.length > before),
    );
  }
  // The engine of Flutter reports the frames at most a second later.
  await Future<void>.delayed(const Duration(seconds: 2));
  SchedulerBinding.instance.removeTimingsCallback(frames.addAll);
  expect(view(tester).rows, hasLength(size), reason: 'the whole list');
  if (loads.isNotEmpty) tell('loadMore', brief(loads));

  final rate = tester.view.display.refreshRate;
  final budget = 1000000 / rate;
  final worst = [
    for (final one in frames)
      one.buildDuration > one.rasterDuration
          ? one.buildDuration.inMicroseconds
          : one.rasterDuration.inMicroseconds,
  ]..sort();
  String at(double part) =>
      (worst[(worst.length * part).floor().clamp(0, worst.length - 1)] / 1000)
          .toStringAsFixed(1);
  final late = worst.where((time) => time > budget).length;
  tell(
    'frames',
    '${worst.length} at ${rate.toStringAsFixed(0)} Hz, late $late '
        '(${(late * 100 / worst.length).toStringAsFixed(1)} %), middle ${at(.5)}, '
        'p90 ${at(.9)}, p99 ${at(.99)}, worst ${at(1)}',
  );
}

void tellMemory(String when) => tell(
  'memory $when',
  '${ProcessInfo.currentRss >> 20} MB now, ${ProcessInfo.maxRss >> 20} MB at most',
);

Future<void> main(List<String> words) async {
  startWords = words;
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized()
    ..framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive;
  WidgetController.hitTestWarningShouldBeFatal = true;
  final support = await appFolder();
  data = Directory('${support.path}/$folder');
  final part = File('${data.path}/journey-part').readAsStringSync().trim();
  if (part == 'start') {
    testWidgets('the start until the first bond', (tester) async {
      await openWatchlist(tester, told: true);
    });
    return;
  }
  testWidgets('the Watchlist with $part bonds', (tester) async {
    final size = int.parse(part);
    await openWatchlist(tester);
    await rest();
    expect(view(tester).watching, size);
    tellMemory('after the start');
    await askEngine(tester);
    await sortAndFilter(tester);
    await openDetails(tester);
    await scroll(tester, size);
    tellMemory('after scrolling');
    expect(binding.takeException(), isNull);
  }, timeout: const Timeout(Duration(minutes: 9)));
}
