@Tags(['feat237'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:app/l10n/app_localizations_en.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;

final words = AppLocalizationsEn();

/// The names of the contract and the labels of the boxes, in form order.
final labels = {
  'company': words.factCompany,
  'rating': words.factRating,
  'couponPercent': words.factCoupon,
  'faceValue': words.factFaceValue,
  'payoutCycle': words.factPayoutCycle,
  'issuerType': words.factIssuerType,
  'listingStatus': words.factListingStatus,
  'maturityDate': words.factMaturityDate,
  'creditDay': words.factCreditDay,
  'secured': words.factSecured,
};
const five = [
  'rating',
  'couponPercent',
  'payoutCycle',
  'maturityDate',
  'creditDay',
];

String line(Iterable<String> names) =>
    words.olderFacts(names.map((name) => labels[name]!).join(', '));

final anyLine = find.textContaining(
  words.olderFacts('|').split('|').first.trim(),
);

Map<String, Object?> older(List<String> names) => {
  'staleData': names.isNotEmpty,
  'olderFacts': names,
};

Future<void> show(
  WidgetTester tester,
  Map<String, Object?> facts, {
  TextScaler letters = TextScaler.noScaling,
}) async {
  final engine = FakeEngine((_) async => ok({...answer(found), ...facts}));
  await openAddForm(tester, engine, letters: letters);
  await fetchIsin(tester, found);
  await tester.pumpAndSettle();
}

void main() {
  setUpAll(loadFonts);

  testWidgets('FEAT237 AC-3 TC9 older facts have one line under Found', (
    tester,
  ) async {
    await show(tester, {
      ...older(['maturityDate']),
      'unrated': true,
      'secured': false,
    });
    final text = find.text(line(['maturityDate']));
    expect(text, findsOne);
    final top = tester.getTopLeft(text).dy;
    final signs = find.textContaining('2 risk signs');
    expect(top, greaterThan(tester.getBottomLeft(find.text('Found')).dy));
    expect(top, greaterThan(tester.getBottomLeft(signs).dy));
    expect(tester.widget<Text>(text).style?.color, AppColor.slate);
  });

  test('FEAT237 AC-3 TC54 the line has the words of the Developer', () {
    expect(
      line(['rating', 'maturityDate']),
      'Bond website down. This is old data: Rating, Maturity Date.',
    );
  });

  for (final MapEntry(key: name, value: fresh) in {
    'an empty list': older([]),
    'no list': {'staleData': false},
    'a name of a newer contract': older(['somethingNew']),
  }.entries) {
    testWidgets('FEAT237 AC-3 TC9 $name gives no such line', (tester) async {
      await show(tester, fresh);
      expect(find.text('Found'), findsOne);
      expect(anyLine, findsNothing);
    });
  }

  for (final names in [
    ['maturityDate'],
    ['rating', 'maturityDate'],
    five,
    labels.keys.toList(),
  ]) {
    testWidgets('FEAT237 AC-3 TC54 ${names.length} names by their labels', (
      tester,
    ) async {
      await show(tester, older(names));
      expect(find.text(line(names)), findsOne);
      expect(anyLine, findsOne);
    });

    for (final scale in [1.0, 2.0]) {
      testWidgets(
        'FEAT237 XC-11 TC36 ${names.length} names not cut, letters x$scale',
        (tester) async {
          final handle = tester.ensureSemantics();
          tester.view.physicalSize = const Size(320, 800);
          tester.view.devicePixelRatio = 1;
          addTearDown(tester.view.reset);
          await show(tester, older(names), letters: TextScaler.linear(scale));
          final text = find.text(line(names));
          await tester.ensureVisible(text);
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
          final box = tester.getRect(text);
          expect(box.left, greaterThanOrEqualTo(0));
          expect(box.right, lessThanOrEqualTo(320));
          final drawn = tester.renderObject<RenderParagraph>(
            find.descendant(of: text, matching: find.byType(RichText)),
          );
          expect(drawn.didExceedMaxLines, isFalse);
          expect(drawn.textSize.height, lessThanOrEqualTo(box.height + 0.1));
          if (names.length >= 5) {
            expect(box.height, greaterThan(24 * scale));
          }
          final spoken = tester.semantics
              .simulatedAccessibilityTraversal()
              .map((node) => node.label)
              .toList();
          expect(spoken.where((one) => one == line(names)), hasLength(1));
          expect(
            spoken.indexOf(line(names)),
            greaterThan(spoken.indexOf('Found')),
          );
          expect(spoken, contains('Found'));
          handle.dispose();
        },
      );
    }
  }
}
