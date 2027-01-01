// Without the letters of the app: thin lines of a small picture look lighter
// than they are.
import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';
import 'portfolio_page.dart';

void main() {
  testWidgets('FEAT088 TC56 the payout cycle is orange as on the page', (
    tester,
  ) async {
    await openPortfolio(tester, FakePortfolio());
    final name = find.text('Monthly').first;
    final box = tester.widget<Container>(
      find.ancestor(of: name, matching: find.byType(Container)).first,
    );
    expect((box.decoration! as BoxDecoration).color, AppColor.cycleSoft);
    expect(tester.widget<Text>(name).style!.color, AppColor.cycle);
    expect(AppColor.cycleSoft, const Color(0xFFFFE1C7));
    expect(AppColor.cycle, const Color(0xFF8A3B00));
  });

  testWidgets('FEAT088 TC56 FEAT092 every text has enough contrast', (
    tester,
  ) async {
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
}
