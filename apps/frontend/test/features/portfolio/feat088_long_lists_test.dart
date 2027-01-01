// 1,000 bought bonds and 30 years of payments: only what is in sight is built.
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/holding_card.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';
import 'portfolio_page.dart';

ExampleBond _bond(String id, {required DateTime boughtOn}) => ExampleBond(
  id: id,
  company: 'Example $id Limited',
  isin: 'INE000S07086',
  agency: 'CRISIL',
  rating: 'A-',
  coupon: 960,
  faceValue: 1000,
  cycle: PayoutCycle.monthly,
  type: IssuerType.ncd,
  endsOn: DateTime.utc(2028, 10, 15),
  creditDay: 15,
  quantity: 100,
  boughtOn: boughtOn,
  broker: 'GoldenPi',
);

void main() {
  setUpAll(loadFonts);

  testWidgets('FEAT088 TC93 of 1,000 bonds only those in sight are built', (
    tester,
  ) async {
    await openPortfolio(
      tester,
      FakePortfolio([
        for (var at = 0; at < 1000; at++)
          _bond('b$at', boughtOn: DateTime.utc(2026, 8, 10)),
      ]),
    );
    final built = find.byType(HoldingCard, skipOffstage: false);
    expect(built.evaluate().length, inInclusiveRange(2, 10));
    await tester.fling(
      find.byType(HoldingCard).first,
      const Offset(0, -400),
      9000,
    );
    await tester.pumpAndSettle();
    expect(built.evaluate().length, lessThan(12));
  });

  testWidgets('FEAT088 TC93 of 348 payments a bond first shows four', (
    tester,
  ) async {
    final old = _bond('old', boughtOn: DateTime.utc(1999, 12));
    expect(old.lines.length, greaterThan(300));
    await openPortfolio(tester, FakePortfolio([old]));
    state(tester).read(portfolioPlaceProvider.notifier).openBond(old.id);
    await tester.pumpAndSettle();
    final lines = find.byType(OpenBox, skipOffstage: false);
    expect(lines.evaluate().length, lessThanOrEqualTo(4));
  });
}
