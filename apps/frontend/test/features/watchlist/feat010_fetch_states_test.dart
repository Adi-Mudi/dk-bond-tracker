import 'dart:async';

import 'package:app/features/watchlist/presentation/widgets/state_pill.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        appError,
        fetchIsin,
        found,
        noAnswer,
        noInternet,
        ok,
        openAddForm,
        problem;

void main() {
  const labels = [
    'Checking',
    'Found',
    'Not Found',
    'Offline',
    'No answer',
    'App error',
  ];

  void expectOnly(String label) {
    for (final one in labels) {
      expect(
        find.widgetWithText(StatePill, one),
        one == label ? findsOne : findsNothing,
        reason: one,
      );
    }
  }

  const messages = {
    'Offline': noInternet,
    'No answer': noAnswer,
    'App error': appError,
  };

  final outcomes = <String, (http.Response Function(), bool)>{
    'Found': (() => ok(answer(found)), true),
    'Not Found': (() => ok(answer(found, known: false)), true),
    'Offline': (() => problem(502, 'fetchFailed'), false),
    'No answer': (() => problem(502, 'fetchFailed'), true),
    'App error': (() => problem(500, 'internalError'), true),
  };

  for (final (at, MapEntry(key: label, value: (reply, online)))
      in outcomes.entries.indexed) {
    testWidgets('FEAT-010 TC-1 ${'abcde'[at]}: Checking, then only $label', (
      tester,
    ) async {
      final gate = Completer<http.Response>();
      final engine = FakeEngine((_) => gate.future);
      await openAddForm(tester, engine, connected: () async => online);
      await fetchIsin(tester, found);
      expectOnly('Checking');
      gate.complete(reply());
      await tester.pumpAndSettle();
      expectOnly(label);
      for (final MapEntry(key: state, value: message) in messages.entries) {
        expect(find.text(message), state == label ? findsOne : findsNothing);
      }
      expect(
        find.widgetWithText(FilledButton, 'Try again'),
        ['Offline', 'App error'].contains(label) ? findsOne : findsNothing,
      );
    });
  }
}
