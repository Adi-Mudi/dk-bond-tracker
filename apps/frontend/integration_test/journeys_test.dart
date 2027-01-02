// The main journeys of FEAT-242 in the whole app with its own engine; only the
// websites are replaced by saved answers (apps/backend/tests/journey_engine.py).
// config/scripts/journeys.sh starts the app once for each part.
import 'dart:convert';
import 'dart:io';

import 'package:app/core/constants/app_settings.dart';
import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/connection.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/storage/phone_lock.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_view.dart';
import 'package:app/features/watchlist/presentation/widgets/own_fact.dart';
import 'package:app/features/watchlist/presentation/widgets/remove_window.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:app/main.dart' as app;
import 'package:flutter/material.dart';
import 'package:app/core/utils/state.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:app/core/storage/app_folder.dart';
import 'package:app/core/network/python_engine.dart';
import 'package:app/core/network/web_client.dart';

const fine = 'INE000X07011';
const sameCompany = 'INE000X07029';
const risky = 'INE000Y07019';
const second = 'INE000Z07016';
const third = 'INE000W07013';
const unknown = 'INE000V07015';

/// Two websites know it, and they call its kind by two words.
const twoWords = 'INE000S07011';
const many = [
  'INE010X07010',
  'INE020X07019',
  'INE030X07018',
  'INE040X07017',
  'INE050X07016',
  'INE060X07015',
  'INE070X07014',
  'INE080X07013',
  'INE090X07012',
  'INE100X07019',
];

const emptyList = 'No bonds in your watchlist yet';
const lowered = 'Danger: CARE lowered it';

/// On a phone the journeys have a folder and an engine of their own, so that
/// the bonds and the secrets of the test app stay; empty on an emulator.
const ownFolder = String.fromEnvironment('DKBT_JOURNEYS_FOLDER');
const ownPort = 5001;

late final Directory data;

/// The network of a phone stays on: then the journeys say if it is there.
var offline = false;

/// Tells the websites how to behave from now on.
void websites({
  String line = 'up',
  List<String> lowered = const [],
  bool closeInSave = false,
  String nse = 'up',
  List<String> silent = const [],
  Map<String, int> late = const {},
}) {
  offline = line == 'offline';
  File('${data.path}/journey.json').writeAsStringSync(
    jsonEncode({
      'line': line,
      'lowered': lowered,
      'closeInSave': closeInSave,
      'nse': nse,
      'silent': silent,
      'late': late,
    }),
  );
}

/// Waits for [what]; the name in the top bar moves, so the app never settles.
Future<void> until(
  WidgetTester tester,
  Finder what, {
  bool gone = false,
  Duration limit = const Duration(seconds: 60),
}) async {
  final clock = Stopwatch()..start();
  while (what.evaluate().isEmpty != gone) {
    if (clock.elapsed > limit) {
      final shown = [
        for (final text in find.byType(Text).evaluate())
          (text.widget as Text).data,
      ];
      fail('$what: gone $gone not reached in $limit. On the page: $shown');
    }
    await tester.pump(const Duration(milliseconds: 100));
  }
}

Future<void> see(WidgetTester tester, String text) =>
    until(tester, find.text(text));

Future<void> rest(WidgetTester tester) =>
    tester.pump(const Duration(milliseconds: 500));

/// Taps like a finger: only on what can be touched. A keyboard that is still
/// sliding in moves the page, so the place is looked for again.
Future<void> tapOn(WidgetTester tester, Finder what) async {
  await until(tester, what);
  final clock = Stopwatch()..start();
  do {
    await tester.ensureVisible(what);
    await rest(tester);
  } while (what.hitTestable().evaluate().isEmpty &&
      clock.elapsed < const Duration(seconds: 15));
  await tester.tap(what);
  await rest(tester);
}

Future<void> tapText(WidgetTester tester, String text) =>
    tapOn(tester, find.text(text));

