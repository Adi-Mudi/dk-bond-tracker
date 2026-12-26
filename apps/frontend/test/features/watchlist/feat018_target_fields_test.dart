import 'dart:async';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/domain/usecases/percent_slip.dart';
import 'package:app/features/watchlist/domain/usecases/quantity_slip.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'feat008_ledger_first_test.dart' show addTab, back, ledgerTab, tap;
import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        clear,
        fetchIsin,
        found,
        isinInput,
        ok,
        openAddForm,
        unknown;
import 'feat009_large_letters_test.dart' show Android14Letters, loadFonts;

const amountMessages = {
  'abc': 'Amount: use only numbers and a point, for example 2,00,000.',
  '-5': 'Amount: enter more than 0.',
  '1,500.505': 'Amount: use at most 2 decimals, for example 1,500.50.',
  '9,00,71,99,25,47,409.92': 'Amount: too large. Check it.',
};
const quantityMessages = {
  '1.5': 'Quantity: enter a whole number, for example 200.',
  '1,00,00,001': 'Quantity: enter 1 to 1,00,00,000 units.',
};

Finder input(String hint) => find.byWidgetPredicate(
  (part) => part is TextField && part.decoration?.hintText == hint,
);
final amount = input('e.g. 2,00,000');
final quantity = input('e.g. 200');
final eye = find.byTooltip('Show amounts');

String typed(WidgetTester tester, Finder field) =>
    tester.widget<TextField>(field).controller!.text;

Future<void> type(WidgetTester tester, Finder field, String text) async {
  await tester.ensureVisible(field);
  await tester.enterText(field, text);
  await tester.pumpAndSettle();
}

