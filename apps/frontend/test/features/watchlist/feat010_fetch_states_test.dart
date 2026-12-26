import 'dart:async';

import 'package:app/features/watchlist/presentation/widgets/state_pill.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm, problem;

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
    });
  }
}
