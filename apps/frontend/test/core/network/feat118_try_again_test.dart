// "Try again" of the app as main.dart puts it together (FEAT-118 XC-9,
// ADR-0073): since each engine opens a free port, only the app stops a second
// one on the same bonds.
import 'package:app/main.dart' as app;
import 'package:flutter_test/flutter_test.dart';

import 'main_help.dart';

void main() {
  testWidgets('FEAT118 XC9 TC56 Try again on a slow engine waits for it and '
      'starts no second one', (tester) async {
    final whole = WholeApp(tester);
    late (int, int) after;
    String? version;
    await whole.run(() {}, () async {
      await whole.until(() => whole.starts == 1);
      final again = app.startEngine(); // what the button does
      await whole
          .until(() => whole.starts > 1 || whole.locks > 1)
          .timeout(const Duration(seconds: 1), onTimeout: () {});
      after = (whole.starts, whole.locks);
      whole.tell();
      version = await again;
    });
    expect(after, (1, 1), reason: 'engines and certificates');
    expect((whole.starts, version), (1, '1.0.0'));
  });
}
