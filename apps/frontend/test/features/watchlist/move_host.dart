// The form of Move to Portfolio beside a Watchlist, as the app will hold it:
// the page is reached from nowhere until the wiring, so the ways out are here.
import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/watchlist/data/repositories/move_store.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/widgets/move_bond.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'watchlist_fake.dart';

final today = DateTime.utc(2026, 12, 30);

/// Noon of that day in India.
final now = DateTime.utc(2026, 12, 30, 6, 30);

SavedBond entry(
  String id, {
  String company = 'Example Finance Limited',
  String isin = 'INE000X01234',
  double? expectedYield = 9.75,
  String? broker = 'Grip',
  String cycle = 'monthly',
  int? creditDay = 15,
  int faceValue = 100000,
  DateTime? end,
  OwnValues own = OwnValues.none,
}) => SavedBond(
  id: id,
  site: BondFacts(
    isin: isin,
    company: company,
    couponPercent: 9.5,
    faceValueMinor: faceValue,
    payoutCycle: cycle,
    creditDay: creditDay,
    maturityDate: end ?? DateTime.utc(2029, 3, 31),
  ),
  own: own,
  input: OwnerInput(expectedYield: expectedYield, broker: broker),
);

SavedBond atGrip() => entry('grip');
SavedBond atZerodha() => entry('zerodha', broker: 'Zerodha-Kite');
SavedBond power() => entry(
  'power',
  company: 'Example Power Limited',
  isin: 'INE000Y07019',
  broker: null,
  creditDay: null,
);
SavedBond infra() => entry(
  'infra',
  company: 'Example Infra Limited',
  isin: 'INE000Z07016',
  cycle: 'atMaturity',
  creditDay: null,
);

/// Ended on 30 Nov 2026, paid once a year.
SavedBond old() => entry(
  'old',
  company: 'Example Old Limited',
  isin: 'INE000W07013',
  cycle: 'annual',
  creditDay: 30,
  end: DateTime.utc(2026, 11, 30),
);

OpenGoal goal(
  String id, {
  String name = 'Child Education Fund',
  int from = 2026,
  int to = 2028,
}) => OpenGoal(
  id: id,
  name: name,
  from: DateTime.utc(from, 7),
  to: DateTime.utc(to, 10, 31),
);

typedef SentMove = ({String id, BondMove move, String key});

/// Stands in for the engine: it pays every month, or once for an old bond.
class FakeMoves implements MoveRepository {
  List<OpenGoal> goals = [];
  List<MoveOutcome> outcomes = [const Moved()];
  int maximum = 10500000;

  /// Entries that were moved or removed meanwhile.
  final gone = <String>{};
  var isBroken = false;
  Future<void> Function()? hold;

  /// Payouts of these months are not in the list after a Sync.
  final away = <String>{};

  final asked = <PayoutCall>[];
  final sent = <SentMove>[];
  var goalReads = 0;

  @override
  Future<OldPayouts> oldPayouts(
    String bondId, {
    required DateTime boughtOn,
    required int quantity,
    int? creditDay,
  }) async {
    asked.add((id: bondId, quantity: quantity, creditDay: creditDay));
    if (hold case final hold?) await hold();
    if (gone.contains(bondId)) throw const EntryGone();
    if (isBroken) throw const WatchlistFault();
    return (
      payouts: [
        for (final (at, one)
            in (bondId == 'old'
                    ? [_last(quantity)]
                    : _months(boughtOn, quantity, creditDay ?? 15))
                .indexed)
          if (!away.contains(one.month))
            OldPayout(
              number: at + 1,
              month: one.month,
              on: one.on,
              grossMinor: one.grossMinor,
              netMinor: one.netMinor,
              principalMinor: one.principalMinor,
            ),
      ],
      maximumMinor: maximum,
    );
  }

  static OldPayout _last(int quantity) => OldPayout(
    number: 1,
    month: '2026-11',
    on: DateTime.utc(2026, 11, 30),
    grossMinor: quantity * 9000,
    netMinor: quantity * 108100,
    principalMinor: quantity * 100000,
  );

  static List<OldPayout> _months(DateTime boughtOn, int quantity, int day) {
    // 9.50 percent of ₹ 1,000 a year, half up; a tenth of it is TDS.
    final gross = (quantity * 9500 * 2 + 12) ~/ 24;
    final net = gross - (gross + 5) ~/ 10;
    return [
      for (
        var on = DateTime.utc(boughtOn.year, boughtOn.month, day);
        on.isBefore(today);
        on = DateTime.utc(on.year, on.month + 1, day)
      )
        if (on.isAfter(boughtOn))
          OldPayout(
            number: 0,
            month: '${on.year}-${'${on.month}'.padLeft(2, '0')}',
            on: on,
            grossMinor: gross,
            netMinor: net,
            principalMinor: 0,
          ),
    ];
  }

  @override
  Future<List<OpenGoal>> openGoals() async {
    goalReads++;
    if (isBroken) throw const WatchlistFault();
    return goals;
  }

  @override
  Future<MoveOutcome> move(
    String bondId,
    BondMove move, {
    required String key,
  }) async {
    sent.add((id: bondId, move: move, key: key));
    if (hold case final hold?) await hold();
    return outcomes.length > 1 ? outcomes.removeAt(0) : outcomes.first;
  }
}

