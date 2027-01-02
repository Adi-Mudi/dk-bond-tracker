@Tags(['feat009'])
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import 'feat009_countdown_test.dart' show number, ring, waits;
import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        clear,
        company,
        fetch,
        fetchIsin,
        found,
        isinField,
        isinInput,
        noAnswer,
        ok,
        openAddForm,
        problem,
        retry,
        unknown;

const other = 'INE0I5X07125';

void main() {
  late FakeEngine engine;
  late Completer<http.Response> gate;
  setUp(() => engine = FakeEngine((_) => (gate = Completer()).future));

  Future<void> type(WidgetTester tester, List<String> texts) async {
    for (final text in texts) {
      await tester.enterText(isinField, text);
      await tester.pump();
    }
  }

  Future<void> end(WidgetTester tester, http.Response reply) async {
    gate.complete(reply);
    await tester.pumpAndSettle();
  }

  for (final (name, texts) in [
    ('another ISIN and back', [other, found]),
    ('emptied and typed again', ['', found]),
    ('back in small letters', [other, found.toLowerCase()]),
    ('back with spaces', [other, ' INE 002Z 08143 ']),
  ]) {
    testWidgets('FEAT009 XC20 TC184 $name: Found shows', (tester) async {
      await openAddForm(tester, engine);
      await fetchIsin(tester, found);
      await type(tester, texts);
      expect(find.text('Checking'), findsOne);
      await end(tester, ok(answer(found)));
      expect(find.text('Found'), findsOne);
      expect(company, findsOne);
      expect(engine.lookups, 1);
    });

    testWidgets('FEAT009 XC20 TC185 $name: No answer counts down', (
      tester,
    ) async {
      await openAddForm(tester, engine);
      await fetchIsin(tester, found);
      await type(tester, texts);
      await end(tester, problem(502, 'fetchFailed'));
      expect(find.text('No answer'), findsOne);
      expect(find.text(noAnswer), findsOne);
      expect(number(60), findsOne);
    });
  }

  for (final (label, asked, reply, again) in [
    ('Not Found', unknown, ok(answer(unknown, known: false)), false),
    ('App error', found, problem(500, 'internalError'), true),
  ]) {
    testWidgets('FEAT009 XC20 TC186 away and back: $label shows', (
      tester,
    ) async {
      await openAddForm(tester, engine);
      await fetchIsin(tester, asked);
      await type(tester, [other, asked]);
      await end(tester, reply);
      expect(find.text(label), findsOne);
      expect(retry, again ? findsOne : findsNothing);
    });
  }

  testWidgets('FEAT009 XC20 TC186 away and back: Offline shows', (
    tester,
  ) async {
    final connected = Completer<bool>();
    await openAddForm(tester, engine, connected: () => connected.future);
    await fetchIsin(tester, found);
    await type(tester, [other, found]);
    connected.complete(false);
    await tester.pumpAndSettle();
    expect(find.text('Offline'), findsOne);
    expect(retry, findsOne);
    expect(engine.lookups, 0);
  });

  for (final (name, texts) in [
    ('another ISIN', [other]),
    ('empty', ['']),
    ('back and away again', [other, found, other]),
  ]) {
    testWidgets('FEAT009 XC20 TC187 $name: Found does not show', (
      tester,
    ) async {
      await openAddForm(tester, engine);
      await fetchIsin(tester, found);
      await type(tester, texts);
      await end(tester, ok(answer(found)));
      expect(find.text('Found'), findsNothing);
      expect(company, findsNothing);
      expect(ring, findsNothing);
      expect(tester.widget<FilledButton>(fetch).onPressed, isNotNull);
    });

    testWidgets('FEAT009 XC20 TC187 $name: No answer waits without a message', (
      tester,
    ) async {
      void waiting(int seconds) {
        expect(number(seconds), findsOne);
        expect(tester.widget<FilledButton>(fetch).onPressed, isNull);
        expect(find.text('No answer'), findsNothing);
        expect(find.textContaining('websites down'), findsNothing);
        expect(company, findsNothing);
      }

      await openAddForm(tester, engine);
      await fetchIsin(tester, found);
      await type(tester, texts);
      await end(tester, problem(502, 'fetchFailed'));
      waiting(60);
      await type(tester, [other]);
      await tester.showKeyboard(isinInput);
      await tester.testTextInput.receiveAction(TextInputAction.search);
      await tester.pump(const Duration(seconds: 59));
      waiting(1);
      expect(engine.lookups, 1);
      await tester.pump(const Duration(seconds: 1));
      expect(ring, findsNothing);
      expect(find.textContaining('websites down'), findsNothing);
      expect(engine.lookups, 1);
      await fetchIsin(tester, other);
      expect(engine.lookups, 2);
      await end(tester, problem(502, 'fetchFailed'));
      expect(find.text('No answer'), findsOne);
      expect(number(60), findsOne);
    });
  }

  testWidgets('FEAT009 XC20 TC188 away and back starts no second lookup', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await type(tester, [other, found]);
    expect(tester.widget<FilledButton>(fetch).onPressed, isNull);
    await tester.showKeyboard(isinInput);
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pump();
    expect(engine.lookups, 1);
    await end(tester, ok(answer(found)));
    expect(find.text('Found'), findsOne);
  });

  testWidgets('FEAT009 XC44 TC189 away and back leaves the countdown alone', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await end(tester, problem(502, 'fetchFailed'));
    await tester.pump(const Duration(seconds: 10));
    await type(tester, [other, found]);
    expect(number(50), findsOne);
    await tester.tap(clear);
    await tester.pump();
    await type(tester, [found]);
    expect(number(50), findsOne);
    expect(find.text(waits(50)), findsOne);
    await tester.pump(const Duration(seconds: 49));
    expect(number(1), findsOne);
    await tester.pump(const Duration(seconds: 1));
    expect(ring, findsNothing);
    expect(tester.widget<FilledButton>(fetch).onPressed, isNotNull);
    expect(engine.lookups, 1);
  });
}
