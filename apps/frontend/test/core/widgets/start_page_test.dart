import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Widget show(Widget page, {double textScale = 1, bool still = false}) =>
    MaterialApp(
      theme: appTheme,
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: Builder(
        builder: (context) => MediaQuery(
          data: MediaQuery.of(context).copyWith(
            textScaler: TextScaler.linear(textScale),
            disableAnimations: still,
          ),
          child: page,
        ),
      ),
    );

/// The words of the app load one frame after the first one.
Future<void> open(WidgetTester tester, Widget app) async {
  await tester.pumpWidget(app);
  await tester.pump();
  expect(find.text('DK Bond Alert'), findsOneWidget);
}

void main() {
  testWidgets('gaps and sizes are those of the locked screens', (tester) async {
    double gap(Finder above, Finder below) =>
        tester.getTopLeft(below).dy - tester.getBottomLeft(above).dy;
    final name = find.text('DK Bond Alert'), icon = find.byType(Image);
    await open(tester, show(FaultPage(onRetry: () {}), still: true));
    final message = find.text('The app could not start. Tap Try again.');
    final button = find.byType(FilledButton);
    expect(tester.getSize(icon), const Size(96, 96));
    expect(gap(icon, name), 20);
    expect(gap(name, message), 14);
    expect(gap(message, button), 28);
    expect(gap(button, find.textContaining('Do not uninstall')), 24);
    expect(tester.getSize(button).height, 48);
    // The letters of the tests are wider than the real ones.
    expect(tester.getSize(button).width, inInclusiveRange(180, 184));
    expect(find.byType(Icon), findsNothing);
  });

  testWidgets('the fault page meets the accessibility rules', (tester) async {
    final handle = tester.ensureSemantics();
    await open(tester, show(FaultPage(onRetry: () {}), still: true));
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  testWidgets('the fault page fits a small phone with double text size', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 480);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    var taps = 0;
    await open(tester, show(FaultPage(onRetry: () => taps++), textScale: 2));
    expect(tester.takeException(), isNull);
    await tester.ensureVisible(find.text('Try again'));
    await tester.tap(find.text('Try again'));
    expect(taps, 1);
  });

  testWidgets('FEAT237 AC-8 TC42 the words for full storage fit at 320 dp', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    tester.view.physicalSize = const Size(320, 480);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await open(
      tester,
      show(FaultPage(onRetry: () {}, storageFull: true), textScale: 2),
    );
    expect(tester.takeException(), isNull);
    final words = find.text(
      'Phone storage is full — free some space and try again.',
    );
    expect(tester.getRect(words).width, lessThanOrEqualTo(280));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });
}
