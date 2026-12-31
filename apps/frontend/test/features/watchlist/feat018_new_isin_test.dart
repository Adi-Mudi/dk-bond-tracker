import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import 'feat008_ledger_first_test.dart' show addTab, ledgerTab, tap;
import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        fetchIsin,
        found,
        isinInput,
        ok,
        openAddForm,
        problem,
        unknown;
import 'feat018_target_fields_test.dart'
    show amount, input, quantity, type, typed;

const other = 'INE601U07236';
final percent = input('e.g. 9.65');
final broker = input('Type or select a broker');

Future<http.Response> answers(http.Request request) async {
  final isin = request.url.queryParameters['isin']!;
  return ok(answer(isin, known: isin != unknown));
}

Future<void> fill(WidgetTester tester) async {
  await type(tester, percent, '9.65');
  await type(tester, amount, '200000');
  await type(tester, quantity, '200');
  await type(tester, broker, 'My bank');
}

Future<void> fetch(WidgetTester tester, String isin) async {
  await fetchIsin(tester, isin);
  await tester.pump(const Duration(seconds: 2));
  await tester.pumpAndSettle();
}

void expectNumbers(WidgetTester tester, List<String> numbers, String at) {
  expect(
    [
      for (final field in [percent, amount, quantity]) typed(tester, field),
    ],
    numbers,
    reason: at,
  );
  expect(typed(tester, broker), 'My bank', reason: at);
}

void expectKept(WidgetTester tester, String at) =>
    expectNumbers(tester, ['9.65', '2,00,000', '200'], at);

void expectEmpty(WidgetTester tester, String at) =>
    expectNumbers(tester, ['', '', ''], at);

/// The typed numbers belong to the bond that was found.
void main() {
  late FakeEngine engine;
  setUp(() => engine = FakeEngine(answers));

  testWidgets('FEAT-018 TC-24: another ISIN after a found bond empties them', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fill(tester);
    await fetch(tester, unknown);
    expect(find.text('Not Found'), findsOne);
    expectKept(tester, 'typed before the first Fetch, Not Found');
    await fetch(tester, found);
    expectKept(tester, 'the wrong ISIN corrected');
    await fetch(tester, found);
    expectKept(tester, 'the same ISIN');
    await tester.enterText(isinInput, other);
    await tester.pumpAndSettle();
    expectKept(tester, 'no Fetch yet');
    await fetch(tester, 'INE');
    expectKept(tester, 'not an ISIN: nothing is sent');
    await tap(tester, ledgerTab);
    await tap(tester, addTab);
    final gate = Completer<void>();
    engine.reply = (request) => gate.future.then((_) => answers(request));
    await fetchIsin(tester, other);
    await tester.pump();
    expectEmpty(tester, 'already when it is sent');
    gate.complete();
    await tester.pumpAndSettle();
    expect(find.text('Found'), findsOne);
    expectEmpty(tester, 'found');
  });

  testWidgets('FEAT-018 TC-26: a failed lookup never takes the numbers', (
    tester,
  ) async {
    var online = true;
    await openAddForm(tester, engine, connected: () async => online);
    await fill(tester);
    for (final (state, reply) in [
      ('App error', problem(500, 'internalError')),
      ('No answer', problem(502, 'fetchFailed')),
      ('Offline', null),
    ]) {
      online = reply != null;
      engine.reply = (_) async => reply!;
      for (final isin in [other, unknown]) {
        await fetch(tester, isin);
        expect(find.text(state), findsOne, reason: '$state $isin');
        expectKept(tester, '$state $isin');
        await tester.pump(const Duration(seconds: 60));
      }
    }
  });

  testWidgets('FEAT-018 TC-27: a failed second Fetch leaves them to the bond', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetch(tester, found);
    await fill(tester);
    engine.reply = (_) async => problem(502, 'fetchFailed');
    await fetch(tester, found);
    expect(find.text('No answer'), findsOne);
    expectKept(tester, 'the same ISIN without an answer');
    await fetch(tester, other);
    expectKept(tester, 'another ISIN while Fetch counts down');
    await tester.pump(const Duration(seconds: 60));
    await fetch(tester, other);
    expectEmpty(tester, 'then another ISIN');
  });

  testWidgets(
    'FEAT-018 TC-28: a tapped suggested ISIN counts like a typed one',
    (tester) async {
      await openAddForm(tester, engine);
      Future<void> tapHint() async {
        await tester.enterText(isinInput, 'INE6O1U07236');
        await tester.pumpAndSettle();
        final hint = find.widgetWithText(OutlinedButton, other);
        await tester.ensureVisible(hint);
        await tester.tap(hint);
        await tester.pumpAndSettle();
        expect(find.text('Found'), findsOne);
      }

      await fill(tester);
      await tapHint();
      expectKept(tester, 'no bond was found before');
      await fetch(tester, found);
      await fill(tester);
      await tapHint();
      expectEmpty(tester, 'another bond was found before');
    },
  );
}
