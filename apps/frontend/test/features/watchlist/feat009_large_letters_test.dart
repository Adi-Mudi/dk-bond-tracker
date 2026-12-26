@Tags(['feat009'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        fetch,
        found,
        isinField,
        isinInput,
        ok,
        openAddForm;

class Android14Letters extends TextScaler {
  const Android14Letters();

  static const _sizes = [8, 10, 12, 14, 18, 20, 24, 30, 100];
  static const _shown = [16, 20, 24, 26, 30, 34, 36, 38, 100];

  @override
  double get textScaleFactor => 2;

  @override
  double scale(double fontSize) {
    if (fontSize <= _sizes.first) return fontSize * 2;
    if (fontSize >= _sizes.last) return fontSize;
    final next = _sizes.indexWhere((size) => size >= fontSize);
    final part =
        (fontSize - _sizes[next - 1]) / (_sizes[next] - _sizes[next - 1]);
    return _shown[next - 1] + part * (_shown[next] - _shown[next - 1]);
  }
}

Future<void> loadFonts() async {
  for (final (family, file) in [
    (AppText.body.fontFamily!, 'Inter'),
    (AppText.codeFont, 'JetBrainsMono'),
  ]) {
    final font = FontLoader(family)
      ..addFont(rootBundle.load('assets/fonts/$file.ttf'));
    await font.load();
  }
}

void main() {
  late FakeEngine engine;
  setUpAll(loadFonts);
  setUp(() => engine = FakeEngine((_) async => ok(answer(found))));

  for (final (width, letters, below) in const [
    (412.0, TextScaler.noScaling, false),
    (360.0, TextScaler.noScaling, false),
    (412.0, TextScaler.linear(1.3), false),
    (360.0, TextScaler.linear(1.3), true),
    (412.0, TextScaler.linear(2), true),
    (360.0, TextScaler.linear(2), true),
    (370.0, TextScaler.linear(2), true),
    (350.0, TextScaler.noScaling, true),
    (350.0, TextScaler.linear(1.8), true),
    (350.0, TextScaler.linear(2), true),
    (340.0, TextScaler.linear(2), true),
    (340.0, TextScaler.noScaling, true),
    (330.0, TextScaler.noScaling, true),
    (320.0, TextScaler.linear(1.8), true),
    (320.0, TextScaler.noScaling, true),
    (320.0, TextScaler.linear(2), true),
    (800.0, TextScaler.linear(2), false),
    (412.0, Android14Letters(), true),
    (360.0, Android14Letters(), true),
    (320.0, Android14Letters(), true),
    (800.0, Android14Letters(), false),
  ]) {
    for (final isin in ['INE002Z08143', 'INE00MW0WM08', 'INE0WWW0WW00']) {
      testWidgets('FEAT009 XC30 TC168 the whole $isin at $width dp, $letters', (
        tester,
      ) async {
        tester.view.physicalSize = Size(width, 915);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.reset);
        await openAddForm(tester, engine, letters: letters);
        await tester.enterText(isinField, isin);
        await tester.pumpAndSettle();
        final line = tester.state<ScrollableState>(
          find.descendant(of: isinInput, matching: find.byType(Scrollable)),
        );
        expect(line.position.maxScrollExtent, 0);
        final field = tester.getRect(
          find.ancestor(of: isinInput, matching: find.byType(TextField)),
        );
        final button = tester.getRect(fetch);
        expect(button.top >= field.bottom, below);
        expect(button.left >= field.right, !below);
        expect(tester.takeException(), isNull);
      });
    }
  }
}
