// traces: FEAT-236
@Tags(['pictures'])
library;

import 'package:app/core/utils/state.dart';
import 'package:app/main.dart' show DkBondAlertApp;
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../features/watchlist/feat242_pictures_test.dart'
    show expectPicture, loadAllFonts;

void main() {
  setUpAll(loadAllFonts);

  testWidgets('FEAT236 XC10 TC46 the picture test_app', (tester) async {
    await expectPicture(tester, 'test_app', () async {
      await tester.pumpWidget(
        StateScope(
          child: DkBondAlertApp(
            key: UniqueKey(),
            startWords: const ['com.dkbondtracker.app.test'],
            startEngine: () async => '1.0.0',
            unlock: (_, {required tapped}) async => false,
          ),
        ),
      );
      await tester.pumpAndSettle();
    });
  });
}
