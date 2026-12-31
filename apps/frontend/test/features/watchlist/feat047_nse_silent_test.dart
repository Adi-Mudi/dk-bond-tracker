import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_view.dart';
import 'package:app/features/watchlist/presentation/widgets/nse_silent_box.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat022_ledger_test.dart' show fourBonds, openLedger;
import 'feat022_card_line_test.dart' show tall;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

const words =
    'NSE did not answer. Liquidity is from 29 Dec. Tap Sync again later.';
const withoutDay = 'NSE did not answer. Tap Sync again later.';
final line = find.textContaining('NSE did not answer');
final report = find.widgetWithText(OutlinedButton, 'Report');
final day = DateTime.utc(2026, 12, 29);

FakeWatchlist silent({DateTime? latest}) =>
    fourBonds()..nse = (reading: false, silent: true, latest: latest);

void main() {
  testWidgets(
    'FEAT047 AC9 TC78 the line stands at the top with the approved words and the day',
    (tester) async {
      await openLedger(tester, silent(latest: day));
      expect(find.text(words), findsOne);
      expect(
        tester.getBottomLeft(report).dy,
        lessThan(tester.getTopLeft(find.text('WATCHING')).dy),
      );
    },
  );

  testWidgets(
    'FEAT047 AC9 TC82 without trading data on the phone the line names no day',
    (tester) async {
      await openLedger(tester, silent());
      expect(find.text(withoutDay), findsOne);
    },
  );

  testWidgets('FEAT047 AC9 TC78 the letters are the ones of the drawing', (
    tester,
  ) async {
    await openLedger(tester, silent(latest: day));
    final box = find.byType(NseSilentBox);
    for (final (text, size, weight) in [
      (words, 15.0, FontWeight.w600),
      ('Report', 15.0, FontWeight.w700),
      ('COMING SOON', 12.0, FontWeight.w700),
    ]) {
      final shown = find.descendant(of: box, matching: find.text(text));
      final style = tester
          .widget<RichText>(
            find.descendant(of: shown, matching: find.byType(RichText)),
          )
          .text
          .style!;
      expect(style.fontFamily, 'Inter', reason: text);
      expect((style.fontSize, style.fontWeight), (size, weight), reason: text);
    }
  });

  testWidgets('FEAT047 AC9 TC78 the red box stands alone', (tester) async {
    final list = silent(latest: day)
      ..last = (at: null, failure: const SyncFailed(offline: false));
    await openLedger(tester, list);
    expect(find.text('Could not sync your watchlist'), findsOne);
    expect(line, findsNothing);
    await tapOn(tester, find.text('Dismiss').first);
    expect(
      line,
      findsOne,
      reason: 'the red box is closed, NSE is still silent',
    );
  });

  testWidgets('FEAT047 AC10 TC79 a look that fails is made again', (
    tester,
  ) async {
    final list = fourBonds()..nse = (reading: true, silent: false, latest: day);
    await openLedger(tester, list);
    list.nse = null;
    await tester.pump(const Duration(seconds: 10));
    list.nse = (reading: false, silent: true, latest: day);
    await tester.pump(const Duration(seconds: 10));
    await tester.pump();
    expect(line, findsOne);
  });

  testWidgets('FEAT047 AC10 TC79 without silence of NSE there is no line', (
    tester,
  ) async {
    final list = fourBonds()
      ..synced = SyncDone(tester.binding.clock.now())
      ..nse = (reading: false, silent: false, latest: day);
    await openLedger(tester, list);
    expect(line, findsNothing);

    list.nse = (reading: true, silent: false, latest: day);
    await tester.tap(find.byTooltip(RegExp('Sync')));
    await tester.pumpAndSettle();
    expect(line, findsNothing);
    list.nse = (reading: false, silent: true, latest: day);
    await tester.pump(const Duration(seconds: 10));
    await tester.pump();
    expect(line, findsOne, reason: 'the reading ended without an answer');

    list.nse = (reading: false, silent: false, latest: day);
    await tester.tap(find.byTooltip(RegExp('Sync')));
    await tester.pumpAndSettle();
    expect(line, findsNothing, reason: 'NSE answered the next Sync');
    final asked = list.nseAsked;
    await tester.pump(const Duration(minutes: 1));
    expect(list.nseAsked, asked, reason: 'nothing to wait for');
  });

  testWidgets('FEAT047 AC11 TC80 Report is COMING SOON and does nothing', (
    tester,
  ) async {
    final list = silent(latest: day);
    await openLedger(tester, list);
    final soon = find.descendant(
      of: find.ancestor(of: report, matching: find.byType(Wrap)),
      matching: find.text('COMING SOON'),
    );
    expect(tester.getCenter(soon).dy, closeTo(tester.getCenter(report).dy, 1));
    final asked = list.nseAsked;
    await tester.tap(report, warnIfMissed: false);
    await tester.pumpAndSettle();
    expect(line, findsOne);
    expect(tester.widget<OutlinedButton>(report).onPressed, isNull);
    expect((list.syncs, list.nseAsked), (0, asked));
  });

  testWidgets(
    'FEAT047 XC11 TC81 the line on a small phone, letters at 200 percent',
    (tester) async {
      tall(tester, width: 360);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await openLedger(tester, silent(latest: day));
      expect(tester.takeException(), isNull);
      final text = tester.renderObject<RenderBox>(find.text(words));
      expect(text.localToGlobal(Offset(text.size.width, 0)).dx, lessThan(360));
      expect(tester.getSize(report).height, greaterThanOrEqualTo(48));
      expect(tester.getTopRight(report).dx, lessThan(360));
    },
  );

  testWidgets(
    'FEAT047 AC9 TC78 the line only moves the cards down: all bonds stay',
    (tester) async {
      // A phone of 412 x 915 with the cards of the journey: the list builds
      // only what is near the screen, so a card below it is not there yet.
      tester.view
        ..physicalSize = const Size(412, 915)
        ..devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      final last = find.text('Example Finance Limited');
      final cards = find.byType(CompanyCard);

      await openLedger(tester, fourBonds());
      final built = cards.evaluate().length;
      final before = tester.getTopLeft(cards.first).dy;
      await tester.pumpWidget(const SizedBox());

      await openLedger(tester, silent(latest: day));
      expect(
        cards.evaluate().length,
        lessThan(built),
        reason: 'a later card is out of the built part, not lost',
      );
      expect(tester.getTopLeft(cards.first).dy, greaterThan(before));
      expect(find.text('All 4'), findsOne);
      await tester.scrollUntilVisible(
        last,
        200,
        scrollable: find
            .descendant(
              of: find.byType(Ledger),
              matching: find.byType(Scrollable),
            )
            .first,
      );
      expect(last, findsOne);
      expect(find.text('Zerodha-Kite'), findsOne);
      expect(find.text('Grip'), findsOne);
    },
  );
}
