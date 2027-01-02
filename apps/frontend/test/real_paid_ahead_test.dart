// traces: FEAT-098
// A real case of the Developer with the real engine: a bond that pays each
// month; its December payout came in November, beside the normal one.
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'features/portfolio/portfolio_page.dart';
import 'real_engine.dart';

const company = 'Example Finance Limited';

void main() {
  LiveTestWidgetsFlutterBinding.ensureInitialized();
  final engine = RealEngine();
  late String finance;
  setUpAll(loadFonts);
  setUp(() async {
    await engine.start();
    finance = await engine.buyFinance(quantity: 100);
  });
  tearDown(engine.stop);

  /// Waits for the engine; nothing here waits for a fixed time.
  Future<void> see(WidgetTester tester, Finder what) async {
    final end = DateTime.now().add(const Duration(seconds: 20));
    while (what.evaluate().isEmpty && DateTime.now().isBefore(end)) {
      await tester.pump(const Duration(milliseconds: 20));
    }
    await tester.pumpAndSettle();
    expect(what, findsWidgets);
  }

  Finder text(String words) => find.text(words);

  /// The app is opened on this day.
  Future<void> openOn(WidgetTester tester, DateTime day) async {
    engine.setDay(day);
    await tester.pumpWidget(const SizedBox());
    await openPortfolio(tester, PortfolioStore(engine.api), on: day);
    await see(tester, text('Holdings 6'));
  }

  Future<void> card(WidgetTester tester, List<String> shown) async {
    await tester.scrollUntilVisible(
      text(company),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    for (final words in shown) {
      expect(
        find.descendant(
          of: find.ancestor(of: text(company), matching: find.byType(AppCard)),
          matching: text(words),
        ),
        findsOneWidget,
        reason: words,
      );
    }
  }

  Future<void> openMonth(WidgetTester tester, String month, String now) async {
    final handle = tester.ensureSemantics();
    await openPayouts(tester);
    await see(tester, text('Cashflow Matrix'));
    await see(tester, cell(company, month));
    expect(
      tester.getSemantics(cell(company, month).first).label,
      contains(now),
    );
    await tapCell(tester, company, month);
    handle.dispose();
  }

  Future<void> save(WidgetTester tester, String month) async {
    await tapOn(tester, text('Save payment'));
    await see(tester, text('Save ₹\u00a0712.50 for $month?'));
    await tester.tap(text('Save payment').last);
    await see(tester, find.textContaining('Payment saved'));
  }

  /// Chooses 20 November, [back] months before the day in the box.
  Future<void> cameOnThe20th(
    WidgetTester tester,
    Finder box, {
    int back = 0,
  }) async {
    await tapOn(tester, box);
    for (var i = 0; i < back; i++) {
      await tester.tap(find.byTooltip('Previous month'));
      await tester.pumpAndSettle();
    }
    await tester.tap(text('20'));
    await tester.tap(text('OK'));
    await tester.pumpAndSettle();
    expect(text('Scheduled 15 Dec 2026 · 25 days early'), findsOneWidget);
    await tapOn(tester, text('Other'));
  }

  /// No payout is missed any more, and the cell of December has its tick.
  Future<void> isPaidInDecember(WidgetTester tester) async {
    expect(
      find.descendant(
        of: find.ancestor(of: text(company), matching: find.byType(AppCard)),
        matching: text('Missed payout'),
      ),
      findsNothing,
    );
    await openMonth(tester, 'Dec 2026', '✓ ₹\u00a0712.50');
    await see(tester, text('20 Nov 2026'));
  }

  testWidgets('FEAT098 TC85 two payouts in November, the second is December', (
    tester,
  ) async {
    await openOn(tester, DateTime.utc(2026, 11, 20));
    await card(tester, ['MISSED PAYOUT', '15 Nov 2026']);
    await openMonth(tester, 'Nov 2026', 'Due');
    await see(tester, text('Edit Payment · Nov 2026'));
    await tapOn(tester, text('After TDS ₹\u00a0712.50'));
    await tapOn(tester, text('On time'));
    await save(tester, 'Nov 2026');

    await openOn(tester, DateTime.utc(2026, 11, 20));
    await card(tester, ['NEXT PAYOUT', '15 Dec 2026', 'On-going']);
    await openMonth(tester, 'Dec 2026', 'Scheduled');
    await see(tester, text('Expected payout · Dec 2026'));
    await tapOn(tester, text('I already got this payment'));
    expect(text('Scheduled 15 Dec 2026'), findsOneWidget);
    await tapOn(tester, text('After TDS ₹\u00a0712.50'));
    expect(text('Matched from amount'), findsOneWidget);
    await cameOnThe20th(tester, text('Choose, e.g. 15 Dec 2026'));
    await save(tester, 'Dec 2026');

    await openOn(tester, DateTime.utc(2026, 12, 16));
    await card(tester, ['NEXT PAYOUT', '15 Jan 2027', 'On-going']);
    await isPaidInDecember(tester);
    await openOn(tester, DateTime.utc(2027, 1, 10));
    await card(tester, ['NEXT PAYOUT', '15 Jan 2027', 'On-going']);
  });

  testWidgets('FEAT098 TC86 seen only in December, when the cell is Due', (
    tester,
  ) async {
    final store = PortfolioStore(engine.api);
    engine.setDay(DateTime.utc(2026, 12, 20));
    final november = ReceivedEntry(
      type: PaymentType.netInterest,
      amountMinor: 71250,
      tdsApplied: true,
      creditedOn: DateTime.utc(2026, 11, 15),
      remark: Remark.onTime,
    );
    expect(
      await store.save(
        finance,
        DateTime.utc(2026, 11),
        november,
        key: store.newKey(),
      ),
      isA<PaymentSaved>(),
    );
    await openOn(tester, DateTime.utc(2026, 12, 20));
    await card(tester, ['MISSED PAYOUT', '15 Dec 2026', 'Danger']);
    await openMonth(tester, 'Dec 2026', 'Due');
    await see(tester, text('Edit Payment · Dec 2026'));
    await tapOn(tester, text('After TDS ₹\u00a0712.50'));
    expect(text('Scheduled 15 Dec 2026 · on the day'), findsOneWidget);
    await cameOnThe20th(tester, text('15 Dec 2026').last, back: 1);
    await save(tester, 'Dec 2026');

    await openOn(tester, DateTime.utc(2026, 12, 20));
    await card(tester, ['NEXT PAYOUT', '15 Jan 2027', 'On-going']);
    await isPaidInDecember(tester);
  });
}
