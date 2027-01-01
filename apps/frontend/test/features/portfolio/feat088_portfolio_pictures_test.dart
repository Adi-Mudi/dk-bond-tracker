// traces: FEAT-088, FEAT-095, FEAT-098
// The pages of the Portfolio beside their pictures, each on four phones.
@Tags(['pictures'])
library;

import 'dart:async';

import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter_test/flutter_test.dart';

import '../watchlist/feat242_pictures_test.dart'
    show expectPicture, loadAllFonts;
import 'feat033_name_in_question_test.dart' show askToLink;
import 'feat098_payment_sheet_test.dart' show openCell, type;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

typedef Show = Future<void> Function(WidgetTester tester);

void main() {
  setUpAll(loadAllFonts);

  Future<void> open(
    WidgetTester tester, [
    FakePortfolio? store,
    bool hidden = false,
    bool settle = true,
  ]) => openPortfolio(
    tester,
    store ?? FakePortfolio(),
    width: tester.view.physicalSize.width,
    letters: tester.platformDispatcher.textScaleFactor,
    hidden: hidden,
    settle: settle,
  );

  Future<void> bond(WidgetTester tester, String id) async {
    await open(tester);
    state(tester).read(portfolioPlaceProvider.notifier).openBond(id);
    await tester.pumpAndSettle();
  }

  Future<void> sheet(
    WidgetTester tester,
    String company,
    String month, {
    bool hidden = false,
  }) => openCell(
    tester,
    FakePortfolio(),
    company,
    month,
    hidden: hidden,
    width: tester.view.physicalSize.width,
    letters: tester.platformDispatcher.textScaleFactor,
  );

  final held = housing().company;
  final pages = <(String, Show)>[
    ('holdings', open),
    ('holdings_hidden', (t) => open(t, null, true)),
    ('holdings_empty', (t) => open(t, FakePortfolio([]))),
    (
      'holdings_loading',
      (t) => open(t, FakePortfolio()..wait = Completer<void>(), false, false),
    ),
    ('holdings_failed', (t) => open(t, FakePortfolio()..broken = true)),
    (
      'holdings_filter',
      (t) async {
        await open(t);
        await tapOn(t, find.byTooltip('Filter'));
      },
    ),
    ('bond_danger', (t) => bond(t, 'h1')),
    ('bond_matured', (t) => bond(t, 'h4')),
    ('bond_link_question', (t) => askToLink(t, open: () => bond(t, 'h2'))),
  ];
  final payouts = <(String, Show)>[
    (
      'payout_details',
      (t) async {
        await open(t);
        await openPayouts(t);
      },
    ),
  ];
  final payments = <(String, Show)>[
    ('payment_empty', (t) => sheet(t, held, 'Dec 2026')),
    (
      'payment_matched',
      (t) async {
        await sheet(t, held, 'Dec 2026');
        await tapOn(t, find.text('After TDS ₹\u00a0720'));
        await tapOn(t, find.text('On time'));
      },
    ),
    (
      'payment_question',
      (t) async {
        await sheet(t, held, 'Dec 2026');
        await tapOn(t, find.text('After TDS ₹\u00a0720'));
        await tapOn(t, find.text('On time'));
        await tapOn(t, find.text('Save payment'));
      },
    ),
    (
      'payment_needed',
      (t) async {
        await sheet(t, held, 'Dec 2026');
        await type(t, 'e.g. 720', '100720');
        await tapOn(t, find.text('Save payment'));
      },
    ),
    ('payment_saved', (t) => sheet(t, held, 'Nov 2026')),
    (
      'payment_early_exit',
      (t) async {
        await sheet(t, held, 'Dec 2026');
        await tapOn(t, find.textContaining('Interest after TDS  '));
        await tapOn(t, find.text('Early exit'));
      },
    ),
  ];
  for (final (name, show) in pages) {
    testWidgets(
      'FEAT088 TC55 the picture $name',
      (tester) => expectPicture(tester, name, () => show(tester)),
    );
  }
  for (final (name, show) in payouts) {
    testWidgets(
      'FEAT095 TC15 the picture $name',
      (tester) => expectPicture(tester, name, () => show(tester)),
    );
  }
  for (final (name, show) in payments) {
    testWidgets(
      'FEAT098 TC34 the picture $name',
      (tester) => expectPicture(tester, name, () => show(tester)),
    );
  }
}
