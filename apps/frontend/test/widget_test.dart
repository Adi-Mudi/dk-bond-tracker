import 'dart:async';

import 'package:app/core/widgets/start_page.dart';
import 'package:app/main.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows starting, then ready', (tester) async {
    final engine = Completer<String>();
    await tester.pumpWidget(DkBondAlertApp(startEngine: () => engine.future));
    await tester.pump();
    expect(find.byType(StartPage), findsOneWidget);
    expect(find.text('DK Bond Alert'), findsOneWidget);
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
    expect(find.text('We could not open the app right now.'), findsOneWidget);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.text('Ready · 1.0.0'), findsOneWidget);
  });
}
