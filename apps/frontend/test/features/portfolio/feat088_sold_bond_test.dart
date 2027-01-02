// A bond that was sold, from the answer of the engine to the card: its last
// payout is the sale, also when a payout with a later planned day came before.
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../core/network/contract_engine.dart';
import 'portfolio_page.dart';

const _company = 'Example Housing Finance Ltd';

void main() {
  setUpAll(loadFonts);

  for (final (name, credited, sold, tapped) in [
    ('before the planned day', 3, 5, 12),
    ('on the day of the payout', 15, 15, 12),
    ('in a later free month', 3, 5, 15),
  ]) {
    testWidgets('FEAT088 TC96 sold $name', (tester) async {
      final engine = ContractEngine();
      final store = PortfolioStore(engine.api());
      final december = DateTime.utc(2026, 12);
      await store.save(
        'h1',
        december,
        ReceivedEntry(
          type: PaymentType.netInterest,
          amountMinor: 72000,
          tdsApplied: true,
          creditedOn: DateTime.utc(2026, 12, credited),
          remark: Remark.onTime,
        ),
        key: store.newKey(),
      );
      await store.save(
        'h1',
        DateTime.utc(2026, tapped),
        ExitEntry(
          EarlyExit(
            on: DateTime.utc(2026, 12, sold),
            proceedsMinor: 9912300,
            reason: ExitReason.marketSale,
            remark: 'sold',
          ),
        ),
        key: store.newKey(),
      );

      await openPortfolio(tester, store);
      await tester.scrollUntilVisible(
        find.text(_company),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      expect(find.text('LAST PAYOUT'), findsOneWidget);
      expect(find.text('$sold Dec 2026'), findsOneWidget);

      await openBond(tester, _company);
      await tester.scrollUntilVisible(
        find.text('Paid ₹\u00a099,123'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      // The sale is the first line of Payments, the payout the second one.
      final sale = tester.getTopLeft(find.text('Paid ₹\u00a099,123')).dy;
      expect(
        sale,
        lessThan(tester.getTopLeft(find.text('Paid ₹\u00a0720').first).dy),
      );
      expect(
        tester.getTopLeft(find.text('$sold Dec 2026').first).dy,
        lessThanOrEqualTo(sale + 2),
      );
    });
  }

  testWidgets('FEAT088 TC98 a missed payout comes before the sale', (
    tester,
  ) async {
    final store = PortfolioStore(ContractEngine().api());
    await store.save(
      'h1',
      DateTime.utc(2027),
      ExitEntry(
        EarlyExit(
          on: DateTime.utc(2026, 12, 20),
          proceedsMinor: 9912300,
          reason: ExitReason.marketSale,
          remark: 'sold',
        ),
      ),
      key: store.newKey(),
    );
    await openPortfolio(tester, store);
    await tester.scrollUntilVisible(
      find.text(_company),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('MISSED PAYOUT'), findsOneWidget);
    expect(find.text('15 Dec 2026'), findsOneWidget);
    expect(find.text('20 Dec 2026'), findsNothing);
  });
}
