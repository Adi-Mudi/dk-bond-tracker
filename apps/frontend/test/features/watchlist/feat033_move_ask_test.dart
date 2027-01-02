// traces: FEAT-033
// The question, the list of old payouts, and what the engine answers.
import 'dart:async';

import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/features/watchlist/presentation/widgets/move_line.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'move_host.dart';

const failed = 'Could not move the bond';
const noChange = 'It cannot be changed later.';
const question = 'Did you get these payouts?';

/// A purchase after the last payout: there is no list, only the question.
final late = DateTime.utc(2026, 12, 20);

Finder button(String text) => find.widgetWithText(FilledButton, text);

Finder tick(String day) => find.byWidgetPredicate(
  (one) => one is Semantics && one.properties.label == 'Received on $day',
);

bool? isTicked(WidgetTester tester, String day) =>
    tester.widget<Semantics>(tick(day)).properties.checked;

TextField amountBox(WidgetTester tester, String day) =>
    tester.widget<TextField>(box('Amount of $day'));

String amountOf(WidgetTester tester, String day) =>
    amountBox(tester, day).controller!.text;

/// Scrolls the list until [what] stands on the screen.
Future<void> show(WidgetTester tester, Finder what, {double by = 200}) async {
  await tester.scrollUntilVisible(
    what,
    by,
    scrollable: find
        .descendant(
          of: find.byType(CustomScrollView),
          matching: find.byType(Scrollable),
        )
        .first,
  );
  await tester.pumpAndSettle();
}

Future<void> tapNow(WidgetTester tester, Finder what) async {
  await tester.tap(what);
  await tester.pumpAndSettle();
}

/// The button of the open question, over the one of the form.
Future<void> sayYes(WidgetTester tester) => tapNow(tester, moveButton.last);

/// The end of the list of payouts, and its button.
Future<void> sayYesTo(WidgetTester tester, String words) async {
  await show(tester, button(words));
  await tapNow(tester, button(words));
}

