// What the sheet does after a refusal, a lost answer and a final payment, and
// the rows of a saved payment.
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat098_payment_sheet_test.dart';
import 'feat100_bond_page_test.dart' show expectRow;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

const general = 'Could not save the payment';

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  Future<void> save(WidgetTester tester) async {
    await tapOn(tester, find.text('Save payment'));
    await tapOn(tester, find.text('Save payment').last);
  }

  Future<void> fillPayment(WidgetTester tester) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    await tapOn(tester, find.text('After TDS ₹\u00a0720'));
    await tapOn(tester, find.text('On time'));
  }

  Future<void> fillExit(WidgetTester tester) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    await tapOn(tester, find.textContaining('Interest after TDS  '));
    await tapOn(tester, find.text('Early exit'));
    await tapOn(tester, find.text('Choose, e.g. 15 Dec 2026'));
    await tester.tap(find.text('20'));
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    await type(tester, 'e.g. 98,500', '98500');
    await tapOn(tester, find.text('Issuer Call Option'));
    await type(tester, 'Why did the bond end early?', 'Called back');
  }

  testWidgets('FEAT098 TC67 the nine rows of every type', (tester) async {
    final housing = store.bonds.first;
    for (final (type, tds, amount, rows) in [
      (
        PaymentType.netInterest,
        true,
        72000,
        ('Interest after TDS', '720', '720', '80', '—', '800'),
      ),
      (
        PaymentType.grossInterest,
        false,
        80000,
        ('Gross interest', '800', '800', '0', '—', '800'),
      ),
      (
        PaymentType.interestAndPrincipal,
        true,
        5072000,
        (
          'Interest + Principal',
          '50,720',
          '720',
          '80',
          '₹\u00a050,000',
          '50,800',
        ),
      ),
      (
        PaymentType.interestAndPrincipal,
        false,
        5080000,
        (
          'Interest + Principal',
          '50,800',
          '800',
          '0',
          '₹\u00a050,000',
          '50,800',
        ),
      ),
      (
        PaymentType.principal,
        false,
        5000000,
        ('Principal only', '50,000', '0', '0', '₹\u00a050,000', '50,000'),
      ),
      (
        PaymentType.maturity,
        true,
        10072000,
        (
          'Maturity redemption',
          '1,00,720',
          '720',
          '80',
          '₹\u00a01,00,000',
          '1,00,800',
        ),
      ),
      (
        PaymentType.maturity,
        false,
        10080000,
        (
          'Maturity redemption',
          '1,00,800',
          '800',
          '0',
          '₹\u00a01,00,000',
          '1,00,800',
        ),
      ),
    ]) {
      final day = month(2026, 12);
      housing.saved.remove(day);
      final plan = await store.payment('h1', day);
      final split = splitPayment(amount, plan, type: type, tds: tds);
      housing.saved[day] = ReceivedPayment(
        type: type,
        amountMinor: amount,
        interestMinor: split.interestMinor,
        tdsMinor: split.tdsMinor,
        principalMinor: split.principalMinor,
        creditedOn: DateTime.utc(2026, 12, 16),
        remark: Remark.lateOther,
      );
      await tester.pumpWidget(const SizedBox());
      await openCell(tester, store, housingName, 'Dec 2026');
      final (name, received, interest, taken, principal, total) = rows;
      expectRow('Amount received', '₹\u00a0$received');
      expectRow('Payment type', name);
      expectRow('Interest after TDS', '₹\u00a0$interest');
      expectRow('TDS', '₹\u00a0$taken');
      expectRow('Principal', principal);
      expectRow('Total before TDS', '₹\u00a0$total');
      expectRow('Credit Date', '16 Dec 2026');
      expectRow('Remarks', 'Late — other');
      expectRow('Note', '—');
    }
  });

  testWidgets('FEAT098 TC68 an older payout of a sold bond cannot end it', (
    tester,
  ) async {
    final housing = store.bonds.first;
    housing.saved
      ..remove(month(2026, 10))
      ..[month(2026, 12)] = EarlyExit(
        on: DateTime.utc(2026, 12, 20),
        proceedsMinor: 9900000,
        reason: ExitReason.marketSale,
        remark: 'sold',
      );
    await openCell(tester, store, housingName, 'Oct 2026');
    await tapOn(tester, find.byType(ChoiceBox<PaymentType>));
    expect(find.byType(MenuItemButton), findsNWidgets(4));
    expect(find.text('Early exit'), findsNothing);
    expect(find.textContaining('Maturity redemption'), findsNothing);
  });

  testWidgets('FEAT098 TC68 an exit typed before the bond ended is dropped', (
    tester,
  ) async {
    await fillExit(tester);
    await tapOn(tester, find.byTooltip('Close'));
    store.bonds.first.saved[month(2026, 11)] = EarlyExit(
      on: DateTime.utc(2026, 12, 20),
      proceedsMinor: 9900000,
      reason: ExitReason.marketSale,
      remark: 'sold',
    );
    final handle = tester.ensureSemantics();
    await tapCell(tester, housingName, 'Dec 2026');
    handle.dispose();
    await tester.pumpAndSettle();
    expect(find.text('EARLY EXIT'), findsNothing);
    expect(find.text('PAYMENT'), findsOneWidget);
  });

  testWidgets('FEAT098 TC69 a lost answer: every page reads again', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await fillPayment(tester);
    store.lost = true;
    await save(tester);
    expect(store.sent, hasLength(1));
    expect(
      find.text('Saved. A saved payment cannot be changed.'),
      findsOneWidget,
    );
    await tapOn(tester, find.text('Close'));
    expect(cell(housingName, 'Dec 2026'), findsOneWidget);
    expect(find.text('✓ ₹\u00a0720'), findsWidgets);
    await tapOn(tester, find.text('Holdings 5'));
    expect(find.text('Danger 1'), findsOneWidget);
    expect(find.text('On-going 2'), findsOneWidget);
    handle.dispose();
  });

  testWidgets('FEAT098 TC21 an amount above the highest one names its box', (
    tester,
  ) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    await tapOn(tester, find.text('On time'));
    await type(tester, 'e.g. 720', '1,00,00,00,001');
    await tapOn(tester, find.text('Save payment'));
    expect(find.text('Amount: too large. Check it.'), findsOneWidget);
    expect(find.text('Please check the marked fields'), findsOneWidget);
    expect(
      find.widgetWithText(TextButton, 'Amount you see in bank'),
      findsOneWidget,
    );
    expect(store.sent, isEmpty);
  });

  testWidgets('FEAT098 TC70 a refusal stands at its box until it changes', (
    tester,
  ) async {
    await fillExit(tester);
    store.refused = {PayField.exitOn: Refusal.beforeSavedPayment};
    await save(tester);
    const told =
        'Exit Date: a later payment is saved already. Choose a later day.';
    expect(find.text(told), findsOneWidget);
    expect(find.text('Please check the marked fields'), findsOneWidget);
    expect(find.widgetWithText(TextButton, 'Exit Date'), findsOneWidget);
    expect(find.text(general), findsNothing);
    await type(tester, 'Why did the bond end early?', 'Sold');
    expect(find.text(told), findsOneWidget);
    await tapOn(tester, find.text('20 Dec 2026'));
    await tester.tap(find.text('22'));
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    expect(find.text(told), findsNothing);
    store.refused = {};
    await save(tester);
    expect(find.text('Payment saved'), findsOneWidget);
    await tester.pump(const Duration(seconds: 4));
  });

  testWidgets('FEAT098 TC70 every reason of a payment has its words', (
    tester,
  ) async {
    await fillPayment(tester);
    for (final (field, why, words) in [
      (PayField.amount, Refusal.missing, 'Needed'),
      (PayField.amount, Refusal.notAboveZero, 'Amount: enter more than 0.'),
      (PayField.amount, Refusal.tooLarge, 'Amount: too large. Check it.'),
      (
        PayField.amount,
        Refusal.belowInterest,
        'This amount is smaller than the interest ₹\u00a0720. Check the amount '
            'or choose another payment type.',
      ),
      (
        PayField.amount,
        Refusal.belowPrincipal,
        'This amount is smaller than the principal ₹\u00a01,00,000. Did the bank '
            'pay only a part? Choose "Interest + Principal".',
      ),
      (
        PayField.amount,
        Refusal.abovePrincipal,
        'This is more than the principal of this bond, ₹\u00a01,00,000. Check '
            'the amount or choose another payment type.',
      ),
      (
        PayField.type,
        Refusal.noPrincipal,
        'There is no principal in this amount, only the interest. Choose '
            '"Interest after TDS" or "Gross interest".',
      ),
      (
        PayField.type,
        Refusal.onlyMaturity,
        'The full principal came with the last payout. Choose "Maturity '
            'redemption".',
      ),
      (
        PayField.creditedOn,
        Refusal.inFuture,
        'Credit Date: this day is in the future.',
      ),
      (
        PayField.creditedOn,
        Refusal.beforePurchase,
        'Credit Date: enter 10 Aug 2026, the day of your purchase, or a later '
            'day.',
      ),
      (
        PayField.remark,
        Refusal.other,
        'Remarks: this value does not fit. Check it.',
      ),
      (
        PayField.note,
        Refusal.other,
        'Note: this value does not fit. Check it.',
      ),
    ]) {
      store.refused = {field: why};
      await save(tester);
      expect(find.text(words), findsOneWidget, reason: '$field $why');
      expect(find.text(general), findsNothing);
    }
    // A box that is not on the open form cannot show a reason.
    store.refused = {PayField.exitOn: Refusal.beforePurchase};
    await save(tester);
    expect(find.text(general), findsOneWidget);
    store.refused = {};
    store.full = true;
    await save(tester);
    expect(find.text(general), findsOneWidget);
    expect(find.text('Please check the marked fields'), findsNothing);
  });

  testWidgets('FEAT098 TC70 a refused "Not for me" has no box', (tester) async {
    store = FakePortfolio([finance(boughtOn: DateTime.utc(2026, 12, 10))])
      ..refused = {PayField.amount: Refusal.missing};
    await openCell(tester, store, finance().company, 'Dec 2026');
    await tapOn(tester, find.text('Not for me, the seller got it'));
    await tapOn(tester, find.text('Save as Not for me'));
    expect(find.text(general), findsOneWidget);
    expect(find.text('Needed'), findsNothing);
  });
}
