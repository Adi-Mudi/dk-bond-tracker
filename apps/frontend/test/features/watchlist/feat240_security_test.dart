@Tags(['feat240'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/security_box.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_risk_test.dart' show colorOf, inBox, show;

const charge = 'First ranking exclusive charge over the loans of the issuer';
const noAssets = 'No assets protect your money.';

Map<String, Object?> cover(num? percent, {String? covers, String? text}) => {
  'secured': true,
  'assetCover': {
    'percent': percent,
    'covers': percent == null ? null : covers ?? 'principal',
    'text': text,
  },
};

final more = find.widgetWithText(TextButton, 'More');

void main() {
  for (final (row, facts, tag, color, remark, hasMore) in [
    (
      'row 1',
      cover(110, text: charge),
      '110% covered',
      AppColor.success,
      'Assets cover 110% of principal.',
      true,
    ),
    (
      'row 2',
      cover(100, covers: 'principalAndInterest', text: charge),
      '100% covered',
      AppColor.success,
      'Assets cover 100% of principal and interest.',
      true,
    ),
    (
      'row 3',
      {'secured': true},
      'Cover not known',
      AppColor.warning,
      'Asset details not known.',
      false,
    ),
    (
      'row 4',
      cover(null, text: charge),
      'Cover not known',
      AppColor.warning,
      'Asset cover not known.',
      true,
    ),
    (
      'row 5',
      cover(80),
      '80% covered',
      AppColor.warning,
      'Assets cover 80% of principal.',
      true,
    ),
    (
      'row 14',
      cover(99.999, text: charge),
      '99.99% covered',
      AppColor.warning,
      'Assets cover 99.99% of principal.',
      true,
    ),
    (
      'row 16',
      cover(60, text: charge),
      '60% covered',
      AppColor.error,
      'Assets cover 60% of principal.',
      true,
    ),
  ]) {
    testWidgets('FEAT240 XC15 XC19 TC49 TC50 TC52 TC63 TC66 $row', (
      tester,
    ) async {
      await show(tester, facts);
      expect(inBox('Security', 'Secured'), findsOne);
      expect(inBox('Security', tag), findsOne);
      expect(colorOf(tester, tag), color);
      expect(
        tester.getRect(find.text(tag)).right,
        greaterThan(
          tester.getRect(find.widgetWithText(FactBox, 'Security')).right -
              32 -
              48,
        ),
      );
      expect(
        colorOf(tester, remark),
        remark == 'Asset details not known.'
            ? AppColor.warning
            : AppColor.slate,
      );
      expect(more, hasMore ? findsOne : findsNothing);
      expect(
        find.text('1 risk sign: Low asset cover'),
        color == AppColor.error ? findsOne : findsNothing,
      );
    });
  }

  testWidgets(
    'FEAT240 XC15 TC50 TC65 rows 6 and 7 Unsecured is red and has no More',
    (tester) async {
      await show(tester, {...cover(110), 'secured': false});
      expect(inBox('Security', 'Unsecured'), findsOne);
      expect(colorOf(tester, 'Unsecured'), AppColor.error);
      expect(colorOf(tester, noAssets), AppColor.error);
      expect(find.textContaining('covered'), findsNothing);
      expect(more, findsNothing);
    },
  );

  testWidgets(
    'FEAT240 XC15 TC50 TC65 TC67 rows 8 and 17 a government bond has the same signs',
    (tester) async {
      await show(tester, {'issuerType': 'government', 'secured': false});
      expect(colorOf(tester, 'Unsecured'), AppColor.error);
      expect(colorOf(tester, noAssets), AppColor.error);
      await show(tester, {'issuerType': 'government', ...cover(60)});
      expect(inBox('Security', 'Secured'), findsOne);
      expect(colorOf(tester, '60% covered'), AppColor.error);
      expect(find.text('Assets cover 60% of principal.'), findsOne);
      expect(find.text('1 risk sign: Low asset cover'), findsOne);
    },
  );

  test('FEAT240 XC19 TC64 the number is rounded down and fits its colour', () {
    for (final (percent, words, step) in [
      (100.0, '100', CoverStep.full),
      (99.6, '99.6', CoverStep.partly),
      (64.1, '64.1', CoverStep.low),
      (75.0, '75', CoverStep.partly),
      (74.9999, '74.99', CoverStep.low),
      (74.9, '74.9', CoverStep.low),
      (74.99, '74.99', CoverStep.low),
      (99.99, '99.99', CoverStep.partly),
      (99.9999, '99.99', CoverStep.partly),
      (1000.0, '1,000', CoverStep.full),
    ]) {
      final facts = BondFacts(
        isin: found,
        secured: true,
        assetCover: AssetCover(percent: percent),
      );
      expect(
        coverPercent(percent).replaceAll(',', ''),
        words.replaceAll(',', ''),
      );
      expect(coverStep(facts), step, reason: '$percent');
    }
  });

  testWidgets('FEAT240 XC16 TC53 TC54 the window How is it secured?', (
    tester,
  ) async {
    await show(tester, cover(110, text: charge));
    await tester.ensureVisible(more);
    await tester.tap(more);
    await tester.pumpAndSettle();
    expect(find.text('How is it secured?'), findsOne);
    expect(
      find.text(
        'The company pledged assets for this bond. If it cannot pay, these assets can be sold to pay you back.',
      ),
      findsOne,
    );
    expect(find.textContaining('Text of the website: $charge'), findsOne);
    await tester.tapAt(const Offset(4, 4));
    await tester.pumpAndSettle();
    expect(find.text('How is it secured?'), findsNothing);

    await show(tester, cover(80));
    await tester.ensureVisible(more);
    await tester.tap(more);
    await tester.pumpAndSettle();
    expect(find.textContaining('Text of the website'), findsNothing);
  });

  testWidgets('FEAT240 XC10 TC35 TC36 a bond without an end date', (
    tester,
  ) async {
    await show(tester, {'maturityDate': null, 'noEndDate': true});
    expect(inBox('Maturity Date', 'No end date'), findsOne);
    await show(tester, {'maturityDate': null});
    expect(inBox('Maturity Date', 'Choose'), findsOne);
  });

  Future<void> open(WidgetTester tester, String end, DateTime now) async {
    final engine = FakeEngine(
      (_) async => ok({...answer(found), 'maturityDate': end}),
    );
    final start = tester.binding.clock.now();
    await openAddForm(
      tester,
      engine,
      now: () => now.add(tester.binding.clock.now().difference(start)),
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
  }

  testWidgets('FEAT240 XC14 TC44 a bond that already ended', (tester) async {
    await open(tester, '2024-03-14', DateTime.utc(2026, 12, 26));
    const message =
        'This bond already ended on 14 Mar 2024. You cannot buy it any more.';
    expect(colorOf(tester, '1 risk sign: Already ended'), AppColor.error);
    // At the top, and once more above Save.
    expect(find.text(message), findsNWidgets(2));
    expect(
      tester.getTopLeft(find.text(message).first).dy,
      lessThan(tester.getTopLeft(find.text('A. IDENTITY')).dy),
    );
    expect(colorOf(tester, '14 Mar 2024'), AppColor.error);
  });

  testWidgets('FEAT240 XC14 TC45 the day changes at midnight in India', (
    tester,
  ) async {
    await open(tester, '2026-12-26', DateTime.utc(2026, 12, 26, 18, 29));
    expect(find.textContaining('already ended'), findsNothing);
    await tester.pump(const Duration(minutes: 1, seconds: 1));
    await tester.pump();
    expect(
      find.textContaining('already ended on 26 Dec 2026'),
      findsNWidgets(2),
    );
  });

  testWidgets(
    'FEAT240 XC18 TC54 TC61 320 dp and letters at 200 % cut nothing',
    (tester) async {
      tester.view.physicalSize = const Size(320, 700);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await show(
        tester,
        cover(110, covers: 'principalAndInterest', text: charge * 20),
      );
      expect(tester.takeException(), isNull);
      await tester.ensureVisible(more);
      await tester.tap(more);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('Close').hitTestable(), findsOne);
    },
  );
}