/// Moves the list like a finger until [what] is there: the list builds only the
/// cards near the screen, and messages above it push the later ones down.
Future<void> reach(WidgetTester tester, Finder what) =>
    tester.scrollUntilVisible(
      what,
      200,
      scrollable: find
          .descendant(
            of: find.byType(Ledger),
            matching: find.byType(Scrollable),
          )
          .first,
    );

Future<void> back(WidgetTester tester) async {
  await tester.binding.handlePopRoute();
  await rest(tester);
}

Finder input(String hint) => find.byWidgetPredicate(
  (part) => part is TextField && part.decoration?.hintText == hint,
);

final isinBox = find.descendant(
  of: find.byWidgetPredicate(
    (part) => part is AppTextField && part.spokenName == 'ISIN',
  ),
  matching: find.byType(EditableText),
);
final openBox = find.descendant(
  of: find.byType(OpenBox),
  matching: find.byType(EditableText),
);
final expectedYield = input('e.g. 9.65');
final broker = input('Type or select a broker');
final fetch = find.widgetWithText(FilledButton, 'Fetch');
final save = find.widgetWithText(FilledButton, 'Save to Watchlist');
final add = find.byTooltip('Add bond');

/// The three dots stand only on Details.
final details = find.byTooltip('More actions');
final sortedByMonths = find.text('Months left ▾');

Future<void> type(WidgetTester tester, Finder field, String text) async {
  await until(tester, field);
  await tester.ensureVisible(field);
  await rest(tester);
  await tester.enterText(field, text);
  await rest(tester);
}

final line = EngineLine();
late List<int> identity;
final ownEngine = Engine(
  dataDir: data,
  port: ownPort,
  run: runPython,
  newLock: (folder) async => line.trust(identity = await newIdentity(folder)),
  client: line,
);

/// The app of main.dart, only with [ownEngine] and without a look at the network.
void startApart() {
  late Future<String> started;
  runApp(
    StateScope(
      overrides: [
        apiProvider.overrideWithValue(
          EngineApi(
            ApiClient(
              client: line,
              nonce: () => ownEngine.nonce,
              port: ownPort,
              ready: () async => started,
            ),
          ),
        ),
        connectedProvider.overrideWithValue(() async => !offline),
      ],
      child: app.DkBondAlertApp(
        startEngine: () => started = ownEngine.start(release: false),
        unlock: unlock,
      ),
    ),
  );
}

/// The app from its first page to the Watchlist, as after a tap on its icon.
Future<void> openWatchlist(WidgetTester tester, {bool apart = false}) async {
  final onError = FlutterError.onError;
  ownFolder.isEmpty && !apart ? app.main() : startApart();
  FlutterError.onError = onError;
  await until(tester, find.text('Watchlist'));
  await tester.tap(find.text('Watchlist').last);
  await rest(tester);
  await until(tester, find.text('Loading your bonds'), gone: true);
}

Future<void> fetchBond(WidgetTester tester, String isin) async {
  await tapOn(tester, add);
  await type(tester, isinBox, isin);
  await tapOn(tester, fetch);
}

Future<void> fill(WidgetTester tester, String rate, String at) async {
  await type(tester, expectedYield, rate);
  await type(tester, broker, at);
}

Future<void> saveBond(
  WidgetTester tester,
  String isin, {
  String rate = '9.65',
  String at = 'GoldenPi',
}) async {
  await fetchBond(tester, isin);
  await see(tester, 'Found');
  await fill(tester, rate, at);
  await tapOn(tester, save);
}

