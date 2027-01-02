import 'dart:async';

import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat100_bond_page_test.dart' show expectRow;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

const housingName = 'Example Housing Limited';
const cementName = 'Example Cement Limited';

Finder field(String name) => find.byWidgetPredicate(
  (one) => one is TextField && one.decoration?.hintText == name,
);

Future<void> openCell(
  WidgetTester tester,
  FakePortfolio store,
  String company,
  String month, {
  bool hidden = false,
  double width = 412,
  double letters = 1,
}) async {
  final handle = tester.ensureSemantics();
  await openPortfolio(
    tester,
    store,
    hidden: hidden,
    width: width,
    letters: letters,
  );
  await openPayouts(tester);
  await tapCell(tester, company, month);
  handle.dispose();
}

Future<void> type(WidgetTester tester, String hint, String text) async {
  await tester.ensureVisible(field(hint));
  await tester.enterText(field(hint), text);
  await tester.pumpAndSettle();
}

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  Future<void> december(WidgetTester tester, {bool hidden = false}) =>
      openCell(tester, store, housingName, 'Dec 2026', hidden: hidden);

  testWidgets('FEAT098 TC1 FEAT105 the sheet tells cycle, gross and net', (
    tester,
  ) async {
    await december(tester);
    expect(find.text('Edit Payment · Dec 2026'), findsOneWidget);
    expect(
      find.text(
        'Cycle 5 · Scheduled Gross ₹\u00a0800 · Expected Net ₹\u00a0720',
      ),
      findsOneWidget,
    );
    expect(find.text('Enter the amount first.'), findsOneWidget);
    expect(find.text('Scheduled 15 Dec 2026 · on the day'), findsOneWidget);
  });

  testWidgets(
    'FEAT098 TC17 FEAT112 ₹ 720 of December makes the bond On-going',
    (tester) async {
      await december(tester);
      await tapOn(tester, find.text('After TDS ₹\u00a0720'));
      expect(find.text('Matched from amount'), findsOneWidget);
      expect(find.text('Reconciled'), findsOneWidget);
      await tapOn(tester, find.text('On time'));
      await tapOn(tester, find.text('Save payment'));
      expect(find.text('Save ₹\u00a0720 for Dec 2026?'), findsOneWidget);
      await tapOn(tester, find.text('Save payment').last);
      expect(find.text('Payment saved'), findsOneWidget);
      final (id, paidFor, entry, _) = store.sent.single;
      expect((id, paidFor), ('h1', month(2026, 12)));
      entry as ReceivedEntry;
      expect(
        (entry.type, entry.amountMinor, entry.tdsApplied, entry.remark),
        (PaymentType.netInterest, 72000, true, Remark.onTime),
      );
      expect(entry.creditedOn, DateTime.utc(2026, 12, 15));
      expect(entry.note, isNull);
      expect(find.text('Edit Payment · Dec 2026'), findsNothing);
      await tapOn(tester, find.text('Holdings 5'));
      expect(find.text('Danger 1'), findsOneWidget);
      expect(find.text('On-going 2'), findsOneWidget);
      await tester.pump(const Duration(seconds: 4));
    },
  );

  testWidgets('FEAT098 TC20 FEAT111 what is missing stands on top', (
    tester,
  ) async {
    await december(tester);
    await tapOn(tester, find.text('Save payment'));
    expect(find.text('2 details still needed'), findsOneWidget);
    expect(find.text('Needed'), findsNWidgets(2));
    await type(tester, 'e.g. 720', '7a');
    await tapOn(tester, find.text('Save payment'));
    expect(find.text('1 detail still needed, 1 to correct'), findsOneWidget);
    expect(
      find.text('Amount: use only numbers and a point, for example 2,00,000.'),
      findsOneWidget,
    );
    expect(store.sent, isEmpty);
  });

  testWidgets(
    'FEAT098 TC11 FEAT106 commas come by themselves, less than planned',
    (tester) async {
      await december(tester);
      await type(tester, 'e.g. 720', '600');
      expect(find.text('No match, please choose'), findsOneWidget);
      expect(find.text('₹\u00a0133.33 less than planned'), findsOneWidget);
      await type(tester, 'e.g. 720', '100720');
      expect(find.text('1,00,720'), findsOneWidget);
      expect(find.text('Principal was not planned'), findsOneWidget);
      expect(
        find.textContaining('pays its principal back on 15 Oct 2028.'),
        findsOneWidget,
      );
    },
  );

  testWidgets('FEAT098 TC12 FEAT107 TDS on and off changes the type', (
    tester,
  ) async {
    await december(tester);
    await type(tester, 'e.g. 720', '600');
    await tapOn(tester, find.text('0%'));
    expect(find.text('Your choice'), findsOneWidget);
    expect(find.textContaining('Gross interest'), findsOneWidget);
    await tapOn(tester, find.text('10%'));
    expect(find.textContaining('Interest after TDS  '), findsOneWidget);
  });

  testWidgets('FEAT098 TC8 FEAT108 a type that does not fit cannot be saved', (
    tester,
  ) async {
    await december(tester);
    await type(tester, 'e.g. 720', '720');
    await tapOn(tester, find.textContaining('Interest after TDS  '));
    await tapOn(tester, find.textContaining('Interest + Principal').last);
    expect(
      find.textContaining('There is no principal in this amount'),
      findsOneWidget,
    );
    await tapOn(tester, find.text('On time'));
    await tapOn(tester, find.text('Save payment'));
    expect(find.text('Go back'), findsNothing);
    await tapOn(tester, find.textContaining('Interest + Principal  '));
    await tapOn(tester, find.textContaining('Maturity redemption').last);
    expect(
      find.textContaining('Did the bank pay only a part?'),
      findsOneWidget,
    );
  });

  testWidgets('FEAT098 TC23 FEAT110 a day is chosen, not before the purchase', (
    tester,
  ) async {
    await december(tester);
    await tapOn(tester, find.text('15 Dec 2026').last);
    final picker = tester.widget<DatePickerDialog>(
      find.byType(DatePickerDialog),
    );
    expect(picker.firstDate, DateTime(2026, 8, 10));
    expect(picker.lastDate, DateTime(2026, 12, 30));
    await tester.tap(find.text('17'));
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    expect(find.text('Scheduled 15 Dec 2026 · 2 days late'), findsOneWidget);
  });

  testWidgets('FEAT098 TC36 a failed save keeps everything and sends one key', (
    tester,
  ) async {
    store.full = true;
    await december(tester);
    await tapOn(tester, find.text('After TDS ₹\u00a0720'));
    await tapOn(tester, find.text('On time'));
    Future<void> save() async {
      await tapOn(tester, find.text('Save payment'));
      await tapOn(tester, find.text('Save payment').last);
    }

    await save();
    expect(find.text('Could not save the payment'), findsOneWidget);
    expect(find.text('720'), findsOneWidget);
    await save();
    expect(store.sent[0].$4, store.sent[1].$4);
    await tapOn(tester, find.text('Other'));
    await save();
    expect(store.sent[2].$4, isNot(store.sent[1].$4));
  });

  testWidgets('FEAT098 TC37 two taps store once, Back waits for the answer', (
    tester,
  ) async {
    await december(tester);
    await tapOn(tester, find.text('After TDS ₹\u00a0720'));
    await tapOn(tester, find.text('On time'));
    await tapOn(tester, find.text('Save payment'));
    store.wait = Completer();
    await tester.tap(find.text('Save payment').last);
    await tester.pump();
    expect(find.text('Saving…'), findsOneWidget);
    await tester.tap(find.text('Saving…'));
    await tester.binding.handlePopRoute();
    // Longer than a window needs to close.
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(find.text('Saving…'), findsOneWidget);
    store.wait!.complete();
    await tester.pumpAndSettle();
    expect(store.sent, hasLength(1));
    await tester.pump(const Duration(seconds: 4));
  });

  testWidgets(
    'FEAT098 TC78 two taps before the next picture close only the sheet',
    (tester) async {
      await december(tester);
      await tapOn(tester, find.text('After TDS ₹\u00a0720'));
      await tapOn(tester, find.text('On time'));
      await tester.ensureVisible(find.text('Save payment'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save payment'));
      await tester.tap(find.text('Save payment'));
      await tester.pumpAndSettle();
      expect(find.text('Save ₹\u00a0720 for Dec 2026?'), findsOneWidget);
      final answer = store.wait = Completer<void>();
      await tester.tap(find.text('Save payment').last);
      await tester.tap(find.text('Save payment').last);
      store.wait = null;
      answer.complete();
      await tester.pumpAndSettle();
      expect(store.sent, hasLength(1));
      expect(find.byType(PaymentSheet), findsNothing);
      expect(find.text('Payout Details'), findsOneWidget);
      await tester.pump(const Duration(seconds: 4));
    },
  );

  for (final wait in [0, 50, 150, 250]) {
    testWidgets(
      'FEAT098 TC79 a second tap on Cancel after $wait ms does nothing',
      (tester) async {
        await december(tester);
        await tester.ensureVisible(find.text('Cancel'));
        await tester.pumpAndSettle();
        final place = tester.getCenter(find.text('Cancel'));
        await tester.tapAt(place);
        if (wait > 0) {
          await tester.pump();
          await tester.pump(Duration(milliseconds: wait));
        }
        await tester.tapAt(place);
        await tester.pumpAndSettle();
        expect(find.byType(PaymentSheet), findsNothing);
        expect(find.text('Payout Details'), findsOneWidget);
        expect(find.text('Edit Payment · Dec 2026'), findsNothing);
      },
    );
  }

  testWidgets('FEAT098 TC18 FEAT112 typed values are gone after Cancel', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await december(tester);
    await type(tester, 'e.g. 720', '650');
    await tapOn(tester, find.text('Cancel'));
    await tapCell(tester, housingName, 'Dec 2026');
    expect(find.text('650'), findsNothing);
    expect(store.sent, isEmpty);
    handle.dispose();
  });

  testWidgets('FEAT098 TC2 FEAT105 a payout that is still to come', (
    tester,
  ) async {
    await openCell(tester, store, cementName, 'Feb 2027');
    expect(find.text('Expected payout · Feb 2027'), findsOneWidget);
    expect(find.text('Cycle 7 · Scheduled 20 Feb 2027'), findsOneWidget);
    expectRow('Principal', '₹\u00a050,000');
    expectRow('You get, interest and principal', '₹\u00a050,945');
    await tapOn(tester, find.text('I already got this payment'));
    expect(find.text('Edit Payment · Feb 2027'), findsOneWidget);
    expect(find.text('Scheduled 20 Feb 2027'), findsOneWidget);
  });

  testWidgets(
    'FEAT098 TC12 FEAT109 the parts fill the line, a Total alone the whole one',
    (tester) async {
      await openCell(tester, store, housingName, 'Dec 2026');
      Rect box(String name) => tester.getRect(
        find
            .ancestor(of: find.text(name), matching: find.byType(Container))
            .first,
      );
      final help = find.textContaining('TDS applies to interest only');
      await type(tester, 'e.g. 720', '720');
      final inner = tester.getRect(
        find.ancestor(of: help, matching: find.byType(Column)).first,
      );
      expect(box('Interest').left, inner.left);
      expect(box('Total').right, closeTo(inner.right, 0.01));
      expect(box('Total').top, box('Interest').top);
      await type(tester, 'e.g. 720', '100720');
      expect(box('Total').top, greaterThan(box('Interest').bottom));
      expect(box('Total').width, inner.width);
    },
  );

  testWidgets(
    'FEAT098 TC13 D-06 the full principal on the last day ends the bond',
    (tester) async {
      store.bonds[1] = cement(endsOn: DateTime.utc(2026, 12, 20));
      store.bonds[1].saved.remove(month(2026, 12));
      await openCell(tester, store, cementName, 'Dec 2026');
      final box = find.byType(ChoiceBox<PaymentType>);
      Future<int> offered() async {
        await tapOn(tester, box);
        final count = find.byType(MenuItemButton).evaluate().length;
        await tester.tap(find.byType(MenuItemButton).first);
        await tester.pumpAndSettle();
        return count;
      }

      await type(tester, 'e.g. 720', '49000');
      expect(await offered(), 6);
      expect(find.text('Your choice'), findsOneWidget);
      await type(tester, 'e.g. 720', '50000');
      expect(find.textContaining('Maturity redemption  '), findsOneWidget);
      expect(find.text('Matched from amount'), findsOneWidget);
      expect(await offered(), 1);
      await tapOn(tester, find.text('On time'));
      await tapOn(tester, find.text('Save payment'));
      await tapOn(tester, find.text('Save payment').last);
      final entry = store.sent.single.$3 as ReceivedEntry;
      expect(entry.type, PaymentType.maturity);
      expect(store.bonds[1].state, BondState.matured);
      await tester.pump(const Duration(seconds: 4));
    },
  );

  testWidgets(
    'FEAT098 TC4 FEAT105 a month without a payout leads to the due one',
    (tester) async {
      store.bonds[1].saved.remove(month(2026, 11));
      await openCell(tester, store, cementName, 'Dec 2026');
      expect(find.text('No payout in Dec 2026'), findsOneWidget);
      expect(find.text('This bond pays every 3 months.'), findsOneWidget);
      expect(find.text('20 Feb 2027'), findsOneWidget);
      await tapOn(tester, find.text('Enter the payment of Nov 2026'));
      expect(find.text('Edit Payment · Nov 2026'), findsOneWidget);
    },
  );

  testWidgets('FEAT098 TC3 FEAT105 a saved payment can only be read', (
    tester,
  ) async {
    await openCell(tester, store, housingName, 'Nov 2026');
    expect(
      find.text('Saved. A saved payment cannot be changed.'),
      findsOneWidget,
    );
    expectRow('Amount received', '₹\u00a0720');
    expectRow('TDS', '₹\u00a080');
    expectRow('Total before TDS', '₹\u00a0800');
    expectRow('Remarks', 'On time');
    expect(find.text('COMING SOON'), findsOneWidget);
    expect(find.text('Save payment'), findsNothing);
  });

  testWidgets('FEAT098 TC25 FEAT113 an early exit finishes the bond', (
    tester,
  ) async {
    await december(tester);
    await tapOn(tester, find.textContaining('Interest after TDS  '));
    await tapOn(tester, find.text('Early exit'));
    expect(find.text('EARLY EXIT'), findsOneWidget);
    await tapOn(tester, find.text('Save payment'));
    expect(find.text('4 details still needed'), findsOneWidget);
    await tapOn(tester, find.text('Choose, e.g. 15 Dec 2026'));
    await tester.tap(find.text('20'));
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    await type(tester, 'e.g. 98,500', '0');
    await tapOn(tester, find.text('Issuer Call Option'));
    await type(tester, 'Why did the bond end early?', 'Called back');
    expect(
      find.text('Liquidation Proceeds: enter more than 0.'),
      findsOneWidget,
    );
    await type(tester, 'e.g. 98,500', '98500');
    await tapOn(tester, find.text('Save payment'));
    expect(find.text('Save ₹\u00a098,500 for Jan 2027?'), findsOneWidget);
    await tapOn(tester, find.text('Save payment').last);
    final exit = (store.sent.single.$3 as ExitEntry).exit;
    expect(
      (exit.on, exit.proceedsMinor, exit.reason, exit.remark),
      (
        DateTime.utc(2026, 12, 20),
        9850000,
        ExitReason.issuerCall,
        'Called back',
      ),
    );
    expect(store.bonds.first.finishedOn, DateTime.utc(2026, 12, 20));
    // The payout of December is still due, the exit stands after it.
    final due = store.bonds.first.lines.where(
      (one) => one.state == PayoutState.due,
    );
    expect(due.single.month, DateTime.utc(2026, 12));
    await tester.pump(const Duration(seconds: 4));
  });

  testWidgets('FEAT098 TC30 "Not for me" only for the first payout', (
    tester,
  ) async {
    await december(tester);
    expect(find.text('Not for me, the seller got it'), findsNothing);
  });

  testWidgets('FEAT098 TC30 "Not for me" not when the payout pays back', (
    tester,
  ) async {
    store = FakePortfolio([metals()]);
    await openCell(tester, store, metals().company, 'Nov 2026');
    expect(find.text('Save payment'), findsOneWidget);
    expect(find.text('Nothing in your bank?'), findsNothing);
    expect(find.text('Not for me, the seller got it'), findsNothing);
    await type(tester, 'e.g. 720', '1,080');
    expect(find.text('Matched from amount'), findsOneWidget);
    expect(find.textContaining('Maturity redemption  '), findsOneWidget);
  });

  testWidgets('FEAT098 TC29 "Not for me" asks first, then counts ₹ 0', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    final name = finance().company;
    store = FakePortfolio([finance(boughtOn: DateTime.utc(2026, 12, 10))]);
    await openCell(tester, store, name, 'Dec 2026');
    expect(find.text('Nothing in your bank?'), findsOneWidget);
    store.full = true;
    Future<void> ask() async {
      await tapOn(tester, find.text('Not for me, the seller got it'));
      expect(find.text('Not for me: payout of Dec 2026?'), findsOneWidget);
      await tapOn(tester, find.text('Save as Not for me'));
    }

    await ask();
    expect(find.text('Could not save the payment'), findsOneWidget);
    store.full = false;
    await ask();
    expect(find.text('Saved: Not for me'), findsOneWidget);
    expect(store.sent.last.$3, isA<NotForMeEntry>());
    await tester.pump(const Duration(seconds: 4));
    await tapCell(tester, name, 'Dec 2026');
    expect(find.textContaining('went to the seller'), findsOneWidget);
    handle.dispose();
  });

  testWidgets('FEAT098 TC33 FEAT117 hidden amounts stay hidden in the sheet', (
    tester,
  ) async {
    await december(tester, hidden: true);
    await tapOn(tester, find.text('After TDS ₹\u00a0••••'));
    await tapOn(tester, find.text('On time'));
    final semantics = tester.ensureSemantics();
    expect(find.bySemanticsLabel(RegExp('720')), findsNothing);
    semantics.dispose();
  });

  testWidgets('FEAT098 TC5 FEAT105 the month cannot be read: Try again', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openPortfolio(tester, store);
    await openPayouts(tester);
    store.broken = true;
    await tapCell(tester, housingName, 'Dec 2026');
    expect(find.text('Could not load this payment'), findsOneWidget);
    store.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('Edit Payment · Dec 2026'), findsOneWidget);
    handle.dispose();
  });
}