void main() {
  late FakeMoves moves;
  setUp(() => moves = FakeMoves());

  /// The filled form after the tap on Move to Portfolio.
  Future<WaysOut> openList(
    WidgetTester tester, {
    DateTime? on,
    String id = 'grip',
    String quantity = '100',
  }) async {
    final ways = await openMove(tester, moves, id: id);
    await fill(tester, on: on, quantity: quantity);
    await tapMove(tester);
    return ways;
  }

  testWidgets('FEAT033 TC25 no old payout: the question, then the move', (
    tester,
  ) async {
    final ways = await openList(tester, on: late);
    expect(
      find.byWidgetPredicate(
        (one) =>
            one is RichText &&
            one.text.toPlainText().startsWith('Move ') &&
            one.text.toPlainText().endsWith(' to Portfolio?'),
      ),
      findsOneWidget,
    );
    expect(find.text('INE000X01234'), findsNWidgets(2));
    expect(find.text(noChange), findsOneWidget);
    expect(find.text(question), findsNothing);
    expect(moves.sent, isEmpty, reason: 'nothing before the yes');
    final goBack = tester.element(find.text('Go back'));
    expect(Focus.of(goBack).hasPrimaryFocus, isTrue);
    await tapNow(tester, find.text('Go back'));
    expect(find.text(noChange), findsNothing);
    expect(moves.sent, isEmpty);

    await tapMove(tester);
    await sayYes(tester);
    final (:id, :move, :key) = moves.sent.single;
    expect((id, key), ('grip', 'key 1'));
    expect(
      move,
      BondMove(
        quantity: 100,
        investedMinor: 10000000,
        boughtOn: late,
        brokerRef: 'Grip',
      ),
    );
    expect(ways.moved, 1);
    expect(find.text('Moved to Portfolio'), findsOneWidget);
  });

  testWidgets('FEAT033 TC26 every old payout is ticked', (tester) async {
    await openList(tester);
    expect(find.text(question), findsOneWidget);
    expect(
      find.text(
        'You bought this bond on 10 Jan 2026. Since then it should have paid '
        '12 times. The amounts are expected, after TDS.',
      ),
      findsOneWidget,
    );
    expect(isTicked(tester, '15 Jan 2026'), isTrue);
    expect(amountOf(tester, '15 Jan 2026'), '712.50');
    expect(
      find.text('As expected. The first one can be smaller.'),
      findsOneWidget,
    );
    await show(tester, button('Move with 12 payouts'));
    expect(find.text('12 of 12 received'), findsOneWidget);
    expect(find.text('₹\u00a08,550'), findsOneWidget);
    expect(find.text('15 Dec 2026'), findsOneWidget);
    expect(find.text(noChange), findsOneWidget);
    await tapNow(tester, button('Move with 12 payouts'));
    final sent = moves.sent.single.move.payouts;
    expect(sent, hasLength(12));
    expect(
      sent.first,
      const PayoutAnswer(
        '2026-01',
        amountMinor: 71250,
        fit: (kind: PayoutKind.netInterest, tds: true),
      ),
    );
  });

  testWidgets('FEAT033 TC28 a smaller amount, and no tick', (tester) async {
    await openList(tester);
    await type(tester, 'Amount of 15 Jan 2026', '700');
    expect(find.text('₹\u00a012.50 less than expected'), findsOneWidget);
    await type(tester, 'Amount of 15 Jan 2026', '720');
    expect(find.text('₹\u00a07.50 more than expected'), findsOneWidget);
    await tapNow(tester, tick('15 Feb 2026'));
    expect(find.text('Stays Due'), findsOneWidget);
    expect(amountBox(tester, '15 Feb 2026').enabled, isFalse);
    await show(tester, button('Move with 11 payouts'));
    expect(find.text('11 of 12 received'), findsOneWidget);
    await tapNow(tester, button('Move with 11 payouts'));
    final months = [
      for (final one in moves.sent.single.move.payouts) one.month,
    ];
    expect(months, isNot(contains('2026-02')));
    expect(months, hasLength(11));
  });

  testWidgets('FEAT033 TC29 the first payout belongs to the seller', (
    tester,
  ) async {
    await openList(tester);
    expect(find.text('Not for me'), findsOneWidget);
    await tapNow(tester, find.text('Not for me'));
    expect(find.text('Not for me, the seller got it'), findsOneWidget);
    expect(isTicked(tester, '15 Jan 2026'), isFalse);
    await tapNow(tester, find.text('Undo'));
    expect(isTicked(tester, '15 Jan 2026'), isTrue);
    await tapNow(tester, find.text('Not for me'));
    await sayYesTo(tester, 'Move with 11 payouts');
    final sent = moves.sent.single.move.payouts;
    expect(sent.first, const PayoutAnswer.ofTheSeller('2026-01'));
    expect(sent, hasLength(12));
  });

  testWidgets('FEAT033 TC30 TC31 the last payout with the principal', (
    tester,
  ) async {
    await openList(
      tester,
      id: 'old',
      quantity: '10',
      on: DateTime.utc(2026, 1, 15),
    );
    expect(find.text('Not for me'), findsNothing);
    expect(amountOf(tester, '30 Nov 2026'), '10,810');
    await type(tester, 'Amount of 30 Nov 2026', '9999.99');
    expect(find.text('Check this amount.'), findsOneWidget);
    await tapNow(tester, button('Move with 1 payout'));
    expect(moves.sent, isEmpty);
    await type(tester, 'Amount of 30 Nov 2026', '10810');
    await tapNow(tester, button('Move with 1 payout'));
    expect(moves.sent.single.move.payouts.single.fit, (
      kind: PayoutKind.maturity,
      tds: true,
    ));
  });

  testWidgets('FEAT033 TC31 a wrong line gets the cursor, nothing is sent', (
    tester,
  ) async {
    await openList(tester);
    await type(tester, 'Amount of 15 Jan 2026', '');
    expect(
      find.text('Enter the amount, or take the tick away.'),
      findsOneWidget,
    );
    await leave(tester);
    await sayYesTo(tester, 'Move with 12 payouts');
    expect(moves.sent, isEmpty);
    expect(box('Amount of 15 Jan 2026').hitTestable(), findsOneWidget);
    expect(amountBox(tester, '15 Jan 2026').focusNode!.hasFocus, isTrue);
  });

  testWidgets('FEAT033 TC32 all ticks away, and the words of the button', (
    tester,
  ) async {
    await openList(tester);
    await tapNow(tester, find.text('Take all ticks away'));
    expect(find.text('Tick all'), findsOneWidget);
    await show(tester, button('Move, add payouts later'));
    expect(find.text('0 of 12 received'), findsOneWidget);
    await tapNow(tester, button('Move, add payouts later'));
    expect(moves.sent.single.move.payouts, isEmpty);
  });

  testWidgets('FEAT033 TC32 only a payout of the seller', (tester) async {
    await openList(tester, on: DateTime.utc(2026, 12, 10));
    await tapNow(tester, find.text('Not for me'));
    await sayYes(tester);
    expect(moves.sent.single.move.payouts, [
      const PayoutAnswer.ofTheSeller('2026-12'),
    ]);
  });

  testWidgets('FEAT033 TC33 the chosen goal stands in the question', (
    tester,
  ) async {
    moves.goals = [goal('g1')];
    await openMove(tester, moves);
    await fill(tester, on: late);
    await tapOn(tester, find.text('Attach to goal…'));
    await tapNow(tester, find.text('Child Education Fund'));
    await tapMove(tester);
    expect(
      find.text(
        'It will be linked to your goal Child Education Fund.',
        findRichText: true,
      ),
      findsOneWidget,
    );
    await sayYes(tester);
    expect(moves.sent.single.move.goalId, 'g1');
  });

  testWidgets('FEAT033 TC34 what was typed in the list stays', (tester) async {
    await openList(tester);
    await type(tester, 'Amount of 15 Jan 2026', '700');
    await leave(tester);
    await show(tester, find.text('Go back'));
    await tapNow(tester, find.text('Go back'));
    await type(tester, 'Demat / Broker Ref', 'Other');
    await tapMove(tester);
    expect(amountOf(tester, '15 Jan 2026'), '700');
    await show(tester, find.text('Go back'));
    await tapNow(tester, find.text('Go back'));
    await type(tester, 'Purchased Quantity', '50');
    await tapMove(tester);
    expect(amountOf(tester, '15 Jan 2026'), '356.25');
  });

  testWidgets('FEAT033 TC60 an error keeps the bond and what was typed', (
    tester,
  ) async {
    moves.outcomes = [const MoveNotStored(), const Moved()];
    final ways = await openList(tester, on: late);
    await sayYes(tester);
    expect(find.text(failed), findsOneWidget);
    expect(
      find.text('Your typed values are still here. Nothing was cleared.'),
      findsOneWidget,
    );
    expect(ways.moved, 0);
    expect(
      tester.widget<TextField>(box('Invested Amount')).controller!.text,
      '1,00,000',
    );
    await tapOn(tester, find.text('Dismiss'));
    expect(find.text(failed), findsNothing);
    await tapMove(tester);
    await sayYes(tester);
    expect(ways.moved, 1);
    expect(moves.sent, hasLength(2));
    expect(moves.sent.first.key, moves.sent.last.key);
  });

  testWidgets('FEAT033 TC60 the engine knows a smaller maximum', (
    tester,
  ) async {
    moves.outcomes = [const MoveAboveMaximum()];
    final ways = await openList(tester, on: late);
    await sayYes(tester);
    expect(
      find.text(
        'Maximum ₹\u00a01,05,000 for one company. You cannot enter more.',
      ),
      findsOneWidget,
    );
    expect(find.text(failed), findsOneWidget);
    expect(ways.moved, 0);
  });

  testWidgets('FEAT033 TC60 a refused box and a refused line are marked', (
    tester,
  ) async {
    moves.outcomes = [
      const MoveWrong(boxes: {MoveBox.broker}, lines: {1}),
    ];
    await openList(tester);
    await sayYesTo(tester, 'Move with 12 payouts');
    expect(find.text('Please check the marked fields'), findsOneWidget);
    await type(tester, 'Demat / Broker Ref', 'Grip Invest');
    await tapMove(tester);
    expect(find.text('Check this amount.'), findsOneWidget);
    expect(amountOf(tester, '15 Feb 2026'), '712.50');
  });

  testWidgets('FEAT033 TC61 the engine does not answer the reading', (
    tester,
  ) async {
    moves.isBroken = true;
    await openList(tester, on: late);
    expect(find.text(failed), findsOneWidget);
    expect(find.text(noChange), findsNothing);
    moves.isBroken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text(noChange), findsOneWidget);
    expect(moves.sent, isEmpty);
  });

  testWidgets('FEAT033 TC62 a lost answer is asked again with the same key', (
    tester,
  ) async {
    moves.outcomes = [const MoveUnanswered(), const Moved()];
    final ways = await openList(tester, on: late);
    await sayYes(tester);
    expect(moves.sent, hasLength(2));
    expect(moves.sent.first, moves.sent.last);
    expect(ways.moved, 1);
  });

  testWidgets('FEAT033 TC62 no answer twice: the next tap finds the move', (
    tester,
  ) async {
    moves.outcomes = [
      const MoveUnanswered(),
      const MoveUnanswered(),
      const Moved(),
    ];
    final ways = await openList(tester, on: late);
    await sayYes(tester);
    expect(find.text(failed), findsOneWidget);
    expect(ways.moved, 0);
    moves.gone.add('grip');
    await tapOn(tester, find.text('Try again'));
    expect(moves.sent, hasLength(3));
    expect({for (final one in moves.sent) one.key}, {'key 1'});
    expect(ways.moved, 1);
  });

  testWidgets('FEAT033 TC62 a changed move has a new key', (tester) async {
    moves.outcomes = [const MoveNotStored(), const Moved()];
    await openList(tester, on: late);
    await sayYes(tester);
    await type(tester, 'Purchased Quantity', '99');
    await tapMove(tester);
    await sayYes(tester);
    expect([for (final one in moves.sent) one.key], ['key 1', 'key 2']);
  });

  testWidgets('FEAT033 TC63 an entry that is gone is not moved', (
    tester,
  ) async {
    final ways = await openMove(tester, moves);
    await fill(tester, on: late);
    moves.gone.add('grip');
    await tapMove(tester);
    expect(find.text(failed), findsOneWidget);
    expect(moves.sent, isEmpty);
    expect(ways.moved, 0);
  });

  testWidgets('FEAT033 TC86 two quick taps send one move; Back waits', (
    tester,
  ) async {
    final ways = await openList(tester, on: late);
    final answer = Completer<void>();
    moves.hold = () => answer.future;
    await tester.tap(moveButton.last);
    await tester.tap(moveButton.last, warnIfMissed: false);
    await tester.pump();
    expect(find.text('Moving…'), findsOneWidget);
    await tester.tap(find.text('Moving…'), warnIfMissed: false);
    await tester.pump();
    // The Back of the phone, of Android 9 and of Android 16.
    await tester.binding.handlePopRoute();
    await tester.pump();
    expect(find.text('Moving…'), findsOneWidget);
    expect(moves.sent, hasLength(1));
    answer.complete();
    await tester.pumpAndSettle();
    expect(moves.sent, hasLength(1));
    expect(ways.moved, 1);
  });

  for (final day in [late, null]) {
    final name = day == null ? 'list' : 'question';
    testWidgets(
      'FEAT033 TC102 no tap reaches the form while the $name closes',
      (tester) async {
        final ways = await openMove(tester, moves);
        await fill(tester, on: day);
        await tester.ensureVisible(moveButton);
        await tester.pumpAndSettle();
        final under = tester.getCenter(moveButton);
        await tester.tapAt(under);
        await tester.pumpAndSettle();
        if (day == null) await show(tester, find.text('Go back'));
        await tester.tap(find.text('Go back'));
        for (var at = 0; at < 3; at++) {
          await tester.pump();
          await tester.pump(const Duration(milliseconds: 40));
          await tester.tapAt(under);
        }
        await tester.pumpAndSettle();
        expect(find.text('Go back'), findsNothing);
        expect(moves.asked, hasLength(1));
        expect((ways.moved, ways.goals, ways.back), (0, 0, 0));
      },
    );
  }

  testWidgets('FEAT033 TC86 two quick taps on the form ask once', (
    tester,
  ) async {
    await openMove(tester, moves);
    await fill(tester, on: late);
    final answer = Completer<void>();
    moves.hold = () => answer.future;
    await tester.ensureVisible(moveButton);
    await tester.pumpAndSettle();
    await tester.tap(moveButton);
    await tester.tap(moveButton);
    await tester.pump();
    answer.complete();
    await tester.pumpAndSettle();
    expect(moves.asked, hasLength(1));
    expect(find.text(noChange), findsOneWidget);
  });

  testWidgets('FEAT033 TC79 with a closed eye only dots are seen', (
    tester,
  ) async {
    await openMove(tester, moves, hidden: true);
    await fill(tester);
    final amount = tester.widget<TextField>(box('Invested Amount'));
    expect(amount.style!.color, Colors.transparent);
    await tapMove(tester);
    final first = find.byType(OldPayoutRow).first;
    expect(
      find.descendant(of: first, matching: find.text('••••')),
      findsOneWidget,
    );
    await type(tester, 'Amount of 15 Jan 2026', '700');
    await leave(tester);
    expect(find.text('₹\u00a0•••• less than expected'), findsOneWidget);
    await show(tester, button('Move with 12 payouts'));
    expect(find.textContaining('8,5'), findsNothing);
    expect(find.text('₹\u00a0••••'), findsOneWidget);
  });
}
