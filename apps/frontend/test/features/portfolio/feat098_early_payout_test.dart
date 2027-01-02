// A real case: two payouts arrive in one month, the normal one and the one
// planned for the next month.
import 'package:app/core/utils/formats.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat098_payment_sheet_test.dart' show housingName, openCell;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

const _roads = 'Example Roads Limited';

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  Future<void> save(WidgetTester tester, String amount) async {
    await tapOn(tester, find.text('After TDS $amount'));
    await tapOn(tester, find.text('Other').last);
    await tapOn(tester, find.text('Save payment'));
    await tapOn(tester, find.text('Save payment').last);
    expect(find.text('Payment saved'), findsOneWidget);
    await tester.pump(const Duration(seconds: 4));
  }

  HeldBond held(String company) =>
      store.bonds.firstWhere((one) => one.company == company).held(null);

  testWidgets('FEAT098 TC85 the payout of next month is here already', (
    tester,
  ) async {
    // The normal payment of December is saved; January is still Scheduled.
    final bond = store.bonds.firstWhere((one) => one.company == _roads);
    final before = bond.receivedMinor;
    final net = bond.plannedIn(month(2027, 1))!.netMinor;
    expect(bond.saved.keys, contains(month(2026, 12)));
    await openCell(tester, store, _roads, 'Jan 2027');
    expect(find.text('Expected payout · Jan 2027'), findsOneWidget);
    await tapOn(tester, find.text('I already got this payment'));
    expect(find.text('Scheduled 18 Jan 2027'), findsOneWidget);
    await tapOn(tester, find.text('Choose, e.g. 15 Dec 2026'));
    await tester.tap(find.text('21'));
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    expect(find.text('Scheduled 18 Jan 2027 · 28 days early'), findsOneWidget);
    await save(tester, rupees(net));

    final (_, paidFor, entry, _) = store.sent.single;
    expect(paidFor, month(2027, 1));
    expect((entry as ReceivedEntry).creditedOn, DateTime.utc(2026, 12, 21));
    expect(bond.receivedMinor, before + net);
    final told = held(_roads);
    expect((told.state, told.payoutsDue), (BondState.onGoing, 0));
    expect(
      (told.payoutLabel, told.payoutDay),
      (PayoutLabel.next, DateTime.utc(2027, 2, 18)),
    );
    await tapOn(tester, find.text('Holdings 5'));
    await tester.scrollUntilVisible(
      find.text('18 Feb 2027'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('18 Feb 2027'), findsOneWidget);
  });

  testWidgets('FEAT098 TC86 seen only when it is Due, the Danger goes away', (
    tester,
  ) async {
    expect(held(housingName).reason, DangerReason.missedPayout);
    await openCell(tester, store, housingName, 'Dec 2026');
    await tapOn(tester, find.text('15 Dec 2026'));
    await tester.tap(find.byTooltip('Previous month'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('17'));
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    expect(find.text('Scheduled 15 Dec 2026 · 28 days early'), findsOneWidget);
    await save(tester, '₹\u00a0720');
    final entry = store.sent.single.$3 as ReceivedEntry;
    expect(entry.creditedOn, DateTime.utc(2026, 11, 17));
    final told = held(housingName);
    expect((told.state, told.reason), (BondState.onGoing, null));
    expect(
      (told.payoutLabel, told.payoutDay),
      (PayoutLabel.next, DateTime.utc(2027, 1, 15)),
    );
    await tapOn(tester, find.text('Holdings 5'));
    expect(find.text('MISSED PAYOUT'), findsNothing);
  });
}
