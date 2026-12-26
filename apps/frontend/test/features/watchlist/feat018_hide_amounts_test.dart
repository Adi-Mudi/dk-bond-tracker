import 'package:app/features/watchlist/presentation/widgets/owner_field.dart';
import 'package:app/features/watchlist/presentation/widgets/value_per_unit_row.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show Android14Letters, loadFonts;
import 'feat018_target_fields_test.dart'
    show amount, eye, quantity, type, typed;

const dots = '₹ ••••';
final amountDots = find.descendant(
  of: find.ancestor(of: amount, matching: find.byType(Stack)).first,
  matching: find.text(dots),
);
final unitDots = find.descendant(
  of: find.byType(ValuePerUnitRow),
  matching: find.text(dots),
);

double? opacity(WidgetTester tester, Finder field) =>
    tester.widget<TextField>(field).style?.color?.a;

Future<void> leave(WidgetTester tester) async {
  FocusManager.instance.primaryFocus!.unfocus();
  await tester.pumpAndSettle();
}

void main() {
  late FakeEngine engine;
  setUp(() => engine = FakeEngine((_) async => ok(answer(found))));

  testWidgets('FEAT-018 TC-14: the closed eye hides the target amount', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    expect(eye, findsOne);
    expect(find.text(dots), findsNothing, reason: 'empty hides nothing');
    await type(tester, amount, '200000');
    expect(amountDots, findsNothing, reason: 'the cursor is in it');
    expect(opacity(tester, amount), isNot(0));
    await type(tester, quantity, '200');
    expect(amountDots, findsOne);
    expect(opacity(tester, amount), 0);
    expect(opacity(tester, quantity), isNot(0));
    expect(typed(tester, quantity), '200');
    await tester.tap(amount);
    await tester.pumpAndSettle();
    expect(amountDots, findsNothing);
    expect(opacity(tester, amount), isNot(0));
    expect(typed(tester, amount), '2,00,000');
    await leave(tester);
    expect(amountDots, findsOne);
    await tester.tap(eye);
    await tester.pumpAndSettle();
    expect(find.text(dots), findsNothing);
    expect(opacity(tester, amount), isNot(0));
    await tester.tap(find.byTooltip('Hide amounts'));
    await tester.pumpAndSettle();
    expect(amountDots, findsOne);
    expect(typed(tester, amount), '2,00,000');
  });

  testWidgets('FEAT-018 TC-22: the cursor goes away with the keyboard', (
    tester,
  ) async {
    addTearDown(tester.view.reset);
    void keyboard(double height) =>
        tester.view.viewInsets = FakeViewPadding(bottom: height);
    Future<void> closed() async {
      await tester.pump(const Duration(milliseconds: 600));
      await tester.pumpAndSettle();
    }

    await openAddForm(tester, engine);
    await type(tester, amount, '200000');
    keyboard(800);
    await tester.pumpAndSettle();
    keyboard(300);
    await tester.pumpAndSettle();
    expect(amountDots, findsNothing, reason: 'the keyboard still moves');
    keyboard(0);
    await closed();
    expect(amountDots, findsOne);
    expect(typed(tester, amount), '2,00,000');
    final fields = find.descendant(
      of: find.byType(OwnerField),
      matching: find.byType(TextField),
    );
    expect(fields, findsNWidgets(4));
    for (var at = 0; at < 4; at++) {
      final focus = tester.widget<TextField>(fields.at(at)).focusNode!;
      await tester.ensureVisible(fields.at(at));
      await tester.tap(fields.at(at));
      keyboard(800);
      await tester.pumpAndSettle();
      expect(focus.hasFocus, isTrue, reason: 'field $at');
      keyboard(0);
      await closed();
      expect(focus.hasFocus, isFalse, reason: 'field $at');
    }
  });

  testWidgets('FEAT-018 TC-25: turning the phone keeps the cursor', (
    tester,
  ) async {
    addTearDown(tester.view.reset);
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(412, 915);
    await openAddForm(tester, engine);
    await type(tester, amount, '200000');
    tester.view.viewInsets = const FakeViewPadding(bottom: 300);
    await tester.pumpAndSettle();
    tester.view.viewInsets = FakeViewPadding.zero;
    tester.view.physicalSize = const Size(915, 412);
    await tester.pump(const Duration(milliseconds: 300));
    tester.view.viewInsets = const FakeViewPadding(bottom: 200);
    await tester.pump(const Duration(seconds: 1));
    await tester.pumpAndSettle();
    expect(tester.widget<TextField>(amount).focusNode!.hasFocus, isTrue);
    expect(typed(tester, amount), '2,00,000');
    tester.view.viewInsets = FakeViewPadding.zero;
    await tester.pump(const Duration(milliseconds: 600));
    await tester.pumpAndSettle();
    expect(amountDots, findsOne);
  });

  group('the keyboard closed, the cursor waits', () {
    Future<FocusNode> closedKeyboard(WidgetTester tester) async {
      addTearDown(tester.view.reset);
      await openAddForm(tester, engine);
      await type(tester, amount, '200000');
      tester.view.viewInsets = const FakeViewPadding(bottom: 800);
      await tester.pumpAndSettle();
      tester.view.viewInsets = FakeViewPadding.zero;
      await tester.pump();
      return tester.widget<TextField>(amount).focusNode!;
    }

    testWidgets('FEAT-018 TC-29: for half a second', (tester) async {
      final focus = await closedKeyboard(tester);
      await tester.pump(const Duration(milliseconds: 499));
      expect(focus.hasFocus, isTrue);
      await tester.pump(const Duration(milliseconds: 1));
      await tester.pump();
      expect(focus.hasFocus, isFalse);
    });

    testWidgets('FEAT-018 TC-30: a second tap keeps it', (tester) async {
      final focus = await closedKeyboard(tester);
      await tester.pump(const Duration(milliseconds: 200));
      await tester.tap(amount);
      await tester.pump(const Duration(seconds: 1));
      expect(focus.hasFocus, isTrue, reason: 'the keyboard opens slowly');
      tester.view.viewInsets = const FakeViewPadding(bottom: 800);
      await tester.pumpAndSettle();
      tester.view.viewInsets = FakeViewPadding.zero;
      await tester.pump(const Duration(milliseconds: 600));
      await tester.pumpAndSettle();
      expect(focus.hasFocus, isFalse, reason: 'closed again');
    });

    testWidgets('FEAT-018 TC-31: a new focus stops the wait', (tester) async {
      final focus = await closedKeyboard(tester);
      focus.unfocus();
      await tester.pump(const Duration(milliseconds: 200));
      focus.requestFocus();
      await tester.pump(const Duration(seconds: 1));
      expect(focus.hasFocus, isTrue);
    });

    testWidgets('FEAT-018 TC-32: leaving the page stops the wait', (
      tester,
    ) async {
      await closedKeyboard(tester);
      await tester.pumpWidget(const SizedBox());
    });
  });

  testWidgets('FEAT-018 TC-23: a hardware keyboard keeps the cursor', (
    tester,
  ) async {
    addTearDown(tester.view.reset);
    await openAddForm(tester, engine);
    await type(tester, amount, '200000');
    tester.view.padding = const FakeViewPadding(top: 40);
    await tester.pumpAndSettle();
    expect(tester.widget<TextField>(amount).focusNode!.hasFocus, isTrue);
    expect(amountDots, findsNothing);
    await tester.sendKeyEvent(LogicalKeyboardKey.tab);
    await tester.pumpAndSettle();
    expect(tester.widget<TextField>(quantity).focusNode!.hasFocus, isTrue);
    expect(amountDots, findsOne);
  });

  testWidgets('FEAT-018 TC-15: the closed eye hides the value per unit', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    expect(unitDots, findsNothing, reason: 'nothing to hide yet');
    await type(tester, amount, '200000');
    await type(tester, quantity, '200');
    expect(unitDots, findsOne);
    expect(find.text('₹\u00a01,000'), findsNothing);
    await type(tester, amount, '300000');
    expect(unitDots, findsOne, reason: 'also while the amount is typed');
    await tester.tap(eye);
    await tester.pumpAndSettle();
    expect(find.text('₹\u00a01,500'), findsOne);
  });

  testWidgets('FEAT-018 TC-16: a screen reader says hidden, never the value', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openAddForm(tester, engine);
    await type(tester, amount, '-5');
    await type(tester, quantity, '200');
    List<SemanticsNode> all() =>
        tester.semantics.simulatedAccessibilityTraversal().toList();
    SemanticsNode field() =>
        all().singleWhere((node) => node.label.startsWith('Target Invested ('));
    expect(field().value, 'hidden');
    expect(field().flagsCollection.isTextField, isTrue);
    expect(field().validationResult, SemanticsValidationResult.invalid);
    await type(tester, amount, '200000');
    await leave(tester);
    for (final node in all()) {
      for (final secret in ['2,00,000', '1,000', '•']) {
        expect('${node.label} ${node.value}', isNot(contains(secret)));
      }
    }
    expect(
      all().singleWhere((node) => node.label.contains('Value per unit')).label,
      contains('hidden'),
    );
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    tester.semantics.tap(
      find.semantics.byPredicate(
        (node) => node.label.startsWith('Target Invested ('),
      ),
    );
    await tester.pumpAndSettle();
    expect(field().value, '2,00,000');
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    for (final (at, (width, letters)) in const [
      (320.0, TextScaler.linear(2)),
      (320.0, Android14Letters()),
      (412.0, TextScaler.noScaling),
    ].indexed) {
      testWidgets(
        'FEAT-018 TC-17 ${'abcd'[at]}: the dots stand in place, $width $letters',
        (tester) async {
          tester.view.physicalSize = Size(width, 915);
          tester.view.devicePixelRatio = 1;
          addTearDown(tester.view.reset);
          await openAddForm(tester, engine, letters: letters);
          await type(tester, amount, '200000');
          final open = tester.getRect(amount);
          final text = tester.getRect(
            find.descendant(of: amount, matching: find.byType(EditableText)),
          );
          await leave(tester);
          expect(tester.takeException(), isNull);
          expect(tester.getSize(amount), open.size);
          final shown = tester.getRect(amountDots);
          final field = tester.getRect(amount);
          expect(shown.left - field.left, closeTo(text.left - open.left, 1));
          expect(shown.center.dy, closeTo(field.center.dy, 1));
        },
      );
    }
  });
}
