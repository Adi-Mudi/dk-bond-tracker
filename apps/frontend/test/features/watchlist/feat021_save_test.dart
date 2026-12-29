import 'dart:async';

import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, foundLabel, ok, openAddForm;
import 'feat018_target_fields_test.dart'
    show amount, input, quantity, type, typed;
import 'feat020_broker_test.dart' show broker;
import 'feat242_own_values_test.dart' show openField, tapOn, typeOwn;
import 'feat243_wait_test.dart' show save;
import 'watchlist_fake.dart';

final note = input('Where you found this bond');
final yieldField = input('e.g. 9.65');

void main() {
  late FakeWatchlist list;
  setUp(() => list = FakeWatchlist());

  Future<void> open(
    WidgetTester tester, {
    Map<String, Object?> facts = const {},
  }) async {
    await openAddForm(
      tester,
      FakeEngine((_) async => ok({...answer(found), ...facts})),
      watchlist: list,
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
  }

  testWidgets('FEAT021 AC1 TC31 everything typed is saved, the form empties', (
    tester,
  ) async {
    await open(tester);
    await typeOwn(tester, 'Coupon (%)', '9.60');
    await type(tester, yieldField, '9.65');
    await type(tester, amount, '200000');
    await type(tester, quantity, '200');
    await type(tester, broker, 'Zerodha-Kite');
    await type(tester, note, ' Seen in the news ');
    await tapOn(tester, save);
    final sent = list.saves.single;
    expect(sent.isin, found);
    expect(sent.own, OwnValues.none.put(Fact.coupon, 9.6));
    expect(
      sent.input,
      const OwnerInput(
        expectedYield: 9.65,
        targetMinor: 20000000,
        quantity: 200,
        broker: 'Zerodha-Kite',
        note: 'Seen in the news',
      ),
    );
    expect(find.text('Saved to Watchlist'), findsOne);
    expect(find.text('LEDGER'), findsOne);
    await tapOn(tester, find.text('ADD FORM'));
    expect(find.text(found), findsNothing);
    expect(typed(tester, note), isEmpty);
    expect(typed(tester, broker), isEmpty);
  });

  testWidgets('FEAT021 AC4 TC32 Save before a Fetch says what to do', (
    tester,
  ) async {
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(found))),
      watchlist: list,
    );
    await tapOn(tester, save);
    expect(find.text('Enter an ISIN and tap Fetch first.'), findsOne);
    expect(list.saves, isEmpty);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await tapOn(tester, save);
    expect(list.saves, hasLength(1));
  });

  testWidgets('FEAT021 AC4 TC33 a wrong field is shown first', (tester) async {
    await open(tester);
    await type(tester, quantity, '1.5');
    await tapOn(tester, save);
    expect(list.saves, isEmpty);
    expect(tester.widget<TextField>(quantity).focusNode!.hasFocus, isTrue);
    await type(tester, quantity, '15');
    await type(tester, note, 'x' * 201);
    expect(find.text('Source Note: use at most 200 characters.'), findsOne);
    await tapOn(tester, save);
    expect(list.saves, isEmpty);
    await type(tester, note, 'x' * 200);
    await typeOwn(tester, 'Coupon (%)', '950');
    await tapOn(tester, save);
    expect(list.saves, isEmpty);
    expect(openField, findsOne);
  });

  testWidgets('FEAT021 XC1 TC34 a double tap saves once', (tester) async {
    final gate = Completer<void>();
    list.hold = () => gate.future;
    await open(tester);
    list.saves.clear();
    await tester.ensureVisible(save);
    await tester.pump(const Duration(milliseconds: 300));
    await tester.tap(save);
    await tester.tap(save);
    await tester.pump();
    await tester.tap(save, warnIfMissed: false);
    expect(list.saves, hasLength(1));
    gate.complete();
    list.hold = null;
    await tester.pumpAndSettle();
    expect(list.saves, hasLength(1));
    expect(find.text('Saved to Watchlist'), findsOne);
  });

  testWidgets('FEAT011 AC7 TC31 the refusals stand above Save', (tester) async {
    await open(tester);
    for (final (outcome, title, help) in [
      (
        const AlreadyWatched(isin: found, broker: 'Zerodha-Kite'),
        '$found already in watchlist (Broker: Zerodha-Kite)',
        'Choose another broker, or change the saved bond.',
      ),
      (
        const AlreadyWatched(isin: found),
        '$found already in watchlist (Broker: No broker)',
        'Choose another broker, or change the saved bond.',
      ),
      (
        const CompanyWatched(
          isin: 'INE000X01234',
          company: 'Example Finance Limited',
        ),
        'You already watch another bond of this company',
        'Example Finance Limited. '
            'Remove it first, or add a bond of another company.',
      ),
    ]) {
      list.outcomes = [outcome];
      await tapOn(tester, save);
      expect(find.text(title), findsOne);
      expect(find.text(help), findsOne);
      expect(
        tester.getRect(find.text(title)).bottom,
        lessThan(tester.getRect(save).top),
      );
    }
    await tester.tap(broker);
    await tester.pumpAndSettle();
    expect(
      find.text('You already watch another bond of this company'),
      findsOne,
      reason: 'the cursor alone changes nothing',
    );
    await type(tester, broker, 'Grip');
    expect(
      find.text('You already watch another bond of this company'),
      findsNothing,
    );
  });

  testWidgets('FEAT021 AC5 TC35 an ended bond cannot be saved', (tester) async {
    await open(tester, facts: {'maturityDate': '2010-03-14'});
    expect(tester.widget<FilledButton>(save).onPressed, isNull);
    expect(find.text('I already bought this bond'), findsOne);
  });

  for (final (name, website, own, message, canSave) in const [
    ('past, own future', '2010-03-14', '2040-03-14', '14 Mar 2010', true),
    ('past, own no end', '2010-03-14', null, '14 Mar 2010', true),
    ('future, own past', '2040-03-14', '2010-03-14', '14 Mar 2010', false),
    ('past, own past', '2010-03-14', '2009-01-10', '14 Mar 2010', false),
    ('unknown, own past', '', '2010-03-14', '14 Mar 2010', false),
  ]) {
    testWidgets('FEAT011 AC5 TC33 the date that counts decides: $name', (
      tester,
    ) async {
      await open(
        tester,
        facts: {'maturityDate': website.isEmpty ? null : website},
      );
      final container = ProviderScope.containerOf(tester.element(save));
      container
          .read(ownValuesProvider.notifier)
          .start(
            found,
            OwnValues.none.put(Fact.maturityDate, (
              day: own == null ? null : DateTime.parse('${own}T00:00:00Z'),
            )),
          );
      await tester.pumpAndSettle();
      expect(
        find.text(
          own == null
              ? '2 risk signs: Already ended, No end date'
              : '1 risk sign: Already ended',
        ),
        findsOne,
      );
      expect(
        find.textContaining('already ended on $message'),
        findsNWidgets(canSave ? 1 : 2),
      );
      expect(tester.widget<FilledButton>(save).onPressed != null, canSave);
      if (canSave) {
        await tapOn(tester, save);
        expect(list.saves, hasLength(1));
        expect(find.text('Saved to Watchlist'), findsOne);
      }
    });
  }

  testWidgets('FEAT021 XC2 TC38 a Fetch of yesterday is asked again', (
    tester,
  ) async {
    var later = Duration.zero;
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(found))),
      watchlist: list,
      now: () => tester.binding.clock.now().add(later),
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await type(tester, note, 'news');
    later = const Duration(hours: 23, minutes: 1);
    await tapOn(tester, save);
    expect(find.text('Enter an ISIN and tap Fetch first.'), findsOne);
    expect(list.saves, isEmpty);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(typed(tester, note), 'news');
    await tapOn(tester, save);
    expect(list.saves, hasLength(1));
  });

  testWidgets('FEAT042 AC1 TC1 a failed Save loses nothing', (tester) async {
    list.outcomes = [const SaveFailed(), const SaveFailed(), const Saved('b')];
    await open(tester);
    await type(tester, note, 'news');
    await tapOn(tester, save);
    expect(find.text('Could not save the bond'), findsOne);
    expect(find.text('Your typed values are still here.'), findsOne);
    await tapOn(tester, find.text('Dismiss'));
    expect(find.text('Could not save the bond'), findsNothing);
    expect(typed(tester, note), 'news');
    await tapOn(tester, save);
    await tapOn(tester, find.widgetWithText(FilledButton, 'Try again'));
    expect(find.text('Saved to Watchlist'), findsOne);
    expect({for (final one in list.saves) one.key}, hasLength(1));
    expect(list.saves, hasLength(3));
  });

  testWidgets('FEAT046 AC1 TC1 Cancel and a tab keep what was typed', (
    tester,
  ) async {
    await open(tester);
    await type(tester, note, 'news');
    await tapOn(tester, find.text('LEDGER'));
    await tapOn(tester, find.text('ADD FORM'));
    expect(typed(tester, note), 'news');
    await tapOn(tester, find.text('Cancel'));
    expect(find.text('No bonds in your watchlist yet'), findsOne);
    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
    expect(typed(tester, note), 'news');
    expect(find.text(foundLabel), findsOne);
  });

  testWidgets('FEAT021 AC6 TC36 later parts are switched off', (tester) async {
    await open(tester);
    await tapOn(tester, find.text('I already bought this bond'));
    expect(list.saves, isEmpty);
    expect(find.text('Quick ISIN Lookup'), findsOne);
  });
}
