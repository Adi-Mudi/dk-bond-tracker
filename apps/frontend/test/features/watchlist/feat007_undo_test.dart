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
const third = RatingAlert(
  id: 'a3',
  bondId: 'b3',
  company: 'Example Roads Limited',
  signal: RatingSignal(
    agency: Agency('crisil'),
    kind: SignalKind.lowered,
    from: 'AA',
    to: 'A',
  ),
);
final undo = find.widgetWithText(TextButton, 'Undo');
final alarm = find.text('Danger: CARE lowered it');
final otherAlarm = find.text('Danger: ICRA lowered it');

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

  /// Dismisses the first alert at 0 seconds, and each other one a second later.
  Future<void> dismissAll(WidgetTester tester, List<RatingAlert> alerts) async {
    list.open = alerts;
    await openLedger(tester, list);
    await dismiss(tester);
    for (var n = 1; n < alerts.length; n++) {
      await tester.pump(const Duration(seconds: 1));
      await dismiss(tester);
    }
    expect(list.dismissed, isEmpty);
    expect(undo, findsOne, reason: 'one line for all');
  }

  testWidgets(
    'FEAT007 XC1 TC34 two alerts dismissed inside the same 5 seconds',
    (tester) async {
      await dismissAll(tester, [lowered, other]);
      await tester.tap(undo);
      await tester.pump();
      expect(otherAlarm, findsOne, reason: 'Undo is for the last one');
      expect(alarm, findsNothing);
      expect(undo, findsOne, reason: 'the first one still has time');
      await tester.pump(const Duration(seconds: 6));
      expect(list.dismissed, ['a1']);
      expect(undo, findsNothing);
    },
  );

  testWidgets('FEAT007 XC1 TC39 every alert has its own 5 seconds', (
    tester,
  ) async {
    await dismissAll(tester, [lowered, other]);
    await tester.pump(const Duration(milliseconds: 3990));
    expect(list.dismissed, isEmpty);
    await tester.pump(const Duration(milliseconds: 20));
    expect(list.dismissed, ['a1']);
    expect(undo, findsOne);
    await tester.pump(const Duration(milliseconds: 970));
    expect(list.dismissed, ['a1']);
    await tester.pump(const Duration(milliseconds: 30));
    expect(list.dismissed, ['a1', 'a2']);
    expect(undo, findsNothing);
  });

  testWidgets('FEAT007 XC1 TC40 Undo twice brings both back', (tester) async {
    await dismissAll(tester, [lowered, other]);
    await tester.pump(const Duration(milliseconds: 3900));
    await tester.tap(undo);
    await tester.pump();
    await tester.tap(undo);
    await tester.pump();
    expect(alarm, findsOne);
    expect(find.byTooltip('Alerts, 2 new'), findsOne);
    expect(undo, findsNothing);
    await tester.pump(const Duration(seconds: 6));
    expect(list.dismissed, isEmpty);
  });

  testWidgets('FEAT007 XC1 TC41 Undo of the second when the first is over', (
    tester,
  ) async {
    await dismissAll(tester, [lowered, other]);
    await tester.pump(const Duration(milliseconds: 4500));
    expect(list.dismissed, ['a1']);
    await tester.tap(undo);
    await tester.pump();
    expect(otherAlarm, findsOne);
    expect(alarm, findsNothing);
    expect(undo, findsNothing);
    await tester.pump(const Duration(seconds: 6));
    expect(list.dismissed, ['a1']);
  });

  testWidgets('FEAT007 XC1 TC42 three alerts, one second after the other', (
    tester,
  ) async {
    await dismissAll(tester, [lowered, other, third]);
    await tester.pump(const Duration(milliseconds: 3010));
    expect(list.dismissed, ['a1']);
    await tester.pump(const Duration(seconds: 1));
    expect(list.dismissed, ['a1', 'a2']);
    expect(undo, findsOne);
    await tester.pump(const Duration(seconds: 1));
    expect(list.dismissed, ['a1', 'a2', 'a3']);
    expect(undo, findsNothing);
  });

  testWidgets('FEAT007 XC2 TC43 the page is left with two open', (
    tester,
  ) async {
    await dismissAll(tester, [lowered, other]);
    await tester.tap(find.text('Portfolio').last);
    await tester.pumpAndSettle();
    expect(list.dismissed, ['a1', 'a2']);
    await tester.pump(const Duration(seconds: 6));
    expect(list.dismissed, ['a1', 'a2'], reason: 'told once');
  });

  testWidgets('FEAT007 XC1 TC44 a refused Dismiss brings back only its own '
      'alert', (tester) async {
    list.refused.add('a1');
    await dismissAll(tester, [lowered, other]);
    await tester.pump(const Duration(milliseconds: 4010));
    await tester.pump();
    expect(list.dismissed, ['a1']);
    expect(find.byTooltip('Alerts, 1 new'), findsOne);
    expect(alarm, findsOne);
    expect(otherAlarm, findsNothing);
    expect(undo, findsOne, reason: 'the second one still has time');
    await tester.pump(const Duration(seconds: 1));
    expect(list.dismissed, ['a1', 'a2']);
    expect(otherAlarm, findsNothing);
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
    await tapOn(tester, firstRow);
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
