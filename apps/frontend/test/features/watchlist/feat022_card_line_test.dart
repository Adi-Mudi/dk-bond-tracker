import 'dart:async';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_order.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_ledger_test.dart' show fourBonds, infra, openLedger, power;
import 'feat240_cases_test.dart' show contrast;
import 'watchlist_fake.dart';

const watching = WatchedBond(
  id: 'w1',
  isin: 'INE000X01234',
  companyKey: 'finance',
  company: 'Example Finance Limited',
  tier: BondTier.watching,
);
const ended = WatchedBond(
  id: 'e1',
  isin: 'INE000V01238',
  companyKey: 'old',
  company: 'Example Old Limited',
  tier: BondTier.matured,
  daysLeft: -3,
);
const nameless = WatchedBond(
  id: 'n1',
  isin: 'INE000W01236',
  companyKey: 'nameless',
  tier: BondTier.watching,
  missing: {NeededBox.company},
);
final cards = find.byType(CompanyCard);

FakeWatchlist everyTier() => FakeWatchlist()
  ..pages = [
    LedgerPage(rows: [infra, power, watching, ended, nameless], watching: 5),
  ];

void tall(WidgetTester tester, {double width = 412}) {
  tester.view.physicalSize = Size(width, 4000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
}

/// The outline of the card or grey card [frame].
Border lineOf(WidgetTester tester, Finder frame) {
  final box = tester
      .widgetList<Container>(
        find.descendant(of: frame, matching: find.byType(Container)),
      )
      .first
      .decoration;
  return (box! as BoxDecoration).border! as Border;
}

Matcher line(Color color) => isA<Border>()
    .having((one) => one.isUniform, 'the same on all four sides', isTrue)
    .having((one) => one.top.color, 'colour', color)
    .having((one) => one.top.width, 'width', 2);

void main() {
  testWidgets(
    'FEAT022 AC7 TC35 FEAT242 XC16 TC57 the line of a card in every state',
    (tester) async {
      tall(tester);
      await openLedger(tester, everyTier());
      expect(find.text('Company name missing'), findsOne);
      expect(cards, findsNWidgets(5));
      for (final (at, color) in [
        AppColor.error,
        AppColor.cardLine,
        AppColor.cardLine,
        AppColor.cardLine,
        AppColor.cardLine,
      ].indexed) {
        expect(lineOf(tester, cards.at(at)), line(color), reason: 'card $at');
      }
    },
  );

  testWidgets('FEAT022 AC7 TC36 a dangerous card keeps its thick left edge', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, everyTier());
    for (var at = 0; at < 5; at++) {
      final clip = find
          .descendant(of: cards.at(at), matching: find.byType(ClipRRect))
          .first;
      final edge = Rect.fromLTWH(0, 0, 5, tester.getSize(clip).height);
      final painted = paints
        ..something(
          (method, arguments) =>
              method == #drawRect &&
              arguments[0] == edge &&
              (arguments[1] as Paint).color.toARGB32() ==
                  AppColor.error.toARGB32(),
        );
      expect(clip, at == 0 ? painted : isNot(painted), reason: 'card $at');
      expect(
        tester.widget<ClipRRect>(clip).borderRadius,
        BorderRadius.circular(AppRadius.card),
        reason: 'edge and line end in the same round corner',
      );
    }
  });

  testWidgets('FEAT022 AC7 TC37 the space between two company cards', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, fourBonds());
    final all = [for (var at = 0; at < 3; at++) tester.getRect(cards.at(at))];
    expect(all[1].top - all[0].bottom, 24);
    expect(all[2].top - all[1].bottom, 24);
    final alert = tester.getRect(find.byType(AlertCard));
    final chips = tester.getRect(find.byType(GroupChips));
    final sort = tester.getRect(find.byType(SortMenu));
    expect(chips.top - alert.bottom, 12, reason: 'all else keeps its space');
    expect(all[0].top - sort.bottom, 12);
  });

  testWidgets('FEAT041 AC1 TC2 the grey cards have the same line and space', (
    tester,
  ) async {
    tall(tester);
    final gate = Completer<void>();
    await openLedger(tester, fourBonds()..hold = () => gate.future);
    final grey = find.descendant(
      of: find.byType(LoadingCards),
      matching: find.byType(AppCard),
    );
    expect(grey, findsNWidgets(3));
    for (var at = 0; at < 3; at++) {
      expect(lineOf(tester, grey.at(at)), line(AppColor.cardLine));
    }
    final (first, second) = (
      tester.getRect(grey.at(0)),
      tester.getRect(grey.at(1)),
    );
    expect(second.top - first.bottom, 24);
    gate.complete();
    await tester.pumpAndSettle();
    final card = tester.getRect(cards.first);
    expect((card.left, card.right), (first.left, first.right));
  });

  test('FEAT022 AC7 TC38 the line can be seen on page and card', () {
    for (final color in [AppColor.cardLine, AppColor.error]) {
      for (final back in [AppColor.canvas, AppColor.surface]) {
        expect(contrast(color, back), greaterThanOrEqualTo(3));
      }
    }
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT022 AC7 XC2 TC39 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tall(tester, width: 320);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await openLedger(tester, everyTier());
      expect(tester.takeException(), isNull);
      expect(lineOf(tester, cards.first), line(AppColor.error));
    });
  });
}
