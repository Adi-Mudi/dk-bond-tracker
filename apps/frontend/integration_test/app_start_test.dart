// Proves the start of FEAT-236 and the empty list of FEAT-022 on a device.
import 'package:app/main.dart' as app;
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

/// Waits for [what]; the name in the top bar moves, so the app never settles.
Future<void> until(
  WidgetTester tester,
  Finder what, {
  Duration limit = const Duration(seconds: 60),
}) async {
  final clock = Stopwatch()..start();
  while (what.evaluate().isEmpty) {
    if (clock.elapsed > limit) {
      final shown = [
        for (final text in find.byType(Text).evaluate())
          (text.widget as Text).data,
      ];
      fail('$what did not come in $limit. On the page: $shown');
    }
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('the whole app starts and its own engine answers', (
    tester,
  ) async {
    final onError = FlutterError.onError;
    app.main();
    FlutterError.onError = onError;
    await until(tester, find.text('Watchlist'));
    await tester.tap(find.text('Watchlist').last);
    // Only an answer of the engine shows the empty list.
    await until(tester, find.text('No bonds in your watchlist yet'));
  }, timeout: const Timeout(Duration(minutes: 3)));
}
