import 'dart:convert';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/features/goals/data/repositories/goals_store.dart';
import 'package:app/features/goals/presentation/pages/goals_page.dart';
import 'package:app/features/goals/presentation/state/goals_place.dart';
import 'package:app/features/goals/presentation/state/goals_reading.dart';
import 'package:app/features/goals/presentation/widgets/goal_list.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'goals_fake.dart';

/// A goal name of 119 letters.
const longName =
    'A very long name of a goal that the owner typed, for the children and '
    'their children, with a house by the sea and more';

/// What the page asked the app for.
class Asked {
  final List<String> bonds = [];
  int portfolio = 0;
  int sync = 0;
  int backToMove = 0;
  final List<String> made = [];
}

/// The Goals tab in the frame of the app, as the router will hold it.
class GoalsHost extends ReadingWidget {
  const GoalsHost(this.asked, {this.move = false, this.seen = true, super.key});

  final Asked asked;
  final bool move;

  /// False: another tab is open.
  final bool seen;

  static const _add = GoalsAdd();

  @override
  Widget build(BuildContext context, StateReader ref) => AppFrame(
    state: ref.watch(frameProvider),
    selected: AppRoute.menu.indexOf('/goals'),
    onSelect: (_) => _add.close(ref),
    onToggleAmounts: ref.read(frameProvider.notifier).toggleAmounts,
    onAlerts: () {},
    onSearch: () {},
    onSync: () => asked.sync++,
    onAdd: _add.isOpen(ref) ? null : () => _add.open(ref),
    addName: AppLocalizations.of(context).goalNew,
    child: TickerMode(
      enabled: seen,
      child: GoalsPage(
        onBond: asked.bonds.add,
        onPortfolio: () => asked.portfolio++,
        onSync: () => asked.sync++,
        move: move
            ? (onBack: () => asked.backToMove++, onSaved: asked.made.add)
            : null,
      ),
    ),
  );
}

/// Starts the tab on a phone of 412 x 915 with the amounts shown.
Future<Asked> openGoals(
  WidgetTester tester,
  FakeGoals store, {
  double width = 412,
  double height = 915,
  double letters = 1,
  bool hidden = false,
  bool move = false,
  bool settle = true,
}) async {
  tester.view
    ..devicePixelRatio = 1
    ..physicalSize = Size(width, height);
  tester.platformDispatcher.textScaleFactorTestValue = letters;
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  final asked = Asked();
  await showHost(tester, store, GoalsHost(asked, move: move));
  if (!hidden) stateOf(tester).read(frameProvider.notifier).toggleAmounts();
  settle ? await tester.pumpAndSettle() : await tester.pump();
  return asked;
}

Future<void> showHost(WidgetTester tester, FakeGoals store, Widget host) =>
    tester.pumpWidget(
      StateScope(
        overrides: [
          goalsRepositoryProvider.overrideWithValue(store),
          goalsClockProvider.overrideWithValue(exampleDay),
        ],
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: appTheme,
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: host,
        ),
      ),
    );

StateBox stateOf(WidgetTester tester) =>
    StateScope.containerOf(tester.element(find.byType(GoalsPage)));

Future<void> tapOn(WidgetTester tester, Finder what) async {
  await tester.ensureVisible(what);
  await tester.pumpAndSettle();
  await tester.tap(what);
  await tester.pumpAndSettle();
}

Future<void> openGoal(WidgetTester tester, String name) =>
    tapOn(tester, cardOf(name));

Finder cardOf(String name) =>
    find.ancestor(of: find.text(name), matching: find.byType(GoalCard));

/// The letters of the app, as wide as on the phone.
Future<void> loadFonts() async {
  final list = await rootBundle.loadString('FontManifest.json');
  for (final font in (jsonDecode(list) as List).cast<Map<String, Object?>>()) {
    final loader = FontLoader(font['family']! as String);
    for (final file in (font['fonts']! as List).cast<Map<String, Object?>>()) {
      loader.addFont(rootBundle.load(file['asset']! as String));
    }
    await loader.load();
  }
}
