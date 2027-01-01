// traces: FEAT-033, FEAT-088
// A company name inside a sentence has the letters of the sentence, also when
// the phone enlarges all letters.
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import '../watchlist/move_host.dart' as move;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

/// Opens the question before the bond gets a goal.
Future<void> askToLink(
  WidgetTester tester, {
  required Future<void> Function() open,
}) async {
  await open();
  await tapOn(tester, find.text('Attach to goal…'));
  await tapOn(tester, find.text('Child Education Fund').last);
  expect(find.text('Link to goal'), findsOneWidget);
}

/// How many times larger than written the letters stand on the screen.
double enlarged(WidgetTester tester, Finder text) {
  final letters = tester.renderObject<RenderParagraph>(text);
  return letters.textScaler.scale(10) /
      10 *
      letters.getTransformTo(null).getMaxScaleOnAxis();
}

void main() {
  setUpAll(loadFonts);

  for (final letters in [1.0, 1.15, 2.0]) {
    testWidgets('FEAT033 TC79 the name in the question, letters $letters', (
      tester,
    ) async {
      await move.openMove(tester, move.FakeMoves(), letters: letters);
      await move.fill(tester, on: DateTime.utc(2026, 12, 20));
      await move.tapMove(tester);
      final name = find.text('Example Finance Limited').last;
      expect(enlarged(tester, name), moreOrLessEquals(letters));
    });

    testWidgets('FEAT088 TC55 the name in Link to goal, letters $letters', (
      tester,
    ) async {
      final bond = energy();
      await askToLink(
        tester,
        open: () async {
          await openPortfolio(tester, FakePortfolio(), letters: letters);
          state(tester).read(portfolioPlaceProvider.notifier).openBond(bond.id);
          await tester.pumpAndSettle();
        },
      );
      final name = find.text(bond.company).last;
      expect(enlarged(tester, name), moreOrLessEquals(letters));
    });
  }
}
