// The app as main.dart puts it together asks no port that its engine has not
// told (FEAT-118 XC-9, ADR-0073).
import 'package:app/core/network/engine.dart';
import 'package:app/main.dart' as app;
import 'package:flutter_test/flutter_test.dart';

import 'main_help.dart';

void main() {
  testWidgets('FEAT118 XC9 TC55 the app asks only the port that its engine '
      'told, and nobody while there is none', (tester) async {
    final whole = WholeApp(tester);
    late int first;
    late List<int> told, untold;
    Object? end;
    await whole.run(() => whole.tell(withPort: whole.starts == 1), () async {
      await whole.until(() => whole.asked.isNotEmpty);
      await whole.ask();
      first = whole.port;
      told = [...whole.asked];

      // A new start whose engine tells no port: nobody is asked any more.
      whole.asked.clear();
      whole.stops();
      final again = app.startEngine().then<Object?>(
        (version) => version,
        onError: (Object e) => e,
      );
      await whole.until(() => whole.starts == 2);
      await whole.ask();
      whole.stops();
      end = await again;
      untold = [...whole.asked];
    });
    expect(told.toSet(), {first});
    expect(untold, isEmpty);
    expect(whole.starts, 2);
    expect(end, isA<EngineNotReady>());
  });
}