/// Part 1: an empty app until six journeys later.
void mainJourneys() {
  testWidgets('FEAT242 XC22 TC89 Fetch, the empty yield, Save', (tester) async {
    websites();
    await openWatchlist(tester);
    await see(tester, emptyList);
    await fetchBond(tester, fine);
    await see(tester, 'Found');
    await tapOn(tester, save);
    await see(tester, '1 detail still needed');
    final box = tester.widget<TextField>(expectedYield);
    expect(box.focusNode!.hasFocus, isTrue, reason: 'the page goes to the box');
    await fill(tester, '9.65', 'GoldenPi');
    await tapOn(tester, save);
    await see(tester, 'Saved to Watchlist');
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await see(tester, '9.65%');
    // The bond came and was saved through the certificate that Android made.
    expect(
      File('${data.path}/run/identity').existsSync(),
      isFalse,
      reason: 'FEAT118 XC6 TC29 the engine deletes the key after its start',
    );
  });

  testWidgets('FEAT242 XC22 TC90 a second broker, and the refused bonds', (
    tester,
  ) async {
    await openWatchlist(tester);
    await saveBond(tester, fine, rate: '9.75', at: 'Grip');
    await see(tester, '2 brokers');

    await saveBond(tester, fine, at: 'Grip');
    await see(tester, '$fine already in watchlist (Broker: Grip)');
    await back(tester);

    await saveBond(tester, sameCompany);
    await see(tester, 'You already watch another bond of this company');
    await back(tester);

    await fetchBond(tester, unknown);
    await see(tester, 'Not Found');
  });

  testWidgets('FEAT242 XC22 TC91 the wait before a riskier bond', (
    tester,
  ) async {
    await openWatchlist(tester);
    await saveBond(tester, risky, rate: '11.5');
    await see(tester, 'Riskier bond: BBB');
    final confirm = find.text('I understand, save anyway');
    expect(confirm, findsNothing, reason: 'first the wait');
    final clock = Stopwatch()..start();
    await until(tester, confirm);
    expect(clock.elapsed, greaterThan(const Duration(seconds: 10)));
    await tapOn(tester, confirm);
    await see(tester, 'Saved to Watchlist');
    await see(tester, 'EXAMPLE INFRA LIMITED');
  });

  testWidgets('FEAT242 XC22 TC92 Edit target, an own value and Use it', (
    tester,
  ) async {
    const typed = 'You typed this. Website: 10.04%';
    await openWatchlist(tester);
    await tapText(tester, '11.50%');
    await until(tester, details);
    await tapOn(tester, details);
    await tapText(tester, 'Edit target');
    await tapOn(tester, find.byTooltip('Edit Coupon (%)'));
    await type(tester, openBox, '10.5');
    await tapText(tester, 'B. FINANCIAL ECONOMICS');
    await see(tester, 'Use it');
    await tapText(tester, 'Save changes');
    await until(tester, details);
    await see(tester, '10.50');
    await see(tester, typed);

    await tapOn(tester, details);
    await tapText(tester, 'Edit target');
    await tapText(tester, 'Use it');
    await type(tester, expectedYield, '11.75');
    await tapText(tester, 'Save changes');
    await until(tester, details);
    await see(tester, '11.75');
    await see(tester, '10.04');
    expect(find.text(typed), findsNothing);
  });

  testWidgets('FEAT242 XC22 TC93 Sync, what changed, Dismiss and Undo', (
    tester,
  ) async {
    await openWatchlist(tester);
    websites(lowered: [fine]);
    await tapOn(tester, find.byIcon(Icons.sync));
    await until(tester, find.text(lowered), limit: const Duration(minutes: 2));
    await until(tester, find.textContaining('AAA to A'));
    await see(tester, '1 bond has new details');
    expect(find.text('New'), findsOne, reason: 'one card, two brokers');
    await tapText(tester, 'Dismiss');
    await see(tester, 'Alert dismissed');
    expect(find.text(lowered), findsNothing);
    await tapText(tester, 'Undo');
    await see(tester, lowered);
    await tapText(tester, 'See details');
    await until(tester, details);
    await see(tester, lowered);
    await see(tester, 'AAA → A');
    await back(tester);
    await until(tester, find.text('1 bond has new details'), gone: true);
    await until(tester, find.text('New'), gone: true);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
  });

  testWidgets('FEAT242 XC22 TC94 filter, sort, and Back from every place', (
    tester,
  ) async {
    await openWatchlist(tester);
    await tapText(tester, 'Danger 2');
    await until(tester, find.text('EXAMPLE INFRA LIMITED'), gone: true);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await tapText(tester, 'All 3');
    await see(tester, 'EXAMPLE INFRA LIMITED');

    await tapOn(tester, sortedByMonths);
    await see(tester, 'A to Z');
    await back(tester);
    expect(find.text('A to Z'), findsNothing, reason: 'only the list closes');
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await tapOn(tester, sortedByMonths);
    await tapText(tester, 'Company name');
    await see(tester, 'Company name ▾');

    await reach(tester, find.text('11.75%'));
    await tapText(tester, '11.75%');
    await until(tester, details);
    await tapOn(tester, details);
    await see(tester, 'Edit target');
    await back(tester);
    await until(tester, details);
    await tapOn(tester, details);
    await tapText(tester, 'Edit target');
    await see(tester, 'Save changes');
    await back(tester);
    await until(tester, details);
    await back(tester);
    await see(tester, 'Company name ▾');
    await tapOn(tester, add);
    await see(tester, 'Add Bond to Watchlist');
    await back(tester);
    await see(tester, 'Company name ▾');

    await tapOn(tester, find.byTooltip('Search'));
    await until(tester, find.text('Company name ▾'), gone: true);
    await back(tester);
    await tester.tap(find.text('Watchlist').last);
    await see(tester, 'Company name ▾');
  });

  testWidgets('FEAT242 XC22 TC95 the share sheet shows no own amount', (
    tester,
  ) async {
    await openWatchlist(tester);
    await see(tester, 'All 3');
    await see(tester, '9.65%');
    await see(tester, '9.75%');
    final share = find.byTooltip('Share the bond $risky');
    await reach(tester, share);
    expect(find.text('11.75%'), findsOne, reason: 'all 3 bonds are there');
    await tapOn(tester, share);
    await see(tester, 'Share this bond');
    await see(tester, '11.75%');
    Finder shown(String text) => find.descendant(
      of: find.byType(BottomSheet),
      matching: find.textContaining(text),
    );
    expect(shown('Target Invested'), findsNothing);
    expect(shown('Source Note'), findsNothing);
    await tapText(tester, 'Cancel');
    await until(tester, find.text('Share this bond'), gone: true);
  });

  testWidgets('FEAT242 XC22 TC96 Remove needs the ISIN and a hold', (
    tester,
  ) async {
    await openWatchlist(tester);
    await reach(tester, find.text('11.75%'));
    await tapText(tester, '11.75%');
    await tapOn(tester, details);
    await tapText(tester, 'Remove from Watchlist');
    final typed = find.descendant(
      of: find.byType(Dialog),
      matching: find.byType(TextField),
    );
    for (var end = 1; end <= risky.length; end++) {
      await tester.enterText(typed, risky.substring(0, end));
      await tester.pump();
    }
    final hold = find.byType(HoldButton);
    await until(tester, hold);
    await tester.ensureVisible(hold);
    await rest(tester);
    final finger = await tester.startGesture(tester.getCenter(hold));
    await until(tester, find.byType(Dialog), gone: true);
    await finger.up();
    await until(tester, find.text('EXAMPLE INFRA LIMITED'), gone: true);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
  });

  testWidgets('FEAT242 XC22 TC97 the bond websites are down', (tester) async {
    websites(line: 'down');
    await openWatchlist(tester);
    await fetchBond(tester, second);
    await see(tester, 'No answer');
    await back(tester);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
  });
}

