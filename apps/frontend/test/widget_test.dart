import 'dart:async';

import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/main.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows starting, then the app frame', (tester) async {
    final engine = Completer<String>();
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () => engine.future,
          unlock: (_) async => true,
        ),
      ),
    );
    await tester.pump();
    expect(find.byType(StartPage), findsOneWidget);
    expect(find.text('DK Bond Alert'), findsOneWidget);
    engine.complete('0.5.1+any');
    await tester.pumpAndSettle();
    expect(find.byType(AppFrame), findsOneWidget);
  });

  testWidgets('a failed start can be tried again', (tester) async {
    var calls = 0;
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () async =>
              ++calls == 1 ? throw Exception('no') : '1.0.0',
          unlock: (_) async => true,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('We could not open the app right now.'), findsOneWidget);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.byType(AppFrame), findsOneWidget);
  });
}
