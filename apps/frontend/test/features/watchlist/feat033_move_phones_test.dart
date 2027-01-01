// traces: FEAT-033
// Move to Portfolio on narrow phones, with large letters, with a closed eye,
// and with the Back of Android 9 and of Android 16.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../contrast.dart';
import 'move_host.dart';

final late = DateTime.utc(2026, 12, 20);

/// Everything that is open can be tapped and read, and nothing is cut. On a
/// high screen no target is hidden in part by the edge of the scrolling area.
Future<void> look(WidgetTester tester) async {
  final Size(:width, :height) = tester.view.physicalSize;
  tester.view.physicalSize = Size(width, 5000);
  await tester.pumpAndSettle();
  await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
  await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
  expect(await tooPale(tester), isEmpty);
  expect(tester.takeException(), isNull);
  tester.view.physicalSize = Size(width, height);
  await tester.pumpAndSettle();
  final areas = find.byWidgetPredicate(
    (one) => one is Scrollable && one.axisDirection == AxisDirection.down,
  );
  final position = tester.stateList<ScrollableState>(areas).last.position;
  for (var at = 0.0; at < position.maxScrollExtent + 600; at += 600) {
    position.jumpTo(at.clamp(0, position.maxScrollExtent));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  }
}

/// A finger from the edge, as Android 14 and later tell it to the app.
Future<void> swipeBack(WidgetTester tester) async {
  for (final (method, progress) in [
    ('startBackGesture', 0.0),
    ('updateBackGestureProgress', 0.6),
    ('commitBackGesture', null),
  ]) {
    await tester.binding.defaultBinaryMessenger.handlePlatformMessage(
      'flutter/backgesture',
      const StandardMethodCodec().encodeMethodCall(
        MethodCall(method, switch (progress) {
          final progress? => {
            'touchOffset': [5.0, 300.0],
            'progress': progress,
            'swipeEdge': 0,
          },
          null => null,
        }),
      ),
      (_) {},
    );
    await tester.pump();
  }
}

void main() {
  setUpAll(loadFonts);

  for (final (width, letters) in const [
    (412.0, 1.0),
    (320.0, 1.0),
    (412.0, 2.0),
    (320.0, 2.0),
  ]) {
    for (final hidden in [false, true]) {
      final phone =
          'at $width, letters $letters, eye ${hidden ? 'closed' : 'open'}';

      testWidgets('FEAT033 TC77 TC79 the form $phone', (tester) async {
        final handle = tester.ensureSemantics();
        final moves = FakeMoves()
          ..goals = [goal('g1', name: 'A long name of a goal for the house')];
        await openMove(
          tester,
          moves,
          width: width,
          letters: letters,
          hidden: hidden,
        );
        await tapMove(tester);
        await look(tester);
        await type(tester, 'Invested Amount', '105000');
        await type(tester, 'Invested Amount', '1050000');
        await type(tester, 'Demat / Broker Ref', 'gr');
        await tapOn(tester, find.text('Attach to goal…'));
        await tester.tap(find.textContaining('A long name').last);
        await tester.pumpAndSettle();
        await tapOn(tester, find.byTooltip('Edit Interest Credit Day'));
        await look(tester);
        handle.dispose();
      });

      testWidgets('FEAT033 TC77 TC79 the list $phone', (tester) async {
        final handle = tester.ensureSemantics();
        await openMove(
          tester,
          FakeMoves(),
          width: width,
          letters: letters,
          hidden: hidden,
        );
        await fill(tester);
        await tapMove(tester);
        await type(tester, 'Amount of 15 Jan 2026', '700');
        await tester.ensureVisible(
          find.bySemanticsLabel('Received on 15 Feb 2026'),
        );
        await tester.pumpAndSettle();
        await tester.tap(find.bySemanticsLabel('Received on 15 Feb 2026'));
        await leave(tester);
        await look(tester);
        handle.dispose();
      });

      testWidgets('FEAT033 TC77 TC79 the question $phone', (tester) async {
        final handle = tester.ensureSemantics();
        await openMove(
          tester,
          FakeMoves(),
          width: width,
          letters: letters,
          hidden: hidden,
        );
        await fill(tester, on: late);
        await tapMove(tester);
        await look(tester);
        handle.dispose();
      });
    }
  }

  for (final (phone, back) in [
    (
      'Android 9',
      (WidgetTester tester) async => tester.binding.handlePopRoute(),
    ),
    ('Android 16', swipeBack),
  ]) {
    for (final (window, on) in [('question', late), ('list', tenth)]) {
      testWidgets('FEAT033 TC70 TC86 Back of $phone on the $window', (
        tester,
      ) async {
        final moves = FakeMoves();
        final ways = await openMove(tester, moves);
        // Android 16 draws the page behind its own buttons.
        tester.view.viewPadding = const FakeViewPadding(bottom: 48);
        tester.view.padding = const FakeViewPadding(bottom: 48);
        await fill(tester, on: on);
        await tapMove(tester);
        final goBack = find.text('Go back', skipOffstage: false);
        Future<void> toEnd() async {
          if (window == 'list') {
            await tester.scrollUntilVisible(
              goBack,
              300,
              scrollable: find
                  .descendant(
                    of: find.byType(CustomScrollView),
                    matching: find.byType(Scrollable),
                  )
                  .first,
            );
            await tester.drag(
              find.byType(CustomScrollView),
              const Offset(0, -600),
            );
            await tester.pumpAndSettle();
            expect(tester.getRect(goBack).bottom, lessThan(915 - 48));
          }
        }

        await toEnd();
        await back(tester);
        await tester.pumpAndSettle();
        expect(goBack, findsNothing);
        expect(moves.sent, isEmpty);

        await tapMove(tester);
        await toEnd();
        final answer = Completer<void>();
        moves.hold = () => answer.future;
        await tester.tap(find.byType(FilledButton).last);
        await tester.pump();
        expect(find.text('Moving…'), findsOneWidget);
        await back(tester);
        await tester.pump(const Duration(seconds: 1));
        expect(find.text('Moving…'), findsOneWidget);
        answer.complete();
        await tester.pumpAndSettle();
        expect(ways.moved, 1);
        expect(moves.sent, hasLength(1));
      });
    }
  }
}