/// Part 2: on an emulator journeys.sh has turned Wi-Fi and mobile data off.
void withoutNetwork() {
  testWidgets('FEAT242 XC22 TC97 no network: the saved bonds stay', (
    tester,
  ) async {
    websites(line: 'offline');
    await openWatchlist(tester);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await fetchBond(tester, second);
    await see(tester, 'No internet. Turn on Wi-Fi or mobile data.');
    await back(tester);
    await tapOn(tester, find.byIcon(Icons.sync));
    await see(tester, 'No internet. You see the bonds saved on this phone.');
    await see(tester, '9.75%');
  });
}

/// Part 3: the phone ends the app while the engine writes.
void closedDuringSave() {
  testWidgets('FEAT242 XC22 TC98 the app is closed during Save', (
    tester,
  ) async {
    websites();
    await openWatchlist(tester);
    await fetchBond(tester, third);
    await see(tester, 'Found');
    await fill(tester, '8.85', 'Grip');
    websites(closeInSave: true);
    debugPrint('JOURNEYS: the app is closed now');
    await tapOn(tester, save);
    await rest(tester);
    fail('the app is still open');
  });
}

/// Part 4: the next start.
void afterRestart() {
  testWidgets('FEAT242 XC22 TC98 a new start keeps every saved bond', (
    tester,
  ) async {
    websites();
    await openWatchlist(tester);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await see(tester, lowered);
    await see(tester, '9.65%');
    await see(tester, '9.75%');
    await see(tester, 'Company name ▾');
    expect(find.text('EXAMPLE BANK LIMITED'), findsNothing);
    expect(find.text('All 2'), findsOne, reason: 'nothing half saved');

    await saveBond(tester, third, rate: '8.85', at: 'Grip');
    await see(tester, 'All 3');
    await reach(tester, find.text('EXAMPLE BANK LIMITED'));
  });
}

