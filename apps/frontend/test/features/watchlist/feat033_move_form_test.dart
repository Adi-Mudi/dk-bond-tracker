// traces: FEAT-033
// The form of Move to Portfolio: its boxes, what is still needed, the credit
// day and the goal.
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/presentation/state/move_desk.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'move_host.dart';

String textOf(WidgetTester tester, String name) =>
    tester.widget<TextField>(box(name)).controller!.text;

bool hasCursor(WidgetTester tester, String name) =>
    tester.widget<TextField>(box(name)).focusNode!.hasFocus;

const creditDay = 'Day of the month, 1 to 31';

void main() {
  late FakeMoves moves;
  setUp(() => moves = FakeMoves());

  testWidgets('FEAT033 TC1 the head card and four right boxes', (tester) async {
    await openMove(tester, moves);
    expect(find.text('Example Finance Limited'), findsOneWidget);
    expect(find.text('INE000X01234'), findsOneWidget);
    expect(find.text('9.75% · Broker: Grip'), findsOneWidget);
    expect(find.text('Maximum ₹\u00a01,05,000'), findsOneWidget);
    expect(find.text('0/60'), findsOneWidget);
    await fill(tester);
    expect(textOf(tester, 'Invested Amount'), '1,00,000');
    expect(find.text('10 Jan 2026'), findsOneWidget);
    expect(find.text('4/60'), findsOneWidget);
    expect(find.text('Needed'), findsNothing);
    expect(find.textContaining('still needed'), findsNothing);
    expect(moves.asked, isEmpty);
  });

  testWidgets('FEAT033 TC2 an empty form names its four boxes', (tester) async {
    await openMove(tester, moves);
    expect(find.text('Needed'), findsNothing);
    await tapMove(tester);
    expect(find.text('4 details still needed'), findsOneWidget);
    expect(find.text('Needed'), findsNWidgets(4));
    for (final name in [
      'Purchased Quantity',
      'Invested Amount',
      'Purchase Date',
      'Demat / Broker Ref',
    ]) {
      final button = find.widgetWithText(TextButton, name);
      expect(button, findsOneWidget);
      expect(tester.getSize(button).height, greaterThanOrEqualTo(48));
    }
    await tester.tap(find.widgetWithText(TextButton, 'Purchased Quantity'));
    await tester.pumpAndSettle();
    expect(hasCursor(tester, 'Purchased Quantity'), isTrue);
    await tapOn(tester, find.widgetWithText(TextButton, 'Purchase Date').first);
    expect(dayBox.hitTestable(), findsOneWidget);
    expect(find.byType(Dialog), findsNothing);
    expect(moves.asked, isEmpty);
    expect(moves.sent, isEmpty);
  });

  testWidgets('FEAT033 TC3 TC4 each wrong box has its own sentence', (
    tester,
  ) async {
    await openMove(tester, moves);
    for (final (name, typed, sentence) in [
      ('Purchased Quantity', '0', 'Quantity: enter 1 to 1,00,00,000 units.'),
      (
        'Purchased Quantity',
        '2.5',
        'Quantity: enter a whole number, for example 200.',
      ),
      (
        'Invested Amount',
        'abc',
        'Amount: use only numbers and a point, for example 2,00,000.',
      ),
      ('Invested Amount', '0', 'Amount: enter more than 0.'),
      (
        'Invested Amount',
        '1500.505',
        'Amount: use at most 2 decimals, for example 1,500.50.',
      ),
    ]) {
      await type(tester, name, typed);
      await leave(tester);
      expect(find.text(sentence), findsOneWidget, reason: typed);
    }
  });

  testWidgets('FEAT033 TC5 the sign above the maximum is not taken', (
    tester,
  ) async {
    const sentence =
        'Maximum ₹\u00a01,05,000 for one company. You cannot enter more.';
    await openMove(tester, moves);
    await type(tester, 'Invested Amount', '105000');
    expect(textOf(tester, 'Invested Amount'), '1,05,000');
    expect(find.text(sentence), findsNothing);
    await type(tester, 'Invested Amount', '10500');
    await type(tester, 'Invested Amount', '105001');
    expect(textOf(tester, 'Invested Amount'), '10,500');
    expect(find.text(sentence), findsOneWidget);
    await type(tester, 'Invested Amount', '105000.0');
    expect(find.text(sentence), findsNothing);
    await type(tester, 'Invested Amount', '105000.01');
    expect(textOf(tester, 'Invested Amount'), '1,05,000.0');
    expect(find.text(sentence), findsOneWidget);
  });

  testWidgets('FEAT033 TC6 a day before 1990 says from when on', (
    tester,
  ) async {
    const sentence = 'Purchase Date: enter a day from 1 Jan 1990 on.';
    await openMove(tester, moves);
    await fill(tester, on: DateTime.utc(1990));
    expect(find.text('1 Jan 1990'), findsOneWidget);
    expect(find.text(sentence), findsNothing);
    await buyOn(tester, DateTime.utc(1989, 12, 31));
    expect(find.text('31 Dec 1989'), findsOneWidget);
    expect(find.text(sentence), findsOneWidget);
    await tapMove(tester);
    expect(find.text('Please check the marked fields'), findsOneWidget);
    expect(moves.asked, isEmpty);
    await buyOn(tester, today);
    expect(find.text(sentence), findsNothing);
  });

  testWidgets('FEAT033 TC7 the day of the end is too late', (tester) async {
    await openMove(tester, moves, id: 'old');
    await buyOn(tester, DateTime.utc(2026, 11, 29));
    expect(find.textContaining('the bond ended on'), findsNothing);
    await buyOn(tester, DateTime.utc(2026, 11, 30));
    expect(
      find.text('Purchase Date: the bond ended on 30 Nov 2026.'),
      findsOneWidget,
    );
  });

  testWidgets('FEAT033 TC8 the broker has at most 60 characters', (
    tester,
  ) async {
    const cut =
        'Too long. Only 60 characters fit, the rest was cut. Please check the '
        'end.';
    await openMove(tester, moves);
    await type(tester, 'Demat / Broker Ref', 'a' * 60);
    expect(find.text('60/60'), findsOneWidget);
    expect(find.text(cut), findsNothing);
    await type(tester, 'Demat / Broker Ref', 'b' * 65);
    expect(textOf(tester, 'Demat / Broker Ref'), 'b' * 60);
    expect(find.text(cut), findsOneWidget);
    await type(tester, 'Demat / Broker Ref', 'Grip');
    expect(find.text(cut), findsNothing);
  });

  testWidgets('FEAT033 TC9 two are needed and one is wrong', (tester) async {
    await openMove(tester, moves);
    await type(tester, 'Purchased Quantity', '2.5');
    await buyOn(tester, tenth);
    await tapMove(tester);
    expect(find.text('2 details still needed, 1 to correct'), findsOneWidget);
    expect(find.widgetWithText(TextButton, 'Purchase Date'), findsNothing);
    await type(tester, 'Invested Amount', '100000');
    await type(tester, 'Demat / Broker Ref', 'Grip');
    expect(find.text('Please check the marked fields'), findsOneWidget);
    expect(moves.asked, isEmpty);
  });

  testWidgets('FEAT033 TC10 each entry keeps its own typed values', (
    tester,
  ) async {
    final ways = await openMove(tester, moves);
    await type(tester, 'Purchased Quantity', '100');
    await tapOn(tester, find.text('Cancel'));
    expect(ways.back, 1);
    openEntry.value = 'zerodha';
    await tester.pumpAndSettle();
    expect(textOf(tester, 'Purchased Quantity'), isEmpty);
    openEntry.value = 'grip';
    await tester.pumpAndSettle();
    expect(textOf(tester, 'Purchased Quantity'), '100');
  });

  testWidgets('FEAT033 TC11 the broker of the Watchlist is offered', (
    tester,
  ) async {
    await openMove(tester, moves);
    await tapOn(tester, find.text('From your Watchlist: Grip'));
    expect(textOf(tester, 'Demat / Broker Ref'), 'Grip');
    expect(find.textContaining('From your Watchlist'), findsNothing);
  });

  testWidgets('FEAT033 TC12 no broker, no offer', (tester) async {
    await openMove(tester, moves, id: 'power');
    expect(find.text('9.75% · Broker: No broker'), findsOneWidget);
    expect(find.textContaining('From your Watchlist'), findsNothing);
    await type(tester, 'Demat / Broker Ref', 'x');
    expect(find.byType(OutlinedButton), findsOneWidget, reason: 'the goals');
    expect(textOf(tester, 'Demat / Broker Ref'), 'x');
  });

  testWidgets('FEAT033 TC13 known names after the first letter', (
    tester,
  ) async {
    await openMove(tester, moves);
    await type(tester, 'Demat / Broker Ref', 'g');
    expect(find.text('GoldenPi'), findsOneWidget);
    expect(find.text('Grip Invest'), findsOneWidget);
    await type(tester, 'Demat / Broker Ref', 'gr');
    expect(find.text('GoldenPi'), findsNothing);
    await tapOn(tester, find.text('Grip Invest'));
    expect(textOf(tester, 'Demat / Broker Ref'), 'Grip Invest');
    await type(tester, 'Demat / Broker Ref', 'zerodha-kite');
    expect(find.text('Zerodha-Kite'), findsNothing);
  });

  testWidgets('FEAT033 TC14 the pencil opens the credit day', (tester) async {
    const source =
        'From the bond websites. Tap the pencil if your broker tells another '
        'day.';
    await openMove(tester, moves);
    expect(find.text(source), findsOneWidget);
    expect(find.text('15'), findsOneWidget);
    await tapOn(tester, find.byTooltip('Edit Interest Credit Day'));
    expect(textOf(tester, creditDay), '15');
    expect(hasCursor(tester, creditDay), isTrue);
    expect(find.text('Website: 15'), findsOneWidget);
    await type(tester, creditDay, '20');
    await tapOn(tester, find.text('Use it'));
    expect(find.text(source), findsOneWidget);
    expect(find.text('15'), findsOneWidget);
  });

  testWidgets('FEAT033 TC15 a bond without a day, and one paid once', (
    tester,
  ) async {
    const unknown = 'No website tells this day. Tap the pencil to enter it.';
    await openMove(tester, moves, id: 'power');
    expect(find.text('—'), findsOneWidget);
    expect(find.text(unknown), findsOneWidget);
    await tapOn(tester, find.byTooltip('Edit Interest Credit Day'));
    expect(find.text('Website: not known'), findsOneWidget);
    await type(tester, creditDay, '20');
    await tapOn(tester, find.text('Leave it empty'));
    expect(find.text('—'), findsOneWidget);
    openEntry.value = 'infra';
    await tester.pumpAndSettle();
    expect(find.text('At maturity'), findsOneWidget);
  });

  testWidgets('FEAT033 TC15 an own day of the Watchlist names its source', (
    tester,
  ) async {
    const source =
        'Your own day from the Watchlist. Tap the pencil if your broker '
        'tells another day.';
    final own = OwnValues.none.put(Fact.creditDay, 20);
    await openMove(
      tester,
      moves,
      bonds: [
        entry('grip', own: own),
        entry('power', creditDay: null, own: own),
        atZerodha(),
      ],
    );
    for (final id in ['grip', 'power']) {
      openEntry.value = id;
      await tester.pumpAndSettle();
      expect(find.text('20'), findsOneWidget, reason: id);
      expect(find.text(source), findsOneWidget, reason: id);
      expect(find.textContaining('From the bond websites'), findsNothing);
    }
    openEntry.value = 'zerodha';
    await tester.pumpAndSettle();
    expect(find.text(source), findsNothing);
  });

  testWidgets('FEAT033 TC16 a wrong credit day asks nothing', (tester) async {
    await openMove(tester, moves);
    await fill(tester);
    await tapOn(tester, find.byTooltip('Edit Interest Credit Day'));
    for (final wrong in ['0', '32', 'x']) {
      await type(tester, creditDay, wrong);
      await tapMove(tester);
      expect(find.text('Enter a day from 1 to 31.'), findsOneWidget);
      expect(find.text('Please check the marked fields'), findsOneWidget);
    }
    expect(moves.asked, isEmpty);
    await type(tester, creditDay, '20');
    await tapMove(tester);
    expect(moves.asked.single.creditDay, 20);
  });

  testWidgets('FEAT033 TC18 two goals with one name show their months', (
    tester,
  ) async {
    moves.goals = [
      goal('g1'),
      goal('g2', name: 'child education fund', from: 2027, to: 2030),
      goal('g3', name: 'Roof'),
    ];
    await openMove(tester, moves);
    await tapOn(tester, find.text('Attach to goal…'));
    expect(
      find.text('Child Education Fund · Jul 2026 to Oct 2028'),
      findsOneWidget,
    );
    expect(
      find.text('child education fund · Jul 2027 to Oct 2030'),
      findsOneWidget,
    );
    await tester.tap(find.text('Roof'));
    await tester.pumpAndSettle();
    expect(find.text('Roof'), findsOneWidget);
    expect(find.text('Attach to goal…'), findsNothing);
  });

  testWidgets('FEAT033 TC19 the way to Goals and back keeps every value', (
    tester,
  ) async {
    final ways = await openMove(tester, moves);
    await fill(tester);
    await tapOn(tester, find.text('Update goals →'));
    expect(ways.goals, 1);
    expect(state(tester).read(moveDetourProvider), 'grip');
    openEntry.value = 'grip';
    await tester.pumpAndSettle();
    expect(state(tester).read(moveDetourProvider), isNull);
    expect(textOf(tester, 'Purchased Quantity'), '100');
    expect(textOf(tester, 'Invested Amount'), '1,00,000');
    expect(find.text('10 Jan 2026'), findsOneWidget);
    expect(textOf(tester, 'Demat / Broker Ref'), 'Grip');
  });

  testWidgets('FEAT033 TC20 a new goal is chosen for the waiting move', (
    tester,
  ) async {
    await openMove(tester, moves);
    await tapOn(tester, find.text('Update goals →'));
    moves.goals = [goal('g9', name: 'New roof')];
    state(tester).read(moveDetourProvider.notifier).saved('g9');
    openEntry.value = 'grip';
    await tester.pumpAndSettle();
    expect(find.text('New roof'), findsOneWidget);
  });

  testWidgets('FEAT033 TC21 a goal that was closed meanwhile is taken out', (
    tester,
  ) async {
    moves.goals = [goal('g1')];
    await openMove(tester, moves);
    await tapOn(tester, find.text('Attach to goal…'));
    await tester.tap(find.text('Child Education Fund'));
    await tester.pumpAndSettle();
    await tapOn(tester, find.text('Update goals →'));
    moves.goals = [];
    openEntry.value = 'grip';
    await tester.pumpAndSettle();
    expect(find.text('Attach to goal…'), findsOneWidget);
    expect(
      find.text(
        'Child Education Fund is finished or archived. Choose another goal, '
        'or leave it empty.',
      ),
      findsOneWidget,
    );
  });

  for (final when in ['on the way back', 'before the question']) {
    testWidgets('FEAT033 TC20 TC21 a new goal that is not open $when', (
      tester,
    ) async {
      await openMove(tester, moves);
      await fill(tester);
      await tapOn(tester, find.text('Update goals →'));
      state(tester).read(moveDetourProvider.notifier).saved('g9');
      moves.isBroken = when == 'before the question';
      openEntry.value = 'grip';
      await tester.pumpAndSettle();
      moves.isBroken = false;
      await tapMove(tester);
      expect(moves.asked, isEmpty, reason: 'the owner chose a goal');
      expect(find.byType(Dialog), findsNothing);
      expect(find.text('Attach to goal…').hitTestable(), findsOneWidget);
      expect(textOf(tester, 'Purchased Quantity'), '100');
      await tapMove(tester);
      expect(moves.asked, hasLength(1), reason: 'the empty box was seen');
    });
  }

  testWidgets('FEAT033 TC21 the goal is looked at again before the question', (
    tester,
  ) async {
    moves.goals = [goal('g1')];
    await openMove(tester, moves);
    await fill(tester);
    await tapOn(tester, find.text('Attach to goal…'));
    await tester.tap(find.text('Child Education Fund'));
    await tester.pumpAndSettle();
    moves.goals = [];
    await tapMove(tester);
    expect(find.textContaining('is finished or archived.'), findsOneWidget);
    expect(moves.sent, isEmpty);
    expect(moves.asked, isEmpty);
  });
}
