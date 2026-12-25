@Tags(['feat009'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetch, found, isinField, ok, openAddForm;

void main() {
  late FakeEngine engine;
  setUpAll(() async {
    for (final (family, file) in [
      (AppText.body.fontFamily!, 'Inter'),
      (AppText.codeFont, 'JetBrainsMono'),
    ]) {
      final font = FontLoader(family)
        ..addFont(rootBundle.load('assets/fonts/$file.ttf'));
      await font.load();
    }
  });
  setUp(() => engine = FakeEngine((_) async => ok(answer(found))));

  for (final (width, letters, below) in [
    (412.0, 1.0, false),
    (360.0, 1.0, false),
    (412.0, 1.3, false),
    (360.0, 1.3, true),
    (412.0, 2.0, true),
    (360.0, 2.0, true),
    (320.0, 1.0, true),
    (320.0, 2.0, true),
    (800.0, 2.0, false),
  ]) {
    testWidgets('FEAT009 XC30 TC168 the whole ISIN at $width dp, $letters', (
      tester,
    ) async {
      tester.view.physicalSize = Size(width, 915);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      tester.platformDispatcher.textScaleFactorTestValue = letters;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await openAddForm(tester, engine);
      await tester.enterText(isinField, 'INE002Z08143');
      await tester.pumpAndSettle();
      final line = tester.state<ScrollableState>(
        find.descendant(
          of: find.byType(TextField),
          matching: find.byType(Scrollable),
        ),
      );
      expect(line.position.maxScrollExtent, 0);
      final field = tester.getRect(find.byType(TextField));
      final button = tester.getRect(fetch);
      expect(button.top >= field.bottom, below);
      expect(button.left >= field.right, !below);
      expect(tester.takeException(), isNull);
    });
  }
}
