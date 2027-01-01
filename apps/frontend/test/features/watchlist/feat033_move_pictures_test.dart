// traces: FEAT-033
// The form of Move to Portfolio beside its pictures, each on four phones.
@Tags(['pictures'])
library;

import 'dart:async';

import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat242_pictures_test.dart' show expectPicture, loadAllFonts;
import 'move_host.dart';

void main() {
  setUpAll(loadAllFonts);

  final lately = DateTime.utc(2026, 12, 20);

  Future<FakeMoves> open(
    WidgetTester tester, {
    FakeMoves? moves,
    bool hidden = false,
    DateTime? on,
  }) async {
    final engine = moves ?? FakeMoves()
      ..goals = [goal('g1')];
    await openMove(
      tester,
      engine,
      hidden: hidden,
      width: tester.view.physicalSize.width,
      letters: tester.platformDispatcher.textScaleFactor,
    );
    if (on != null) {
      await fill(tester, on: on);
      await tapMove(tester);
    }
    return engine;
  }

  for (final (name, show) in <(String, Future<void> Function(WidgetTester))>[
    ('move_form', open),
    (
      'move_form_needed',
      (t) async {
        await open(t);
        await tapMove(t);
      },
    ),
    (
      'move_form_filled',
      (t) async {
        await open(t);
        await fill(t);
      },
    ),
    ('move_question', (t) => open(t, on: lately)),
    ('move_old_payouts', (t) => open(t, on: tenth)),
    ('move_old_payouts_hidden', (t) => open(t, on: tenth, hidden: true)),
    (
      'move_old_payouts_changed',
      (t) async {
        await open(t, on: tenth);
        await type(t, 'Amount of 15 Jan 2026', '700');
        final february = find.bySemanticsLabel('Received on 15 Feb 2026');
        await t.ensureVisible(february);
        await t.pumpAndSettle();
        await t.tap(february);
        await leave(t);
      },
    ),
    (
      'move_moving',
      (t) async {
        final moves = await open(t, on: lately);
        moves.hold = () => Completer<void>().future;
        await t.tap(find.byType(FilledButton).last);
        await t.pump();
      },
    ),
    (
      'move_not_stored',
      (t) async {
        final moves = FakeMoves()..outcomes = [const MoveNotStored()];
        await open(t, moves: moves, on: lately);
        await t.tap(find.byType(FilledButton).last);
        await t.pumpAndSettle();
      },
    ),
  ]) {
    testWidgets(
      'FEAT033 TC79 the picture $name',
      (tester) => expectPicture(tester, name, () => show(tester)),
    );
  }
}
