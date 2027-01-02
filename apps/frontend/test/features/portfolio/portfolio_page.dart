// Opens the pages of the Portfolio inside the frame of the app.
import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:app/features/portfolio/presentation/pages/portfolio_page.dart';
import 'package:app/features/portfolio/presentation/state/today.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';

/// The letters of the app; the ones of a test are wider.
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

/// Where the page asked to go.
final List<String> asked = [];

Future<void> openPortfolio(
  WidgetTester tester,
  PortfolioRepository store, {
  DateTime? on,
  bool hidden = false,
  double width = 412,
  double letters = 1,
  bool settle = true,
}) async {
  asked.clear();
  tester.view.physicalSize = Size(width, 915);
  tester.view.devicePixelRatio = 1;
  tester.platformDispatcher.textScaleFactorTestValue = letters;
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  final router = createRouter({
    for (final path in [...AppRoute.menu, ...AppRoute.more])
      path: (context) => const SizedBox.expand(),
    '/portfolio': (context) => PortfolioPage(
      onAddBond: () => asked.add('add'),
      onWatchlist: () => asked.add('watchlist'),
      onGoals: () => asked.add('goals'),
      onGoal: (id) => asked.add('goal $id'),
      onSync: () => asked.add('sync'),
    ),
  });
  addTearDown(router.dispose);
  await tester.pumpWidget(
    StateScope(
      overrides: [
        portfolioRepositoryProvider.overrideWithValue(store),
        todayProvider.overrideWithValue(() => on ?? today),
      ],
      child: MaterialApp.router(
        debugShowCheckedModeBanner: false,
        theme: appTheme,
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        routerConfig: router,
      ),
    ),
  );
  await tester.pumpAndSettle();
  if (!hidden) {
    state(tester).read(frameProvider.notifier).toggleAmounts();
  }
  await tester.tap(find.text('Portfolio'));
  settle ? await tester.pumpAndSettle() : await tester.pump();
}

/// The state behind the page.
StateBox state(WidgetTester tester) => StateScope.containerOf(
  tester.element(find.byType(Navigator).first),
  listen: false,
);

/// Brings something into view and taps it.
Future<void> tapOn(WidgetTester tester, Finder what) async {
  // In the middle, so that what stands above it stays too.
  await Scrollable.ensureVisible(tester.element(what), alignment: 0.5);
  await tester.pumpAndSettle();
  await tester.tap(what);
  await tester.pumpAndSettle();
}

Future<void> openBond(WidgetTester tester, String company) =>
    tapOn(tester, find.text(company));

Future<void> openPayouts(WidgetTester tester) =>
    tapOn(tester, find.text('Payout Details'));

/// The cell of a bond in a month, by what a screen reader says.
Finder cell(String company, String month) =>
    find.bySemanticsLabel(RegExp('^$company, $month(\n|\$)'));

/// Brings a cell beside the names, which stay on top, and taps it.
Future<void> tapCell(WidgetTester tester, String company, String month) async {
  final what = cell(company, month);
  await tester.ensureVisible(what);
  await tester.pumpAndSettle();
  final months = tester
      .state<ScrollableState>(
        find.byWidgetPredicate(
          (one) =>
              one is Scrollable && one.axisDirection == AxisDirection.right,
        ),
      )
      .position;
  months.jumpTo((months.pixels - 190).clamp(0, months.maxScrollExtent));
  await tester.pumpAndSettle();
  await tester.tap(what);
  await tester.pumpAndSettle();
}

/// What is copied, and nothing else of the phone.
List<String> watchCopies(WidgetTester tester) {
  final copies = <String>[];
  tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
    SystemChannels.platform,
    (call) async {
      if (call.method == 'Clipboard.setData') {
        copies.add((call.arguments as Map)['text'] as String);
      }
      return null;
    },
  );
  addTearDown(
    () => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      SystemChannels.platform,
      null,
    ),
  );
  return copies;
}

/// The long names no phone has room for.
ExampleBond longName() => ExampleBond(
  id: 'long',
  company:
      'Example Infrastructure Development and Housing Finance Corporation '
      'of Southern India Private Limited',
  isin: 'INE000S07086',
  agency: 'India Ratings',
  rating: 'AAA(CE)',
  coupon: 960,
  faceValue: 1000,
  cycle: housing().cycle,
  type: housing().type,
  endsOn: DateTime.utc(2028, 10, 15),
  creditDay: 15,
  quantity: 100,
  boughtOn: DateTime.utc(2026, 8, 10),
  broker: 'GoldenPi',
  ref: 'Demat 1203 4500 0123 4567 of the second account of the family',
  goal: 'g1',
  missed: 1,
);