/// Part 5: the first start after the update of an older app with bonds
/// (apps/backend/tests/update_data.py). It opens no Details, because
/// they mark the bond as seen; then the rows are compared.
void afterUpdate() {
  testWidgets('FEAT242 XC23 TC100 an update shows every bond of before', (
    tester,
  ) async {
    await openWatchlist(tester);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await see(tester, 'EXAMPLE POWER LIMITED');
    await see(tester, 'All 3');
    await see(tester, 'GoldenPi');
    await see(tester, 'Grip');
    await see(tester, '9.65%');
    await see(tester, '9.75%');
    await see(tester, lowered);
    await see(tester, '8.90%');
  });
}

/// Part 6: the updated app is used further.
void savedAfterUpdate() {
  testWidgets('FEAT242 XC23 TC101 Details and a Save after the update', (
    tester,
  ) async {
    websites();
    await openWatchlist(tester);
    await reach(tester, find.text('8.90%'));
    await tapText(tester, '8.90%');
    await until(tester, details);
    await see(tester, '10.50');
    await see(tester, 'You typed this. Website: 10.04%');
    await see(tester, 'Zerodha');
    await back(tester);
    await saveBond(tester, third, rate: '8.85', at: 'Grip');
    await see(tester, 'All 4');
  });
}

/// Part 7: the app lock with the real unlock window of Android. The journeys
/// themselves run without a lock, so this part shows the lock alone; its
/// fingers come from config/scripts/journeys.sh.
void realLock() {
  testWidgets('SEC-02 only the right finger opens the app lock', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: AppLock(
          unlock: (reason, {required tapped}) async {
            debugPrint('JOURNEYS: Android asks for the finger');
            final open = await unlock(reason, tapped: tapped);
            debugPrint('JOURNEYS: Android said $open');
            return open;
          },
          child: const Text('the private pages'),
        ),
      ),
    );
    expect(find.byType(LockPage), findsOne);
    expect(find.text('the private pages'), findsNothing);
    await until(
      tester,
      find.text('the private pages'),
      limit: const Duration(minutes: 5),
    );
    expect(find.byType(LockPage), findsNothing);
  });
}

/// The page stands still until journeys.sh has taken its picture.
Future<void> picture(WidgetTester tester, String name) async {
  debugPrint('JOURNEYS: picture $name');
  final clock = Stopwatch()..start();
  while (clock.elapsed < const Duration(seconds: 15)) {
    await rest(tester);
  }
}

