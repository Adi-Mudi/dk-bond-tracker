// Long names, large letters and narrow phones: nothing is cut, every sign can
// be tapped, every text can be read.
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat098_payment_sheet_test.dart' show openCell, type;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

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

/// Walks down the whole page; a text that does not fit is an exception.
Future<void> walk(WidgetTester tester) async {
  final areas = find.byWidgetPredicate(
    (one) => one is Scrollable && one.axisDirection == AxisDirection.down,
  );
  for (var turn = 0; turn < 40; turn++) {
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    expect(tester.takeException(), isNull);
    final position = tester.stateList<ScrollableState>(areas).last.position;
    if (position.extentAfter == 0) return;
    position.jumpTo((position.pixels + 400).clamp(0, position.maxScrollExtent));
    await tester.pumpAndSettle();
  }
}

void main() {
  setUpAll(loadFonts);

  for (final (width, letters) in const [
    (412.0, 1.0),
    (360.0, 1.0),
    (360.0, 2.0),
    (320.0, 2.0),
  ]) {
    FakePortfolio store() => FakePortfolio([longName(), ...fiveHeld().skip(1)]);

    testWidgets('FEAT092 Holdings at $width, letters $letters', (tester) async {
      final handle = tester.ensureSemantics();
      await openPortfolio(tester, store(), width: width, letters: letters);
      await walk(tester);
      handle.dispose();
    });

    testWidgets('FEAT092 the filter at $width, letters $letters', (
      tester,
    ) async {
      final handle = tester.ensureSemantics();
      await openPortfolio(tester, store(), width: width, letters: letters);
      await tapOn(tester, find.byTooltip('Filter'));
      await walk(tester);
      handle.dispose();
    });

    testWidgets('FEAT100 the bond page at $width, letters $letters', (
      tester,
    ) async {
      final handle = tester.ensureSemantics();
      await openPortfolio(tester, store(), width: width, letters: letters);
      for (final id in ['long', 'h2', 'h5']) {
        state(tester).read(portfolioPlaceProvider.notifier).openBond(id);
        await tester.pumpAndSettle();
        await walk(tester);
      }
      handle.dispose();
    });

    testWidgets('FEAT095 Payout Details at $width, letters $letters', (
      tester,
    ) async {
      await openPortfolio(tester, store(), width: width, letters: letters);
      await openPayouts(tester);
      await walk(tester);
    });

    testWidgets('FEAT105 the payment sheet at $width, letters $letters', (
      tester,
    ) async {
      final held = store();
      await openCell(
        tester,
        held,
        longName().company,
        'Dec 2026',
        width: width,
        letters: letters,
      );
      final handle = tester.ensureSemantics();
      await type(tester, 'e.g. 720', '100720');
      await tapOn(tester, find.text('Save payment'));
      await walk(tester);
      handle.dispose();
    });

    testWidgets('FEAT085 the empty page at $width, letters $letters', (
      tester,
    ) async {
      final handle = tester.ensureSemantics();
      await openPortfolio(
        tester,
        FakePortfolio([]),
        width: width,
        letters: letters,
      );
      await walk(tester);
      handle.dispose();
    });
  }

  testWidgets('FEAT092 every text has enough contrast', (tester) async {
    final handle = tester.ensureSemantics();
    await openPortfolio(tester, FakePortfolio());
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await openPayouts(tester);
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    for (final id in ['h1', 'h4', 'h5']) {
      state(tester).read(portfolioPlaceProvider.notifier).openBond(id);
      await tester.pumpAndSettle();
      await expectLater(tester, meetsGuideline(textContrastGuideline));
    }
    handle.dispose();
  });

  testWidgets('FEAT092 the TOP button comes after one screen', (tester) async {
    await openPortfolio(tester, FakePortfolio());
    state(tester).read(portfolioPlaceProvider.notifier).openBond('h1');
    await tester.pumpAndSettle();
    expect(find.text('↑ TOP'), findsNothing);
    await tester.drag(find.byType(ListView), const Offset(0, -1200));
    await tester.pumpAndSettle();
    await tester.tap(find.text('↑ TOP'));
    await tester.pumpAndSettle();
    expect(find.text('↑ TOP'), findsNothing);
  });
}
