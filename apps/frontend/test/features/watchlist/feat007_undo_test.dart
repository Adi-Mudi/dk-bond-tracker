import 'package:app/core/widgets/toast.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_ledger_test.dart' show fourBonds, lowered, openLedger;
import 'feat034_details_test.dart' show saved;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

const other = RatingAlert(
  id: 'a2',
  bondId: 'b2',
  company: 'Example Power Limited',
  signal: RatingSignal(
    agency: Agency('icra'),
    kind: SignalKind.lowered,
    from: 'A',
    to: 'BBB',
  ),
);
final undo = find.widgetWithText(TextButton, 'Undo');
final alarm = find.text('Danger: CARE lowered it');

void main() {
  late FakeWatchlist list;
  setUp(() => list = fourBonds()..stored = {'b1': saved});

  Future<void> dismiss(WidgetTester tester) async {
    await tester.tap(find.text('Dismiss').first);
    await tester.pump();
  }

  testWidgets('FEAT007 AC2 TC32 Undo at 4.9 seconds brings the alert back', (
    tester,
  ) async {
    await openLedger(tester, list);
    await dismiss(tester);
    expect(find.text('Alert dismissed'), findsOne);
    expect(alarm, findsNothing);
    await tester.pump(const Duration(milliseconds: 4900));
    await tester.tap(undo);
    await tester.pumpAndSettle();
    expect(alarm, findsOne);
    expect(find.byTooltip('Alerts, 1 new'), findsOne);
    expect(find.text('Alert dismissed'), findsNothing);
    await tester.pump(const Duration(seconds: 6));
    expect(list.dismissed, isEmpty);
  });

  testWidgets('FEAT007 AC2 TC33 after 5 seconds it is gone for good', (
    tester,
  ) async {
    await openLedger(tester, list);
    await dismiss(tester);
    await tester.pump(const Duration(milliseconds: 5010));
    expect(undo, findsNothing);
    expect(list.dismissed, ['a1']);
    expect(find.text('Rating lowered'), findsOne, reason: 'the bond keeps it');
  });

  testWidgets('FEAT007 XC1 TC34 two alerts dismissed quickly', (tester) async {
    list.open = [lowered, other];
    await openLedger(tester, list);
    await dismiss(tester);
    await tester.pump(const Duration(seconds: 1));
    await dismiss(tester);
    expect(list.dismissed, ['a1'], reason: 'Undo is for the last one');
    await tester.tap(undo);
    await tester.pumpAndSettle();
    expect(find.text('Danger: ICRA lowered it'), findsOne);
    expect(alarm, findsNothing);
    await tester.pump(const Duration(seconds: 6));
    expect(list.dismissed, ['a1']);
  });

  testWidgets('FEAT007 XC2 TC35 the app is closed inside the 5 seconds', (
    tester,
  ) async {
    await openLedger(tester, list);
    await dismiss(tester);
    await tester.pump(const Duration(seconds: 2));
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    await tester.pump();
    expect(list.dismissed, ['a1']);
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    await tester.pumpAndSettle();
  });

  testWidgets('FEAT007 XC2 TC36 another page ends the time for Undo', (
    tester,
  ) async {
    await openLedger(tester, list);
    await dismiss(tester);
    await tapOn(tester, find.text('Details').first);
    expect(list.dismissed, ['a1']);
    expect(undo, findsNothing);
    await tapOn(tester, find.byTooltip('Back'));
    list.open = [other];
    await tester.tap(find.byTooltip(RegExp('Sync')));
    await tester.pumpAndSettle();
    // Back kept the place in the list; the new alert stands at its top.
    await tester.drag(find.byType(ListView), const Offset(0, 2000));
    await tester.pumpAndSettle();
    await dismiss(tester);
    await tester.tap(find.text('Portfolio').last);
    await tester.pumpAndSettle();
    expect(list.dismissed, ['a1', 'a2']);
  });

  testWidgets('FEAT007 XC3 TC37 the line stands above the round button', (
    tester,
  ) async {
    await openLedger(tester, list);
    await dismiss(tester);
    expect(
      tester.getRect(find.byType(ToastBox)).bottom,
      lessThanOrEqualTo(tester.getRect(find.byType(FloatingActionButton)).top),
    );
    await tester.pump(const Duration(seconds: 5));
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT007 XC4 TC38 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 700);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await openLedger(tester, list);
      await tapOn(tester, find.text('Dismiss').first);
      expect(undo, findsOne);
      expect(tester.takeException(), isNull);
      await tester.pump(const Duration(seconds: 5));
    });
  });
}