/// An answer of the engine as it comes over the encrypted line: its head, sign
/// for sign, and its body, still packed. Both are kept for journeys.sh.
Future<(String, List<int>)> ask(String path, {bool packed = true}) async {
  final socket = await SecureSocket.connect(
    AppSettings.engineHost,
    ownPort,
    context: SecurityContext(withTrustedRoots: false)
      ..setTrustedCertificatesBytes(identity),
  );
  final wish = packed ? 'Accept-Encoding: gzip\r\n' : '';
  socket.write(
    'GET $path HTTP/1.1\r\nHost: ${AppSettings.engineHost}:$ownPort\r\n'
    'X-DKBT-Nonce: ${ownEngine.nonce}\r\n${wish}Connection: close\r\n\r\n',
  );
  final all = [for (final piece in await socket.toList()) ...piece];
  socket.destroy();
  final end = latin1.decode(all).indexOf('\r\n\r\n');
  final head = latin1.decode(all.sublist(0, end));
  final body = all.sublist(end + 4);
  final plain = head.contains('Content-Encoding: gzip')
      ? gzip.decode(body)
      : body;
  File('${data.path}/seen-answers.txt').writeAsStringSync(
    '=== GET $path, ${packed ? 'with' : 'without'} Accept-Encoding: gzip\n'
    '$head\n--- ${body.length} bytes came, ${plain.length} unpacked\n'
    '${plain.length < 2000 ? utf8.decode(plain) : ''}\n',
    mode: FileMode.append,
  );
  return (head, body);
}

Future<void> saveQuietly(String isin) async {
  final key = {'X-DKBT-Nonce': ownEngine.nonce};
  final found = await line.get(
    engineAddress(ownPort, '/watch/lookup?isin=$isin'),
    headers: key,
  );
  expect(found.statusCode, 200, reason: found.body);
  final saved = await line.post(
    engineAddress(ownPort, '/bonds'),
    headers: {
      ...key,
      'Content-Type': 'application/json',
      'Idempotency-Key':
          '00000000-0000-4000-8000-${'${many.indexOf(isin)}'.padLeft(12, '0')}',
    },
    body: jsonEncode({
      'isin': isin,
      'watchState': 'watching',
      'expectedYieldPercent': 9.65,
    }),
  );
  expect(saved.statusCode, 201, reason: saved.body);
}

const silent = 'NSE did not answer. Tap Sync again later.';

/// Part 8: NSE gives no file. The engine asks it again after 30 and 60 seconds.
void silentNse() {
  testWidgets('a Sync without NSE says so', (tester) async {
    websites(nse: 'silent');
    await openWatchlist(tester, apart: true);
    await saveBond(tester, fine);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await tapOn(tester, find.byIcon(Icons.sync));
    await until(tester, find.text(silent), limit: const Duration(minutes: 5));
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await picture(tester, 'nse-silent');
    final (_, body) = await ask('/sync', packed: false);
    final told = jsonDecode(utf8.decode(body)) as Map<String, dynamic>;
    expect(
      (told['nseSilent'], told['nseReading'], told['latestTradingDay']),
      (true, false, null),
    );
  });
}

/// Part 9: the next start, then a list that is long enough to be packed.
void packedList() {
  testWidgets('the silence of NSE is known after a start', (tester) async {
    websites(nse: 'silent');
    await openWatchlist(tester, apart: true);
    await see(tester, silent);
    await see(tester, 'EXAMPLE FINANCE LIMITED');
    await picture(tester, 'nse-silent-after-a-new-start');

    for (final isin in many) {
      await saveQuietly(isin);
    }
    const list = '/bonds?view=watching&limit=1000';
    final (head, body) = await ask(list);
    final (plainHead, plain) = await ask(list, packed: false);
    expect(head, startsWith('HTTP/1.1 200'));
    expect(head, contains('Content-Encoding: gzip'));
    expect(head, contains('Vary: Accept-Encoding'));
    expect(head, contains('Content-Length: ${body.length}'));
    expect(plainHead, isNot(contains('Content-Encoding')));
    expect(plainHead, contains('Content-Length: ${plain.length}'));
    expect(plain.length, greaterThan(8192));
    expect(body.length, lessThan(plain.length));
    expect(gzip.decode(body), plain);
  });
}

/// Part 10: the page with the list of part 9.
void longList() {
  testWidgets('the app shows the packed list', (tester) async {
    websites(nse: 'silent');
    await openWatchlist(tester, apart: true);
    await see(tester, 'All ${many.length + 1}');
    await picture(tester, 'packed-list');
    await reach(tester, find.text('EXAMPLE NUMBER 10 LIMITED'));
  });
}

