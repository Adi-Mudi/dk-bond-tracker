import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/usecases/value_per_unit.dart';
import 'package:app/features/watchlist/presentation/widgets/value_per_unit_row.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat008_ledger_first_test.dart' show addTab, ledgerTab, tap;
import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show Android14Letters, loadFonts;
import 'feat018_target_fields_test.dart' show amount, eye, quantity, type;

final row = find.byType(ValuePerUnitRow);

void expectShown(String value, {String? reason}) => expect(
  find.descendant(of: row, matching: find.text(value)),
  findsOne,
  reason: reason,
);

void main() {
  late FakeEngine engine;
  setUp(() => engine = FakeEngine((_) async => ok(answer(found))));

  test('FEAT-019 TC-1: worked out in paise, half a paisa goes up', () {
    for (final (money, units, paise) in [
      ('200000', '200', 100000),
      ('2,00,000', '1,000', 20000),
      ('200000', '3', 6666667),
      ('100000', '3', 3333333),
      ('0.01', '2', 1),
      ('0.01', '3', 0),
      ('1500.50', '1', 150050),
      ('0.3', '3', 10),
      ('1.15', '1', 115),
      ('.5', '1', 50),
      ('5.', '1', 500),
      ('90071992547409.91', '1', 9007199254740991),
      ('90071992547409.91', '7', 1286742750677284),
      ('90071992547409.91', '10000000', 900719925),
    ]) {
      expect(valuePerUnit(money, units), paise, reason: '$money ÷ $units');
    }
  });

  test('FEAT-019 TC-2: nothing while one of the two is missing or wrong', () {
    for (final (money, units) in [
      ('', ''), ('200000', ''), ('', '200'), (' ', '200'), //
      ('0', '200'), ('-5', '200'), ('abc', '200'), ('1.505', '200'), //
      ('2,0,00', '200'), ('200000', '0'), ('200000', '1.5'), //
      ('200000', '10000001'), ('90071992547409.92', '1'),
    ]) {
      expect(valuePerUnit(money, units), isNull, reason: '"$money" ÷ "$units"');
    }
  });

  test('FEAT-019 TC-3: a very large amount shows every paisa', () {
    for (final paise in [9007199254740991, 9007199254740899, 800000000000001]) {
      final digits = rupees(paise).replaceAll(RegExp(r'\D'), '');
      expect(digits, '$paise');
    }
    expect(rupees(5), '₹\u00a00.05');
    expect(rupees(-150), '-₹\u00a01.50');
  });

  testWidgets('FEAT-019 TC-4: the value follows the two fields', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await tester.tap(eye);
    expect(find.text('Value per unit'), findsOne);
    expect(find.text('= Target Invested ÷ Planned Quantity'), findsOne);
    expectShown('—', reason: 'both empty');
    await type(tester, amount, '2,00,000');
    expectShown('—', reason: 'no quantity');
    await type(tester, quantity, '200');
    expectShown('₹\u00a01,000');
    await type(tester, quantity, '3');
    expectShown('₹\u00a066,666.67');
    await type(tester, quantity, '1.5');
    expectShown('—', reason: 'wrong quantity');
    await type(tester, quantity, '200');
    await type(tester, amount, 'abc');
    expectShown('—', reason: 'wrong amount');
    await type(tester, amount, '0.01');
    expectShown('Below ₹\u00a00.01');
    await type(tester, amount, '1500.50');
    expectShown('₹\u00a07.50');
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expectShown('₹\u00a07.50', reason: 'after Fetch');
    await tap(tester, ledgerTab);
    await tap(tester, addTab);
    expectShown('₹\u00a07.50', reason: 'LEDGER and back');
    expect(tester.getRect(row).top, greaterThan(tester.getRect(amount).bottom));
  });

  testWidgets('FEAT-019 TC-5: read only, not to copy, read out once', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openAddForm(tester, engine);
    await tester.tap(eye);
    await tester.ensureVisible(row);
    await tester.pumpAndSettle();
    for (final part in [EditableText, InkWell, SelectionArea]) {
      expect(
        find.descendant(of: row, matching: find.byType(part)),
        findsNothing,
      );
    }
    List<String> read() => [
      for (final node in tester.semantics.simulatedAccessibilityTraversal())
        if (node.label.contains('Value per unit')) node.label,
    ];
    expect(read().single, contains('not available'));
    await type(tester, amount, '200000');
    await type(tester, quantity, '200');
    expect(read().single, contains('₹\u00a01,000'));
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
        'FEAT-019 TC-6 ${'abcd'[at]}: the longest value fits $width dp, $letters',
        (tester) async {
          tester.view.physicalSize = Size(width, 915);
          tester.view.devicePixelRatio = 1;
          addTearDown(tester.view.reset);
          await openAddForm(tester, engine, letters: letters);
          await tester.tap(eye);
          await type(tester, amount, '90071992547409.91');
          await type(tester, quantity, '1');
          expect(tester.takeException(), isNull);
          final value = find.descendant(
            of: row,
            matching: find.textContaining('₹'),
          );
          final place = tester.getRect(row);
          expect(place.expandToInclude(tester.getRect(value)), place);
        },
      );
    }
  });
}
