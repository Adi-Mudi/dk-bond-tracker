import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/usecases/percent_slip.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat008_ledger_first_test.dart' show addTab, back, ledgerTab, tap;
import 'feat009_fetch_test.dart'
    show FakeEngine, answer, clear, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show Android14Letters, loadFonts;
import 'feat009_risk_test.dart' show box, inBox;

const example = 'e.g. 9.65';
const notNumber = 'Use only numbers and a point, for example 9.65.';
const outOfRange = 'Enter a number from 0 to 100.';
const tooManyDecimals = 'Use at most 2 decimals, for example 9.65.';

final yieldField = find.bySemanticsLabel(RegExp(r'^Expected Yield \(%\)'));
final yieldInput = find.byWidgetPredicate(
  (part) => part is TextField && part.decoration?.hintText == example,
);

final couponBox = find.descendant(
  of: box('Coupon (%)'),
  matching: find.byWidgetPredicate(
    (part) => part is DecoratedBox && part.decoration is BoxDecoration,
  ),
);

String typed(WidgetTester tester) =>
    tester.widget<TextField>(yieldInput).controller!.text;

Future<void> type(WidgetTester tester, String text) async {
  await tester.ensureVisible(yieldInput);
  await tester.enterText(yieldInput, text);
  await tester.pumpAndSettle();
}

void setScreen(WidgetTester tester, Size size) {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
}

