// Issue 796: which page is open belongs to the open window. A month without a
// saved payment starts with its first page each time; typed values come back
// only after the same choice.
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/presentation/state/payment_draft.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat098_payment_sheet_test.dart'
    show cementName, field, housingName, openCell, type;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

const _got = 'I already got this payment';
const _ended = 'The bond ended early';
const _amount = 'e.g. 720';
const _proceeds = 'e.g. 98,500';
const _remark = 'Why did the bond end early?';

enum Way { cancel, cross, back }

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  Future<void> close(WidgetTester tester, Way way) async {
    switch (way) {
      case Way.cancel:
        await tapOn(tester, find.text('Cancel'));
      case Way.cross:
        await tapOn(tester, find.byTooltip('Close'));
      case Way.back:
        await tester.binding.handlePopRoute();
        await tester.pumpAndSettle();
    }
    expect(find.byType(PaymentSheet), findsNothing);
  }

  Future<void> again(WidgetTester tester, String company, String month) async {
    final handle = tester.ensureSemantics();
    await tapCell(tester, company, month);
    handle.dispose();
  }

  void bothChoices() {
    expect(find.text(_got), findsOneWidget);
    expect(find.text(_ended), findsOneWidget);
    expect(find.text('PAYMENT'), findsNothing);
    expect(find.text('EARLY EXIT'), findsNothing);
  }

  String typed(WidgetTester tester, String hint) =>
      tester.widget<TextField>(field(hint)).controller!.text;

  Future<void> chooseDay(WidgetTester tester, String day) async {
    await tapOn(tester, find.text('Choose, e.g. 15 Dec 2026'));
    await tester.tap(find.text(day));
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
  }

  Map<Object, PaymentDraft> kept(WidgetTester tester) =>
      state(tester).read(paymentDraftsProvider);

  for (final way in Way.values) {
    final comesBack = way != Way.cancel;

    testWidgets(
      'FEAT098 TC91 already got it, ${way.name}, both choices again',
      (tester) async {
        await openCell(tester, store, housingName, 'Jan 2027');
        bothChoices();
        await tapOn(tester, find.text(_got));
        await type(tester, _amount, '650');
        await chooseDay(tester, '21');
        await close(tester, way);
        await again(tester, housingName, 'Jan 2027');
        bothChoices();
        expect(kept(tester), hasLength(comesBack ? 1 : 0));
        await tapOn(tester, find.text(_got));
        expect(typed(tester, _amount), comesBack ? '650' : '');
        expect(
          find.text('21 Dec 2026'),
          comesBack ? findsOneWidget : findsNothing,
        );
        expect(store.sent, isEmpty);
      },
    );

    for (final (company, month) in [
      (housingName, 'Jan 2027'),
      (cementName, 'Jan 2027'),
    ]) {
      final planned = company == housingName;
      testWidgets(
        'FEAT098 TC92 ended early in ${planned ? 'a planned month' : 'a month without a payout'}, ${way.name}',
        (tester) async {
          await openCell(tester, store, company, month);
          await tapOn(tester, find.text(_ended));
          expect(find.text('EARLY EXIT'), findsOneWidget);
          await chooseDay(tester, '20');
          await type(tester, _proceeds, '98500');
          await type(tester, _remark, 'Called back');
          await close(tester, way);
          await again(tester, company, month);
          if (planned) {
            bothChoices();
          } else {
            expect(find.text('No payout in Jan 2027'), findsOneWidget);
            expect(find.text('EARLY EXIT'), findsNothing);
          }
          await tapOn(tester, find.text(_ended));
          expect(typed(tester, _proceeds), comesBack ? '98,500' : '');
          expect(typed(tester, _remark), comesBack ? 'Called back' : '');
          expect(
            find.text('20 Dec 2026'),
            comesBack ? findsOneWidget : findsNothing,
          );
        },
      );
    }

    testWidgets('FEAT098 TC93 already got it, ${way.name}, then ended early', (
      tester,
    ) async {
      await openCell(tester, store, housingName, 'Jan 2027');
      await tapOn(tester, find.text(_got));
      await type(tester, _amount, '650');
      await chooseDay(tester, '21');
      await tapOn(tester, find.text('Other'));
      await close(tester, way);
      await again(tester, housingName, 'Jan 2027');
      await tapOn(tester, find.text(_ended));
      final now = kept(tester).values.single;
      expect(
        (now.type, now.amount, now.creditedOn, now.remark, now.key),
        (PaymentType.earlyExit, '', null, null, null),
      );
      expect(typed(tester, _proceeds), '');
      expect(find.text('21 Dec 2026'), findsNothing);
      await chooseDay(tester, '20');
      await type(tester, _proceeds, '98500');
      await tapOn(tester, find.text('Secondary Market Sale'));
      await type(tester, _remark, 'Sold');
      await tapOn(tester, find.text('Save payment'));
      await tapOn(tester, find.text('Save payment').last);
      final exit = (store.sent.single.$3 as ExitEntry).exit;
      expect(
        (exit.on, exit.proceedsMinor, exit.remark),
        (DateTime.utc(2026, 12, 20), 9850000, 'Sold'),
      );
      await tester.pump(const Duration(seconds: 4));
    });

    testWidgets('FEAT098 TC94 ended early, ${way.name}, then already got it', (
      tester,
    ) async {
      await openCell(tester, store, housingName, 'Jan 2027');
      await tapOn(tester, find.text(_ended));
      await chooseDay(tester, '20');
      await type(tester, _proceeds, '98500');
      await close(tester, way);
      await again(tester, housingName, 'Jan 2027');
      await tapOn(tester, find.text(_got));
      final now = kept(tester).values.single;
      expect(
        (now.type, now.proceeds, now.exitOn, now.key),
        (PaymentType.netInterest, '', null, null),
      );
      expect(typed(tester, _amount), '');
      expect(find.text('20 Dec 2026'), findsNothing);
      await tapOn(tester, find.text('After TDS ₹\u00a0720'));
      await chooseDay(tester, '21');
      await tapOn(tester, find.text('Other'));
      await tapOn(tester, find.text('Save payment'));
      await tapOn(tester, find.text('Save payment').last);
      final entry = store.sent.single.$3 as ReceivedEntry;
      expect(
        (entry.type, entry.amountMinor, entry.creditedOn),
        (PaymentType.netInterest, 72000, DateTime.utc(2026, 12, 21)),
      );
      await tester.pump(const Duration(seconds: 4));
    });

    testWidgets('FEAT098 TC95 an exit in a Due month, ${way.name}', (
      tester,
    ) async {
      await openCell(tester, store, housingName, 'Dec 2026');
      await type(tester, _amount, '720');
      await tapOn(tester, find.textContaining('Interest after TDS  '));
      await tapOn(tester, find.text('Early exit'));
      await type(tester, _proceeds, '98500');
      await close(tester, way);
      await again(tester, housingName, 'Dec 2026');
      expect(find.text('PAYMENT'), findsOneWidget);
      expect(find.text('EARLY EXIT'), findsNothing);
      expect(typed(tester, _amount), comesBack ? '720' : '');
      expect(find.textContaining('Interest after TDS  '), findsOneWidget);
    });
  }

  testWidgets('FEAT098 TC96 Go back keeps the form and its values', (
    tester,
  ) async {
    await openCell(tester, store, housingName, 'Jan 2027');
    await tapOn(tester, find.text(_got));
    await tapOn(tester, find.text('After TDS ₹\u00a0720'));
    await chooseDay(tester, '21');
    await tapOn(tester, find.text('Other'));
    await tapOn(tester, find.text('Save payment'));
    await tapOn(tester, find.text('Go back'));
    expect(find.text('PAYMENT'), findsOneWidget);
    expect(typed(tester, _amount), '720');
    store.full = true;
    await tapOn(tester, find.text('Save payment'));
    await tapOn(tester, find.text('Save payment').last);
    expect(find.text('Could not save the payment'), findsOneWidget);
    expect(typed(tester, _amount), '720');
    expect(find.text('21 Dec 2026'), findsOneWidget);
  });
}
