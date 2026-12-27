import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat022_ledger_test.dart' show fourBonds, openLedger;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

final title = find.text('Could not sync your watchlist');
final sync = find.byTooltip(RegExp('Sync'));

void main() {
  testWidgets('FEAT047 AC4 TC35 the failure is still told after a new start', (
    tester,
  ) async {
    final list = fourBonds()
      ..last = (at: null, failure: const SyncFailed(offline: false));
    await openLedger(tester, list);
    expect(title, findsOne);
    expect(list.syncs, 0, reason: 'nothing starts by itself');
    await tapOn(tester, find.text('Dismiss').first);
    expect(title, findsNothing);
  });

  testWidgets('FEAT047 AC4 TC36 a good Sync takes it away', (tester) async {
    final list = fourBonds()
      ..last = (at: null, failure: const SyncFailed(offline: true))
      ..synced = SyncDone(tester.binding.clock.now());
    await openLedger(tester, list);
    expect(title, findsOne);
    await tapOn(tester, find.widgetWithText(FilledButton, 'Try again'));
    expect(list.syncs, 1);
    expect(title, findsNothing);
  });

  testWidgets('FEAT047 AC1 TC38 Sync works before the first Sync', (
    tester,
  ) async {
    final empty = FakeWatchlist();
    await openLedger(tester, empty);
    expect(find.byTooltip('Sync, nothing to update yet'), findsOne);
    await tester.pumpWidget(const SizedBox());
    final list = fourBonds()..synced = SyncDone(tester.binding.clock.now());
    await openLedger(tester, list);
    expect(find.byTooltip('Sync, nothing to update yet'), findsNothing);
    await tester.tap(find.byTooltip('Sync now, not updated yet'));
    await tester.pumpAndSettle();
    expect(list.syncs, 1);
    expect(find.byTooltip(RegExp('Sync now, updated')), findsOne);
  });

  testWidgets('FEAT047 AC5 TC37 Try again counts down', (tester) async {
    final list = fourBonds()
      ..synced = const SyncFailed(offline: false, wait: 3);
    await openLedger(tester, list);
    await tester.tap(sync);
    await tester.pump();
    await tester.pump();
    expect(find.text('Try again in 3 seconds'), findsOne);
    expect(
      tester
          .widget<FilledButton>(
            find.widgetWithText(FilledButton, 'Try again in 3 seconds'),
          )
          .onPressed,
      isNull,
    );
    await tester.pump(const Duration(seconds: 2));
    expect(find.text('Try again in 1 second'), findsOne);
    await tester.pump(const Duration(seconds: 1));
    await tapOn(tester, find.widgetWithText(FilledButton, 'Try again'));
    expect(list.syncs, 2);
    await tester.pump(const Duration(seconds: 4));
  });
}
