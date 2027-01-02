// traces: FEAT-088, FEAT-098
// The card of a bond that was sold early, with the real engine: it shows the
// day of the sale and never the planned payout of that month.

import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:app/features/portfolio/presentation/widgets/holding_card.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'real_engine.dart';

void main() {
  final engine = RealEngine();

  /// Sold on 5 November, before the payout of the 15th.
  Future<HeldBond> soldEarly() async {
    final finance = await engine.buyFinance(quantity: 10);
    final store = PortfolioStore(engine.api);
    final november = DateTime.utc(2026, 11);
    final planned = (await store.payment(finance, november)).planned;
    expect(planned?.day, DateTime.utc(2026, 11, 15));
    final sale = ExitEntry(
      EarlyExit(
        on: DateTime.utc(2026, 11, 5),
        proceedsMinor: 990000,
        reason: ExitReason.marketSale,
        remark: 'sold',
      ),
    );
    expect(
      await store.save(finance, november, sale, key: store.newKey()),
      isA<PaymentSaved>(),
    );
    return (await store.holdings()).firstWhere((one) => one.id == finance);
  }

  testWidgets('FEAT088 TC97 a bond sold early shows the day of its sale', (
    tester,
  ) async {
    await tester.runAsync(engine.start);
    addTearDown(() => tester.runAsync(engine.stop));
    final bond = (await tester.runAsync(soldEarly))!;
    await tester.pumpWidget(
      MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: Material(
          child: HoldingCard(
            bond,
            money: const Money(isHidden: false),
            onOpen: () {},
          ),
        ),
      ),
    );
    expect(find.text('LAST PAYOUT'), findsOneWidget);
    expect(find.text('5 Nov 2026'), findsOneWidget);
    expect(find.text('15 Nov 2026'), findsNothing);
  });
}
