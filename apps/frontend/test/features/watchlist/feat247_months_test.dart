import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/payout_box.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, noPlan, ok, openAddForm;
import 'feat022_ledger_test.dart' show openLedger;
import 'feat034_details_test.dart' as details show saved;
import 'feat242_own_values_test.dart' show choose, tapOn, typeOwn;
import 'watchlist_fake.dart';

const later =
    'Months left and next interest show here, when Payout Cycle and '
    'Maturity Date are filled in.';

void main() {
  Future<void> show(WidgetTester tester, Widget child) => tester.pumpWidget(
    MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      home: Scaffold(body: child),
    ),
  );

  Color? tag(WidgetTester tester, String text) =>
      tester.widget<Text>(find.text(text)).style?.color;

  testWidgets('FEAT247 AC1 TC31 the tag: months, days, today, no end', (
    tester,
  ) async {
    for (final (plan, text, color) in [
      (const PayoutPlan(monthsLeft: 39), '39 months left', AppColor.months),
      (const PayoutPlan(monthsLeft: 1), '1 month left', AppColor.months),
      (
        const PayoutPlan(monthsLeft: 2, endsSoon: true),
        '2 months left',
        AppColor.warning,
      ),
      (
        const PayoutPlan(monthsLeft: 0, daysLeft: 18, endsSoon: true),
        '18 days left',
        AppColor.warning,
      ),
      (
        const PayoutPlan(monthsLeft: 0, daysLeft: 1, endsSoon: true),
        '1 day left',
        AppColor.warning,
      ),
      (
        const PayoutPlan(monthsLeft: 0, daysLeft: 0, endsSoon: true),
        'Ends today',
        AppColor.warning,
      ),
      (const PayoutPlan(noEndDate: true), 'No end date', AppColor.error),
    ]) {
      await show(tester, MonthsTag(plan));
      expect(tag(tester, text), color, reason: text);
    }
    await show(tester, const MonthsTag(PayoutPlan(ended: true)));
    expect(find.byType(Text), findsNothing);
  });

  testWidgets('FEAT247 AC2 TC32 the payout box in every state', (tester) async {
    final next = DateTime.utc(2026, 12, 31);
    for (final (plan, cycle, rows) in [
      (
        PayoutPlan(monthsLeft: 27, paymentsLeft: 28, nextInterest: next),
        'monthly',
        [
          '27 months left',
          '28 interest payments left',
          'Next interest: 31 Dec 2026',
        ],
      ),
      (
        PayoutPlan(
          monthsLeft: 0,
          daysLeft: 4,
          paymentsLeft: 1,
          nextInterest: next,
          nextInterestEstimated: true,
        ),
        'monthly',
        [
          '4 days left',
          '1 interest payment left',
          'Next interest: 31 Dec 2026 (estimated)',
        ],
      ),
      (
        PayoutPlan(
          monthsLeft: 39,
          paymentsLeft: 1,
          nextInterest: next,
          end: DateTime.utc(2030, 3, 14),
        ),
        'atMaturity',
        [
          '39 months left',
          'No interest until maturity',
          'Paid once: 14 Mar 2030',
        ],
      ),
      (
        PayoutPlan(noEndDate: true, nextInterest: next),
        'annual',
        ['No end date', 'Interest every year', 'Next interest: 31 Dec 2026'],
      ),
      (
        PayoutPlan(ended: true, end: DateTime.utc(2024, 3, 14)),
        'annual',
        ['Ended on 14 Mar 2024. No interest is left.'],
      ),
      (
        const PayoutPlan(monthsLeft: 12, paymentsLeft: 0),
        'annual',
        ['12 months left', 'This bond pays no interest.'],
      ),
      (const PayoutPlan(), null, [later]),
      (null, null, [later]),
    ]) {
      await show(tester, PayoutBox(plan, payoutCycle: cycle));
      await tester.pumpAndSettle();
      final texts = [
        for (final one in tester.widgetList<Text>(find.byType(Text)))
          (one.data ?? one.textSpan!.toPlainText(includePlaceholders: false))
              .trim(),
      ];
      expect(texts, rows);
    }
  });

  testWidgets('FEAT247 AC2 TC36 zero coupon: the same two orange lines', (
    tester,
  ) async {
    final plan = PayoutPlan(monthsLeft: 21, end: DateTime.utc(2028, 9, 30));
    await show(tester, PayoutBox(plan, payoutCycle: 'annual', noCoupon: true));
    for (final line in [
      'No interest until maturity',
      'Paid once: 30 Sep 2028',
    ]) {
      expect(tag(tester, line), AppColor.warning, reason: line);
    }
    expect(find.byType(Icon), findsNothing);
  });

  testWidgets('FEAT247 AC3 TC33 the form follows live', (tester) async {
    final list = FakeWatchlist()
      ..counts = (question) =>
          PayoutPlan(monthsLeft: question.payoutCycle == 'monthly' ? 27 : 9);
    await openAddForm(
      tester,
      FakeEngine(
        (_) async => ok({
          ...answer(found),
          'payoutPlan': {...noPlan, 'monthsLeft': 21},
        }),
      ),
      watchlist: list,
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text('21 months left'), findsOne);
    expect(list.questions, isEmpty, reason: 'the Fetch told it already');
    await choose(tester, 'Payout Cycle', 'Monthly');
    expect(find.text('27 months left'), findsOne);
    expect(list.questions.single, (
      isin: found,
      payoutCycle: 'monthly',
      maturityDate: DateTime.utc(2028, 9, 30),
      noEndDate: false,
      creditDay: null,
      couponPercent: 9.5,
    ));
    await typeOwn(tester, 'Coupon (%)', '0');
    expect(list.questions.last.couponPercent, 0);
    await typeOwn(tester, 'Coupon (%)', '');
    await choose(tester, 'Payout Cycle', 'Annual');
    expect(find.text('9 months left'), findsOne);
  });

  testWidgets('FEAT247 XC1 TC34 the engine does not answer', (tester) async {
    final list = FakeWatchlist();
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(found))),
      watchlist: list,
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    list.broken = true;
    await choose(tester, 'Payout Cycle', 'Monthly');
    expect(find.text(later), findsOne);
    expect(tester.takeException(), isNull);
  });

  testWidgets('FEAT247 AC4 TC35 on the card and in Details', (tester) async {
    const plan = PayoutPlan(monthsLeft: 39, paymentsLeft: 1);
    final saved = details.saved;
    final list = FakeWatchlist()
      ..pages = [
        const LedgerPage(
          rows: [
            WatchedBond(
              id: 'b1',
              isin: found,
              companyKey: 'x',
              tier: BondTier.watching,
              plan: plan,
            ),
          ],
          watching: 1,
        ),
      ]
      ..stored = {
        'b1': SavedBond(
          id: 'b1',
          site: saved.site,
          input: saved.input,
          plan: plan,
        ),
      };
    await openLedger(tester, list);
    expect(
      find.descendant(
        of: find.byType(CompanyCard),
        matching: find.text('39 months left'),
      ),
      findsOne,
    );
    await tapOn(tester, firstRow);
    expect(find.text('39 months left'), findsOne);
    expect(find.text('No interest until maturity'), findsOne);
  });
}
