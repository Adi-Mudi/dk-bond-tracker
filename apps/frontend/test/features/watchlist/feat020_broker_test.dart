import 'package:app/features/watchlist/domain/usecases/broker_names.dart';
import 'package:app/features/watchlist/domain/usecases/typed_words.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat008_ledger_first_test.dart' show addTab, back, ledgerTab, tap;
import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show Android14Letters, loadFonts;
import 'feat018_target_fields_test.dart' show input, quantity, type, typed;

const names = ['GoldenPi', 'Grip Invest', 'IndiaBonds', 'Zerodha-Kite'];
const tooLong = 'Broker: use at most 60 characters.';
final broker = input('Type or select a broker');

Finder suggestion(String name) => find.widgetWithText(OutlinedButton, name);

void expectSuggested(List<String> some) {
  for (final name in names) {
    expect(
      suggestion(name),
      some.contains(name) ? findsOne : findsNothing,
      reason: name,
    );
  }
  expect(find.text('Or type any other name.'), findsNothing);
}

Future<void> enter(WidgetTester tester) async {
  await tester.ensureVisible(broker);
  await tester.tap(broker);
  await tester.pumpAndSettle();
}

void main() {
  late FakeEngine engine;
  setUp(() => engine = FakeEngine((_) async => ok(answer(found))));

  testWidgets('FEAT-020 TC-1: empty at first, Fetch never fills it', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    expect(typed(tester, broker), isEmpty);
    expectSuggested([]);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(typed(tester, broker), isEmpty);
    expect(
      tester.getRect(broker).top,
      greaterThan(tester.getRect(find.text('Value per unit')).bottom),
    );
  });

  test('FEAT-020 TC-2: names that fit, capitals and spaces do not count', () {
    for (final (typed, want) in [
      ('', <String>[]),
      ('  ', <String>[]),
      ('i', names),
      ('g', ['GoldenPi', 'Grip Invest']),
      (' GRIP', ['Grip Invest']),
      ('bond', ['IndiaBonds']),
      ('My bank', <String>[]),
      ('zerodha', ['Zerodha-Kite']),
      ('Kite', ['Zerodha-Kite']),
      ('Zerodha-Kite', <String>[]),
      (' zerodha-kite ', <String>[]),
    ]) {
      expect(brokerSuggestions(typed), want, reason: '"$typed"');
    }
  });

  test('FEAT-020 TC-3: at most 60 characters', () {
    expect(brokerTooLong('a' * 60), isFalse);
    expect(brokerTooLong('  ${'a' * 60}  '), isFalse);
    expect(brokerTooLong('த' * 60), isFalse);
    expect(brokerTooLong('😀' * 60), isFalse);
    expect(brokerTooLong('a' * 61), isTrue);
  });

  test('FEAT-020 TC-3: a name that nobody can read is no name', () {
    for (final text in ['', '\u200d', '\u3164', '\u200b\u2060', '--']) {
      expect(nameOf(text), isNull, reason: text);
    }
    expect(nameOf(' Grip '), 'Grip');
    expect(wordsOf('\u200d\u2800'), isNull);
    expect(wordsOf(' - '), '-');
  });

  testWidgets('FEAT-020 TC-4: one tap takes a name, it can be changed', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await enter(tester);
    expectSuggested([]);
    await tester.enterText(broker, 'gr');
    await tester.pumpAndSettle();
    expectSuggested(['Grip Invest']);
    await tester.ensureVisible(suggestion('Grip Invest'));
    await tester.tap(suggestion('Grip Invest'));
    await tester.pumpAndSettle();
    expect(typed(tester, broker), 'Grip Invest');
    expectSuggested([]);
    final value = tester.widget<TextField>(broker).controller!.value;
    expect(value.selection, const TextSelection.collapsed(offset: 11));
    await enter(tester);
    await tester.enterText(broker, 'Grip Invest 2');
    await tester.pumpAndSettle();
    expect(typed(tester, broker), 'Grip Invest 2');
    expect(find.text(tooLong), findsNothing);
  });

  testWidgets('FEAT-020 TC-5: any other name is taken as it is', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    for (final name in ["O'Neil & Söhne (Chennai) 24x7", 'தங்கம்', '123']) {
      await type(tester, broker, name);
      expect(typed(tester, broker), name);
      expect(find.text(tooLong), findsNothing);
      expectSuggested([]);
    }
    await type(tester, broker, 'a' * 61);
    expect(find.text(tooLong), findsOne);
    expect(typed(tester, broker), 'a' * 61);
    await type(tester, broker, 'a' * 60);
    expect(find.text(tooLong), findsNothing);
  });

  testWidgets('FEAT-020 TC-6: suggestions go with the cursor, the name stays', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await type(tester, broker, 'g');
    expectSuggested(['GoldenPi', 'Grip Invest']);
    FocusManager.instance.primaryFocus!.unfocus();
    await tester.pumpAndSettle();
    expectSuggested([]);
    await type(tester, broker, 'My bank');
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(typed(tester, broker), 'My bank', reason: 'Fetch');
    await tap(tester, ledgerTab);
    await tap(tester, addTab);
    expect(typed(tester, broker), 'My bank', reason: 'LEDGER and back');
    await back(tester);
    await tap(tester, addTab);
    expect(typed(tester, broker), 'My bank', reason: 'Back and ADD FORM');
  });

  testWidgets(
    'FEAT-020 TC-10: names only after a typed letter, never on a tap',
    (tester) async {
      await openAddForm(tester, engine);
      for (final name in ['My bank', 'Kite', 'Zerodha-Kite']) {
        await type(tester, broker, name);
        FocusManager.instance.primaryFocus!.unfocus();
        await tester.pumpAndSettle();
        await enter(tester);
        expectSuggested([]);
        expect(typed(tester, broker), name);
      }
      await tester.enterText(broker, '');
      await tester.pumpAndSettle();
      expectSuggested([]);
      await tester.enterText(broker, 'i');
      await tester.pumpAndSettle();
      expectSuggested(names);
      await tester.enterText(broker, 'gr');
      await tester.pumpAndSettle();
      expectSuggested(['Grip Invest']);
      await tester.enterText(broker, 'g');
      await tester.pumpAndSettle();
      expectSuggested(['GoldenPi', 'Grip Invest']);
      await tester.enterText(broker, 'Kite');
      await tester.pumpAndSettle();
      expectSuggested(['Zerodha-Kite']);
      await tester.enterText(broker, 'My bank');
      await tester.pumpAndSettle();
      expectSuggested([]);
    },
  );

  testWidgets('FEAT-020 TC-11: room under the field only for shown names', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    double room(Finder field) =>
        tester.widget<TextField>(field).scrollPadding.bottom;
    await enter(tester);
    expect(room(broker), room(quantity), reason: 'a tap');
    await type(tester, broker, 'gr');
    final one = room(broker);
    await type(tester, broker, 'i');
    expect(room(broker), greaterThan(one), reason: 'four names');
    await type(tester, broker, 'My bank');
    expect(room(broker), room(quantity), reason: 'no name fits');
  });

  testWidgets('FEAT-020 TC-8: a screen reader hears field, names and mistake', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    tester.view.physicalSize = const Size(2400, 3600);
    addTearDown(tester.view.reset);
    await openAddForm(tester, engine);
    await type(tester, broker, 'i');
    List<SemanticsNode> named(String name) => [
      for (final node in tester.semantics.simulatedAccessibilityTraversal())
        if (node.label.startsWith(name)) node,
    ];
    expect(named('Broker Platform'), hasLength(1));
    for (final name in names) {
      expect(named(name).single.flagsCollection.isButton, isTrue);
    }
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await type(tester, broker, 'a' * 61);
    expect(
      named('Broker Platform').single.validationResult,
      SemanticsValidationResult.invalid,
    );
    expect(
      tester.getSemantics(find.text(tooLong)).flagsCollection.isLiveRegion,
      isTrue,
    );
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);

    for (final (at, (size, letters)) in const [
      (Size(360, 640), TextScaler.noScaling),
      (Size(412, 915), TextScaler.linear(2)),
      (Size(360, 800), TextScaler.linear(2)),
      (Size(320, 640), TextScaler.linear(2)),
    ].indexed) {
      testWidgets(
        'FEAT-020 TC-7 ${'abcd'[at]}: names above the keyboard, $size, $letters',
        (tester) async {
          tester.view.physicalSize = size;
          tester.view.devicePixelRatio = 1;
          addTearDown(tester.view.reset);
          await openAddForm(tester, engine, letters: letters);
          await tester.ensureVisible(quantity);
          await tester.showKeyboard(quantity);
          tester.view.viewInsets = const FakeViewPadding(bottom: 260);
          await tester.pumpAndSettle();
          await tester.testTextInput.receiveAction(TextInputAction.next);
          await tester.pumpAndSettle();
          expect(tester.widget<TextField>(broker).focusNode!.hasFocus, isTrue);
          expectSuggested([]);
          await tester.enterText(broker, 'i');
          await tester.pumpAndSettle();
          final page = tester.getRect(
            find.ancestor(of: broker, matching: find.byType(Scrollable)).first,
          );
          final fits = size.height > 640 || letters == TextScaler.noScaling;
          for (final name in fits ? names : names.take(1)) {
            expect(
              tester.getRect(suggestion(name)).bottom,
              lessThanOrEqualTo(size.height - 260),
              reason: name,
            );
          }
          expect(tester.getRect(broker).top, greaterThanOrEqualTo(page.top));
          if (!fits) {
            await tester.dragFrom(page.center, const Offset(0, -140));
            await tester.pumpAndSettle();
          }
          expect(
            tester.getRect(suggestion('Zerodha-Kite')).bottom,
            lessThanOrEqualTo(size.height - 260),
          );
          await tester.tap(suggestion('Zerodha-Kite'));
          await tester.pumpAndSettle();
          expect(typed(tester, broker), 'Zerodha-Kite');
        },
      );
    }

    for (final (at, (width, letters)) in const [
      (320.0, TextScaler.linear(2)),
      (360.0, TextScaler.linear(2)),
      (320.0, Android14Letters()),
      (320.0, TextScaler.noScaling),
      (412.0, TextScaler.noScaling),
    ].indexed) {
      testWidgets(
        'FEAT-020 TC-9 ${'abcde'[at]}: all fits at $width dp, $letters',
        (tester) async {
          tester.view.physicalSize = Size(width, 915);
          tester.view.devicePixelRatio = 1;
          addTearDown(tester.view.reset);
          await openAddForm(tester, engine, letters: letters);
          await type(tester, broker, 'i');
          expect(tester.takeException(), isNull);
          for (final name in names) {
            final place = tester.getRect(suggestion(name));
            expect(place.right, lessThanOrEqualTo(width - 16), reason: name);
            expect(place.height, greaterThanOrEqualTo(48), reason: name);
          }
          await type(tester, broker, 'a' * 61);
          expect(tester.takeException(), isNull);
        },
      );
    }
  });
}