typedef PayoutCall = ({String id, int quantity, int? creditDay});

/// Where the form led to.
class WaysOut {
  var moved = 0;
  var goals = 0;
  var back = 0;
}

/// Which entry is open; null shows an empty place.
final openEntry = ValueNotifier<String?>(null);

Future<void> loadFonts() async {
  for (final (family, file) in [
    ('Inter', 'Inter'),
    ('JetBrains Mono', 'JetBrainsMono'),
  ]) {
    final font = FontLoader(family)
      ..addFont(rootBundle.load('assets/fonts/$file.ttf'));
    await font.load();
  }
}

Future<WaysOut> openMove(
  WidgetTester tester,
  FakeMoves moves, {
  FakeWatchlist? watchlist,
  String id = 'grip',
  List<SavedBond>? bonds,
  bool hidden = false,
  double width = 412,
  double letters = 1,
}) async {
  tester.view.physicalSize = Size(width, 915);
  tester.view.devicePixelRatio = 1;
  tester.platformDispatcher.textScaleFactorTestValue = letters;
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  final ways = WaysOut();
  final list = watchlist ?? FakeWatchlist();
  for (final bond
      in bonds ?? [atGrip(), atZerodha(), power(), infra(), old()]) {
    list.stored[bond.id] = bond;
  }
  openEntry.value = id;
  var key = 0;
  await tester.pumpWidget(
    StateScope(
      overrides: [
        watchlistRepositoryProvider.overrideWithValue(list),
        moveRepositoryProvider.overrideWithValue(moves),
        nowProvider.overrideWithValue(() => now),
        newKeyProvider.overrideWithValue(() => 'key ${++key}'),
      ],
      child: MaterialApp(
        debugShowCheckedModeBanner: false,
        theme: appTheme,
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: Scaffold(body: SafeArea(child: _Host(ways))),
      ),
    ),
  );
  if (!hidden) state(tester).read(frameProvider.notifier).toggleAmounts();
  await tester.pumpAndSettle();
  return ways;
}

class _Host extends ReadingWidget {
  const _Host(this.ways);

  final WaysOut ways;

  @override
  Widget build(BuildContext context, StateReader ref) => ValueListenableBuilder(
    valueListenable: openEntry,
    builder: (context, id, _) => Column(
      children: [
        Expanded(
          child: id == null
              ? const SizedBox.expand()
              : MoveBond(
                  id,
                  key: ValueKey(id),
                  onMoved: () {
                    ways.moved++;
                    openEntry.value = null;
                  },
                  onGoals: () {
                    ways.goals++;
                    openEntry.value = null;
                  },
                  onBack: () {
                    ways.back++;
                    openEntry.value = null;
                  },
                ),
        ),
        if (ref.watch(toastProvider) case final toast?) Text(toast.text),
      ],
    ),
  );
}

/// The state behind the page.
StateBox state(WidgetTester tester) => StateScope.containerOf(
  tester.element(find.byType(Navigator).first),
  listen: false,
);

/// The field with this name for a screen reader.
Finder box(String name) => find.descendant(
  of: find.byWidgetPredicate(
    (one) => one is Semantics && one.properties.label == name,
  ),
  matching: find.byType(TextField),
);

Future<void> tapOn(WidgetTester tester, Finder what) async {
  await Scrollable.ensureVisible(tester.element(what), alignment: 0.5);
  await tester.pumpAndSettle();
  await tester.tap(what);
  await tester.pumpAndSettle();
}

Future<void> type(WidgetTester tester, String name, String text) async {
  await tester.ensureVisible(box(name));
  await tester.enterText(box(name), text);
  await tester.pumpAndSettle();
}

/// Leaves the box that is active.
Future<void> leave(WidgetTester tester) async {
  FocusManager.instance.primaryFocus?.unfocus();
  await tester.pumpAndSettle();
}

/// Types a day into the calendar.
Future<void> buyOn(WidgetTester tester, DateTime day) async {
  await tapOn(tester, dayBox);
  await tester.tap(find.byTooltip('Switch to input'));
  await tester.pumpAndSettle();
  await tester.enterText(
    find.descendant(
      of: find.byType(DatePickerDialog),
      matching: find.byType(TextField),
    ),
    '${day.month}/${day.day}/${day.year}',
  );
  await tester.tap(find.text('OK'));
  await tester.pumpAndSettle();
}

final tenth = DateTime.utc(2026, 1, 10);

Future<void> fill(
  WidgetTester tester, {
  String quantity = '100',
  String amount = '100000',
  DateTime? on,
  String broker = 'Grip',
}) async {
  await type(tester, 'Purchased Quantity', quantity);
  await type(tester, 'Invested Amount', amount);
  await buyOn(tester, on ?? tenth);
  await type(tester, 'Demat / Broker Ref', broker);
  await leave(tester);
}

final Finder moveButton = find.widgetWithText(
  FilledButton,
  'Move to Portfolio',
);

/// Opens the question or the list.
Future<void> tapMove(WidgetTester tester) => tapOn(tester, moveButton);

/// The box that opens the calendar.
final Finder dayBox = find.byWidgetPredicate(
  (one) =>
      one is Semantics &&
      one.properties.label == 'Purchase Date' &&
      (one.properties.button ?? false),
);
