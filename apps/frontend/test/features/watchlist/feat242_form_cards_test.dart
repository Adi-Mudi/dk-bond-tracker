import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/card_band.dart';
import 'package:app/features/watchlist/presentation/widgets/add_bond_form.dart';
import 'package:app/features/watchlist/presentation/widgets/edit_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/save_bar.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart' show fetchIsin, found, isinInput;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat018_target_fields_test.dart' show amount, type;
import 'feat021_save_test.dart' show yieldField;
import 'feat022_card_line_test.dart' show line, lineOf, tall;
import 'feat034_details_test.dart' show dots;
import 'feat240_cases_test.dart' show contrast;
import 'feat242_own_values_test.dart' show openField, pencil, tapOn;
import 'feat242_shared_card_test.dart' show looseBoxes, openDetails, openForm;

final cards = find.descendant(
  of: find.byType(AddBondForm),
  matching: find.byType(AppCard),
);
final bands = find.byType(CardBand);
const titles = [
  'A. IDENTITY',
  'B. FINANCIAL ECONOMICS',
  'C. STRUCTURE & TERMS',
  'D. TARGET PARAMETERS',
];

BoxDecoration drawn(WidgetTester tester, Finder box) =>
    tester.widget<Container>(box).decoration! as BoxDecoration;

Finder tagBox(String tag) =>
    find.ancestor(of: find.text(tag), matching: find.byType(Container)).first;

Future<void> openFound(WidgetTester tester) async {
  await openForm(tester);
  await fetchIsin(tester, found);
  await tester.pumpAndSettle();
}

Future<void> openEdit(WidgetTester tester) async {
  await openDetails(tester);
  await tapOn(tester, dots);
  await tapOn(tester, find.text('Edit target'));
}

/// The five cards from top to bottom, 24 dp apart, and what is below them.
void expectFiveCards(WidgetTester tester, String save) {
  expect(cards, findsNWidgets(5));
  expect(bands, findsNWidgets(4));
  final all = [for (var at = 0; at < 5; at++) tester.getRect(cards.at(at))];
  for (var at = 0; at < 5; at++) {
    expect(lineOf(tester, cards.at(at)), line(AppColor.cardLine));
    if (at == 0) continue;
    expect(all[at].top - all[at - 1].bottom, 24, reason: 'above card $at');
    expect(
      find.descendant(of: cards.at(at), matching: find.text(titles[at - 1])),
      findsOne,
    );
  }
  for (final inside in ['Add Bond to Watchlist', 'Quick ISIN Lookup']) {
    expect(
      find.descendant(of: cards.first, matching: find.text(inside)),
      findsOne,
    );
  }
  for (final text in [save, 'Cancel']) {
    expect(find.descendant(of: cards, matching: find.text(text)), findsNothing);
    expect(tester.getRect(find.text(text)).top, greaterThan(all.last.bottom));
  }
  expect(looseBoxes(tester), isEmpty);
}

void main() {
  testWidgets('FEAT242 XC18 TC66 the Add form has five cards', (tester) async {
    tall(tester);
    await openForm(tester);
    expectFiveCards(tester, 'Save to Watchlist');
    final bought = find.text('I already bought this bond');
    expect(find.descendant(of: cards, matching: bought), findsNothing);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expectFiveCards(tester, 'Save to Watchlist');
    expect(
      find.descendant(of: cards.first, matching: find.text('Found')),
      findsOne,
    );
  });

  testWidgets('FEAT242 XC18 TC67 the grey title over the full width', (
    tester,
  ) async {
    tall(tester);
    await openForm(tester);
    for (var at = 0; at < 4; at++) {
      final band = tester.getRect(bands.at(at));
      final card = tester.getRect(cards.at(at + 1));
      expect(band.topLeft - card.topLeft, const Offset(2, 2));
      expect(band.right, card.right - 2);
      final box = drawn(
        tester,
        find
            .descendant(of: bands.at(at), matching: find.byType(Container))
            .first,
      );
      expect(box.color, AppColor.cardBand);
      final under = (box.border! as Border).bottom;
      expect((under.color, under.width), (AppColor.cardLine, 1));
    }
    expect(find.text('All needed'), findsNWidgets(3));
    final optional = drawn(tester, tagBox('Optional'));
    expect(optional.color, AppColor.surface);
    expect((optional.border! as Border).top.color, AppColor.cardLine);
    expect(
      tester.widget<Text>(find.text('Optional')).style!.color,
      AppColor.slate,
    );
  });

  test('FEAT242 XC18 TC68 the words of the grey title can be read', () {
    for (final (text, back) in [
      (AppColor.accent, AppColor.cardBand),
      (AppColor.slate, AppColor.surface),
      (AppColor.onAccent, AppColor.accent),
    ]) {
      expect(contrast(text, back), greaterThanOrEqualTo(4.5));
    }
  });

  testWidgets('FEAT242 XC18 TC69 Save jumps to the wrong box in each card', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412, 700);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    Future<void> expectJump(int card, Finder field) async {
      // The cursor is somewhere else when Save is tapped.
      FocusManager.instance.primaryFocus?.unfocus();
      await tester.pumpAndSettle();
      await tapOn(tester, find.text('Save to Watchlist'));
      expect(find.descendant(of: cards.at(card), matching: field), findsOne);
      final shown = tester.widget(field);
      final focus = shown is TextField
          ? shown.focusNode!
          : (shown as EditableText).focusNode;
      expect(focus.hasFocus, isTrue);
      final page = tester.getRect(find.byType(FormPlace));
      final place = tester.getRect(field);
      expect(place.top, greaterThanOrEqualTo(page.top), reason: 'card $card');
      expect(place.bottom, lessThanOrEqualTo(page.bottom));
    }

    await openForm(tester);
    await expectJump(0, isinInput);
    for (final (card, name, wrong) in [
      (1, 'Company Name', 'x' * 300),
      (2, 'Coupon (%)', '950'),
      (3, 'Interest Credit Day', '40'),
    ]) {
      await openFound(tester);
      await tapOn(tester, pencil(name));
      await tester.enterText(openField, wrong);
      await tester.testTextInput.receiveAction(TextInputAction.done);
      await tester.pumpAndSettle();
      await expectJump(card, openField);
    }
    for (final (card, field) in [(2, yieldField), (4, amount)]) {
      await openFound(tester);
      await type(tester, field, 'abc');
      await expectJump(card, field);
    }
  });

  testWidgets('FEAT242 XC18 TC70 Edit target has the same five cards', (
    tester,
  ) async {
    tall(tester);
    await openEdit(tester);
    expectFiveCards(tester, 'Save changes');
    expect(find.text('I already bought this bond'), findsNothing);
    expect(find.byType(SaveBar), findsOne);
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT242 XC18 TC71 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tall(tester, width: 320);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await openFound(tester);
      expect(cards, findsNWidgets(5));
      expect(tester.takeException(), isNull);
      await openEdit(tester);
      expect(cards, findsNWidgets(5));
      expect(tester.takeException(), isNull);
    });
  });
}