void main() {
  late FakeEngine engine;
  setUp(
    () => engine = FakeEngine(
      (request) async => ok(answer(request.url.queryParameters['isin']!)),
    ),
  );

  void expectTyped(WidgetTester tester, String money, String units, String at) {
    expect(typed(tester, amount), money, reason: at);
    expect(typed(tester, quantity), units, reason: at);
  }

  testWidgets('FEAT-018 TC-1: group D starts empty, Fetch never fills it', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    expect(find.text('D. TARGET PARAMETERS'), findsOne);
    expectTyped(tester, '', '', 'open');
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expectTyped(tester, '', '', 'found');
    final left = tester.getRect(amount), right = tester.getRect(quantity);
    expect(left.top, right.top);
    expect(right.left, greaterThan(left.right));
    expect(
      left.top,
      greaterThan(tester.getRect(find.text('Secured bond')).top),
    );
    for (final field in [amount, quantity]) {
      final look = tester.widget<TextField>(field).decoration!;
      expect(look.fillColor, AppColor.surface);
      expect(look.enabledBorder!.borderSide.color, AppColor.accent);
    }
  });

  testWidgets(
    'FEAT-018 TC-24: another ISIN after a found bond empties the numbers',
    (tester) async {
      final expected = input('e.g. 9.65'),
          broker = input('Type or select a broker');
      await openAddForm(tester, engine);
      Future<void> fill() async {
        await type(tester, expected, '9.65');
        await type(tester, amount, '200000');
        await type(tester, quantity, '200');
        await type(tester, broker, 'My bank');
      }

      void expectNumbers(
        String percent,
        String money,
        String units,
        String at,
      ) {
        expect(typed(tester, expected), percent, reason: at);
        expectTyped(tester, money, units, at);
        expect(typed(tester, broker), 'My bank', reason: at);
      }

      Future<void> fetch(String isin) async {
        await fetchIsin(tester, isin);
        await tester.pumpAndSettle();
      }

      void expectKept(String at) =>
          expectNumbers('9.65', '2,00,000', '200', at);

      const other = 'INE601U07236';
      Future<http.Response> answers(http.Request request) async {
        final isin = request.url.queryParameters['isin']!;
        return ok(answer(isin, known: isin != unknown));
      }

      engine.reply = answers;
      await fill();
      await fetch(unknown);
      expect(find.text('Not Found'), findsOne);
      expectKept('typed before the first Fetch, Not Found');
      await fetch(found);
      expectKept('the wrong ISIN corrected');
      await fetch(found);
      expectKept('the same ISIN');
      await tester.enterText(isinInput, other);
      await tester.pumpAndSettle();
      expectKept('no Fetch yet');
      await fetch('INE');
      expectKept('not an ISIN: nothing is sent');
      engine.reply = (_) async => throw http.ClientException('no answer');
      await fetch(found);
      expectKept('the found ISIN again, without an answer');
      await tap(tester, ledgerTab);
      await tap(tester, addTab);
      final gate = Completer<void>();
      engine.reply = (request) => gate.future.then((_) => answers(request));
      await fetchIsin(tester, unknown);
      await tester.pump();
      expectNumbers('', '', '', 'another ISIN, already when it is sent');
      gate.complete();
      await tester.pumpAndSettle();
      engine.reply = (_) async => throw http.ClientException('no answer');
      await fill();
      await fetch(other);
      expectKept('after Not Found');
      engine.reply = answers;
      await fetch(found);
      expectKept('after No answer');
      await fetch(other);
      expectNumbers('', '', '', 'after Found');
    },
  );

  test('FEAT-018 TC-2: money above 0 with at most 2 decimals', () {
    const cases = {
      null: [
        '', ' ', '200000', ' 200000 ', '0.01', '.5', '5.', '1500.50', //
        '000200', '90071992547409.91',
      ],
      MoneySlip.notNumber: [
        '.', '-', 'abc', '₹200', '1e5', '1.2.3', '+5', '२००', //
      ],
      MoneySlip.notAboveZero: ['0', '0.00', '0.000', '-1', '-0.001', '-0'],
      MoneySlip.tooManyDecimals: ['0.001', '1.000', '1500.505'],
      MoneySlip.tooLarge: ['90071992547409.92', '99999999999999999999999999'],
    };
    for (final MapEntry(key: slip, value: texts) in cases.entries) {
      for (final text in texts) {
        expect(moneySlip(text), slip, reason: '"$text"');
      }
    }
  });

  test('FEAT-018 TC-3: a whole quantity from 1 to 10,000,000', () {
    const cases = {
      null: ['', ' ', '1', ' 200 ', '007', '10000000'],
      QuantitySlip.notWhole: [
        '1.5', '1.0', '1.', '.', '-', 'abc', '1e3', '+1', '२', //
      ],
      QuantitySlip.outOfRange: [
        '0', '00', '-1', '10000001', '99999999999999999999999999', //
      ],
    };
    for (final MapEntry(key: slip, value: texts) in cases.entries) {
      for (final text in texts) {
        expect(quantitySlip(text), slip, reason: '"$text"');
      }
    }
  });

  test('FEAT-018 TC-13: commas count when they stand right', () {
    const right = [
      '2,00,000', '200,000', '1,000', '10,000', '1,00,000', '12,34,567', //
      '1,234,567', '1,00,00,000', '10,000,000',
    ];
    const wrong = [
      '2,0,00', '2,', ',200', '2,00', '2,00,00', '2,,000', '2000,000', //
      '1,234,56', '1,00,000,000', '123,45,678', '0,500', '2,00,000,', '9,65',
    ];
    for (final text in right) {
      expect(moneySlip(text), isNull, reason: text);
      expect(moneySlip('$text.50'), isNull, reason: '$text.50');
      expect(quantitySlip(text), isNull, reason: text);
    }
    for (final text in wrong) {
      expect(moneySlip(text), MoneySlip.notNumber, reason: text);
      expect(quantitySlip(text), QuantitySlip.notWhole, reason: text);
    }
    expect(moneySlip('1,000.5,0'), MoneySlip.notNumber);
    expect(moneySlip('1,000.505'), MoneySlip.tooManyDecimals);
    expect(quantitySlip('1,00,00,001'), QuantitySlip.outOfRange);
    expect(percentSlip('9,65'), PercentSlip.notNumber);
    expect(percentSlip('1,000'), PercentSlip.notNumber);
  });

  testWidgets('FEAT-018 TC-4: each wrong value gets its own message', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    for (final (field, right, messages) in [
      (amount, '200000', amountMessages),
      (quantity, '200', quantityMessages),
    ]) {
      for (final MapEntry(key: text, value: message) in messages.entries) {
        await type(tester, field, text);
        for (final one in messages.values) {
          expect(find.text(one), one == message ? findsOne : findsNothing);
        }
        final gap =
            tester.getRect(find.text(message)).top -
            tester.getRect(field).bottom;
        expect(gap, inInclusiveRange(0, AppSpace.m));
        expect(typed(tester, field), text);
        await type(tester, field, right);
        expect(find.text(message), findsNothing);
      }
    }
    await type(tester, amount, 'abc');
    await type(tester, quantity, '1.5');
    expect(find.text(amountMessages['abc']!), findsOne);
    expect(find.text(quantityMessages['1.5']!), findsOne);
  });

  testWidgets('FEAT-018 TC-5: a half typed amount is not wrong yet', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    final message = find.text('Amount: enter more than 0.');
    for (final text in ['0', '0.', '0.0', '.0']) {
      await type(tester, amount, text);
      expect(message, findsNothing, reason: text);
      FocusManager.instance.primaryFocus!.unfocus();
      await tester.pumpAndSettle();
      expect(message, findsOne, reason: text);
    }
    await type(tester, amount, '0.00');
    expect(message, findsOne);
    await type(tester, amount, '.');
    expect(find.text(amountMessages['abc']!), findsNothing);
  });

  testWidgets('FEAT-018 TC-6: the typed values stay', (tester) async {
    await openAddForm(tester, engine);
    await type(tester, amount, '200000');
    await type(tester, quantity, '200');
    for (final time in ['first', 'second']) {
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      expectTyped(tester, '2,00,000', '200', '$time Fetch');
    }
    await tester.ensureVisible(clear);
    await tester.tap(clear);
    await tester.pumpAndSettle();
    expectTyped(tester, '2,00,000', '200', 'the cross of the ISIN');
    await tap(tester, ledgerTab);
    expect(amount, findsNothing);
    await tap(tester, addTab);
    expectTyped(tester, '2,00,000', '200', 'LEDGER and back');
    await back(tester);
    expect(amount, findsNothing);
    await tap(tester, addTab);
    expectTyped(tester, '2,00,000', '200', 'Back and ADD FORM');
  });

  testWidgets('FEAT-018 TC-7: Next goes from the amount to the quantity', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await openAddForm(tester, engine);
    await tester.ensureVisible(amount);
    await tester.showKeyboard(amount);
    tester.view.viewInsets = const FakeViewPadding(bottom: 260);
    await tester.pumpAndSettle();
    await tester.testTextInput.receiveAction(TextInputAction.next);
    await tester.pumpAndSettle();
    expect(tester.widget<TextField>(quantity).focusNode!.hasFocus, isTrue);
    await tester.enterText(quantity, '1.5');
    await tester.pumpAndSettle();
    for (final part in [quantity, find.text(quantityMessages['1.5']!)]) {
      expect(tester.getRect(part).bottom, lessThan(380));
    }
  });

  testWidgets('FEAT-018 TC-8: a screen reader hears names and mistakes', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openAddForm(tester, engine);
    await tester.tap(eye);
    await type(tester, amount, '-5');
    await type(tester, quantity, '1.5');
    for (final (name, value, message) in [
      ('Target Invested (₹)', '-5', amountMessages['-5']!),
      ('Planned Quantity', '1.5', quantityMessages['1.5']!),
    ]) {
      final read = [
        for (final node in tester.semantics.simulatedAccessibilityTraversal())
          if (node.label.startsWith(name)) node,
      ];
      expect(read.single.value, value);
      expect(read.single.validationResult, SemanticsValidationResult.invalid);
      expect(
        tester.getSemantics(find.text(message)).flagsCollection.isLiveRegion,
        isTrue,
      );
    }
    expect(
      tester.widget<TextField>(amount).keyboardType,
      const TextInputType.numberWithOptions(decimal: true),
    );
    expect(
      tester.widget<TextField>(quantity).keyboardType,
      TextInputType.number,
    );
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    for (final (at, (width, letters)) in const [
      (320.0, TextScaler.linear(2)),
      (320.0, Android14Letters()),
      (320.0, TextScaler.noScaling),
      (360.0, TextScaler.linear(1.3)),
    ].indexed) {
      testWidgets(
        'FEAT-018 TC-9 ${'abcd'[at]}: all fits at $width dp, $letters',
        (tester) async {
          tester.view.physicalSize = Size(width, 915);
          tester.view.devicePixelRatio = 1;
          addTearDown(tester.view.reset);
          await openAddForm(tester, engine, letters: letters);
          for (final (money, units) in [
            ('', ''),
            ('200000.50', '10000000'),
            ('abc', '1.5'),
          ]) {
            await type(tester, amount, money);
            await type(tester, quantity, units);
            for (final field in [amount, quantity]) {
              final line = tester.state<ScrollableState>(
                find.descendant(of: field, matching: find.byType(Scrollable)),
              );
              expect(line.position.maxScrollExtent, 0, reason: '$money $units');
            }
            expect(tester.takeException(), isNull, reason: '$money $units');
          }
          final first = tester.getRect(find.text(amountMessages['abc']!));
          final stacked =
              tester.getRect(quantity).top > tester.getRect(amount).bottom;
          expect(first.top, greaterThan(tester.getRect(amount).bottom));
          if (stacked) {
            expect(first.bottom, lessThan(tester.getRect(quantity).top));
          }
        },
      );
    }
  });
}
