import 'dart:async';

import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows starting, then ready', (tester) async {
    final engine = Completer<String>();
    await tester.pumpWidget(DkBondAlertApp(startEngine: () => engine.future));
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    engine.complete('0.5.1+any');
    await tester.pumpAndSettle();
    expect(find.text('Ready · 0.5.1'), findsOneWidget);
  });

  testWidgets('a failed start can be tried again', (tester) async {
    var calls = 0;
    await tester.pumpWidget(
      DkBondAlertApp(
        startEngine: () async => ++calls == 1 ? throw Exception('no') : '1.0.0',
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Could not start the app'), findsOneWidget);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.text('Ready · 1.0.0'), findsOneWidget);
  });
}