/// Part 12: one website answers after a minute, every other one at once.
void slowWebsite() {
  testWidgets('FEAT009 XC48 TC208 one slow website does not hold the Fetch', (
    tester,
  ) async {
    websites(late: {'api.bseindia.com': 60});
    await openWatchlist(tester, apart: true);
    await tapOn(tester, add);
    await type(tester, isinBox, second);
    final clock = Stopwatch()..start();
    await tapOn(tester, fetch);
    await see(tester, 'Found');
    debugPrint('JOURNEYS: found after ${clock.elapsed}');
    // The rule is 5 seconds more; without it a Fetch goes on for 20.
    expect(clock.elapsed, greaterThan(const Duration(seconds: 5)));
    expect(clock.elapsed, lessThan(const Duration(seconds: 15)));
    await fill(tester, '9.65', 'GoldenPi');
    await tapOn(tester, save);
    await see(tester, 'Saved to Watchlist');
    await see(tester, 'EXAMPLE POWER LIMITED');
  });
}

/// Part 13: the website that named the kind of the bond is silent the second
/// time, and a later website has another word for it (issue 537).
void silentWebsite() {
  testWidgets('FEAT237 XC16 TC111 a silent website changes no saved fact', (
    tester,
  ) async {
    final kept = find.text('Corporate bond');
    final jumped = find.text('NCD');
    websites();
    await openWatchlist(tester, apart: true);
    await saveBond(tester, twoWords);
    await see(tester, 'EXAMPLE STEEL LIMITED');

    websites(silent: ['api.bondcentral.in']);
    await fetchBond(tester, twoWords);
    await see(tester, 'Found');
    await until(tester, kept);
    expect(jumped, findsNothing);
    await back(tester);
    await tapText(tester, 'EXAMPLE STEEL LIMITED');
    await until(tester, details);
    await until(tester, kept);
    expect(jumped, findsNothing);
  });
}

/// Part 14: another ISIN is typed while Fetch works, and no website answers.
void changedIsin() {
  testWidgets('FEAT009 XC20 TC187 a changed ISIN without an answer waits too', (
    tester,
  ) async {
    bool canFetch() => tester.widget<FilledButton>(fetch).onPressed != null;
    websites(line: 'down', late: {'all': 3});
    await openWatchlist(tester, apart: true);
    await fetchBond(tester, second);
    await see(tester, 'Checking');
    await type(tester, isinBox, third);
    expect(find.text('Checking'), findsOne, reason: 'typed during the Fetch');
    await until(tester, find.text('Checking'), gone: true);
    final clock = Stopwatch()..start();
    websites();
    while (!canFetch()) {
      expect(find.text('No answer'), findsNothing, reason: 'the other ISIN');
      expect(find.textContaining('websites down'), findsNothing);
      if (clock.elapsed > const Duration(seconds: 90)) fail('no end');
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(clock.elapsed, greaterThan(const Duration(seconds: 55)));
    await tapOn(tester, fetch);
    await see(tester, 'Found');
    await see(tester, 'EXAMPLE BANK LIMITED');
  });
}

Future<void> main() async {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  WidgetController.hitTestWarningShouldBeFatal = true;
  final support = await appFolder();
  data = ownFolder.isEmpty ? support : Directory('${support.path}/$ownFolder');
  final part = File('${data.path}/journey-part').readAsStringSync().trim();
  switch (part) {
    case '1':
      mainJourneys();
    case '2':
      withoutNetwork();
    case '3':
      closedDuringSave();
    case '4':
      afterRestart();
    case '5':
      afterUpdate();
    case '6':
      savedAfterUpdate();
    case '7':
      realLock();
    case '8':
      silentNse();
    case '9':
      packedList();
    case '10':
      longList();
    case '12':
      slowWebsite();
    case '13':
      silentWebsite();
    case '14':
      changedIsin();
    default:
      test('no journey', () => fail('unknown part $part'));
  }
}