void main() {
  late FakeEngine engine;
  setUp(
    () => engine = FakeEngine(
      (request) async => ok(answer(request.url.queryParameters['isin']!)),
    ),
  );

  testWidgets('FEAT-013 TC-1: beside Coupon, empty, never filled by Fetch', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    expect(typed(tester), isEmpty);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(inBox('Coupon (%)', '9.50'), findsOne);
    expect(typed(tester), isEmpty);
    final coupon = tester.getRect(box('Coupon (%)'));
    final field = tester.getRect(yieldInput);
    expect(field.left, greaterThan(coupon.right));
    expect(field.top, inInclusiveRange(coupon.top, coupon.bottom));
  });

  test('FEAT-013 TC-2: a number from 0 to 100 with at most 2 decimals', () {
    const right = [
      '', ' ', '0', '0.00', '.5', '9', '9.', '9.6', '9.65', ' 9.65 ', //
      '09.65', '100', '100.00',
    ];
    for (final text in right) {
      expect(percentSlip(text), isNull, reason: '"$text"');
    }
    const wrong = {
      PercentSlip.notNumber: [
        '.', '-', 'abc', '9,65', '9.6.5', '9 65', '9%', '1e1', '+9', 'NaN', //
        '९',
      ],
      PercentSlip.outOfRange: ['-1', '-0', '100.01', '100.001', '101', '965'],
      PercentSlip.tooManyDecimals: ['9.655', '0.001', '9.650', '.123'],
    };
    for (final MapEntry(key: slip, value: texts) in wrong.entries) {
      for (final text in texts) {
        expect(percentSlip(text), slip, reason: '"$text"');
      }
    }
  });

  testWidgets('FEAT-013 TC-3: a wrong value gets its message at the field', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    const cases = {
      'abc': notNumber,
      '101': outOfRange,
      '9.655': tooManyDecimals,
    };
    for (final MapEntry(key: text, value: message) in cases.entries) {
      await type(tester, text);
      for (final one in cases.values) {
        expect(find.text(one), one == message ? findsOne : findsNothing);
      }
      final gap =
          tester.getRect(find.text(message)).top -
          tester.getRect(yieldInput).bottom;
      expect(gap, inInclusiveRange(0, AppSpace.m));
      expect(typed(tester), text);
      await type(tester, '9.65');
      expect(find.text(message), findsNothing);
    }
  });

  testWidgets('FEAT-013 TC-4: a point alone is wrong only after typing ends', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await type(tester, '.');
    expect(find.text(notNumber), findsNothing);
    FocusManager.instance.primaryFocus!.unfocus();
    await tester.pumpAndSettle();
    expect(find.text(notNumber), findsOne);
  });

  testWidgets('FEAT-013 TC-5: the typed value stays', (tester) async {
    await openAddForm(tester, engine);
    await type(tester, '9.65');
    for (final time in ['first', 'second']) {
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      expect(typed(tester), '9.65', reason: '$time Fetch');
    }
    await tester.tap(clear);
    await tester.pumpAndSettle();
    expect(typed(tester), '9.65', reason: 'the cross of the ISIN');
    await tap(tester, ledgerTab);
    expect(yieldInput, findsNothing);
    await tap(tester, addTab);
    expect(typed(tester), '9.65', reason: 'LEDGER and back');
    await back(tester);
    expect(yieldInput, findsNothing);
    await tap(tester, addTab);
    expect(typed(tester), '9.65', reason: 'Back and ADD FORM');
  });

  testWidgets('FEAT-013 TC-6: white with a green line, no tag', (tester) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    final look = tester.widget<TextField>(yieldInput).decoration!;
    expect(look.fillColor, AppColor.surface);
    expect(look.enabledBorder!.borderSide.color, AppColor.accent);
    expect(look.hintText, example);
    final fact = tester.widget<DecoratedBox>(couponBox);
    expect((fact.decoration as BoxDecoration).color, AppColor.canvas);
    expect(find.text('auto'), findsNothing);
    expect(find.text('you enter'), findsNothing);
  });

  testWidgets('FEAT-013 TC-7: the keyboard hides neither field nor message', (
    tester,
  ) async {
    setScreen(tester, const Size(360, 640));
    await openAddForm(tester, engine);
    await tester.ensureVisible(yieldInput);
    await tester.showKeyboard(yieldInput);
    tester.view.viewInsets = const FakeViewPadding(bottom: 260);
    await tester.pumpAndSettle();
    await tester.enterText(yieldInput, '101');
    await tester.pumpAndSettle();
    expect(tester.getRect(yieldInput).bottom, lessThan(380));
    expect(tester.getRect(find.text(outOfRange)).bottom, lessThan(380));
  });

  testWidgets('FEAT-013 TC-8: a screen reader hears name, value and mistake', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openAddForm(tester, engine);
    await type(tester, '101');
    final node = tester.getSemantics(yieldField);
    expect(node.value, '101');
    expect(node.validationResult, SemanticsValidationResult.invalid);
    final read = [
      for (final node in tester.semantics.simulatedAccessibilityTraversal())
        node.label,
    ];
    expect(read.where((text) => text.contains('Expected Yield')), hasLength(1));
    expect(
      tester.getSemantics(find.text(outOfRange)).flagsCollection.isLiveRegion,
      isTrue,
    );
    expect(
      tester.widget<TextField>(yieldInput).keyboardType,
      const TextInputType.numberWithOptions(decimal: true),
    );
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    for (final (at, (width, letters)) in const [
      (320.0, TextScaler.linear(2)),
      (320.0, TextScaler.noScaling),
      (320.0, Android14Letters()),
      (360.0, TextScaler.linear(1.3)),
    ].indexed) {
      testWidgets(
        'FEAT-013 TC-9 ${'abcd'[at]}: all fits at $width dp, $letters',
        (tester) async {
          setScreen(tester, Size(width, 915));
          await openAddForm(tester, engine, letters: letters);
          for (final text in ['', '100.00', 'abc', '101', '100.555']) {
            await type(tester, text);
            final line = tester.state<ScrollableState>(
              find.descendant(
                of: yieldInput,
                matching: find.byType(Scrollable),
              ),
            );
            expect(line.position.maxScrollExtent, 0, reason: text);
            expect(tester.takeException(), isNull, reason: text);
          }
        },
      );
    }

    for (final (at, (width, letters)) in const [
      (412.0, TextScaler.noScaling),
      (412.0, TextScaler.linear(1.15)),
      (412.0, TextScaler.linear(1.3)),
      (320.0, TextScaler.noScaling),
    ].indexed) {
      testWidgets(
        'FEAT-013 TC-10 ${'abcd'[at]}: Coupon is as tall as its neighbour at $width dp, $letters',
        (tester) async {
          setScreen(tester, Size(width, 915));
          await openAddForm(tester, engine, letters: letters);
          void expectLevel(String when) {
            final coupon = tester.getRect(couponBox);
            final field = tester.getRect(yieldInput);
            expect(coupon.top, moreOrLessEquals(field.top), reason: when);
            expect(coupon.bottom, moreOrLessEquals(field.bottom), reason: when);
            expect(field.height, greaterThanOrEqualTo(48), reason: when);
          }

          expectLevel('empty');
          await fetchIsin(tester, found);
          await tester.pumpAndSettle();
          expectLevel('found');
          await type(tester, '101');
          expectLevel('wrong');
        },
      );
    }
  });
}
