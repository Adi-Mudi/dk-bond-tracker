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
  double turn(WidgetTester t) => t
      .widget<RotationTransition>(
        find.ancestor(
          of: find.byIcon(Icons.sync),
          matching: find.byType(RotationTransition),
        ),
      )
      .turns
      .value;

  testWidgets('the sign turns once in 2.4 seconds', (tester) async {
    await open(tester, show(const StartPage()));
    await tester.pump(const Duration(milliseconds: 600));
    expect(turn(tester), closeTo(0.25, 0.01));
  });

  testWidgets('the sign stands still with reduced motion', (tester) async {
    await open(tester, show(const StartPage(), still: true));
    await tester.pump(const Duration(milliseconds: 600));
    expect(turn(tester), 0);
  });

  for (final page in [const StartPage(), FaultPage(onRetry: () {})]) {
    testWidgets('${page.runtimeType} meets the accessibility rules', (
      tester,
    ) async {
      final handle = tester.ensureSemantics();
      await open(tester, show(page, still: true));
      await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
      await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
      await expectLater(tester, meetsGuideline(textContrastGuideline));
      handle.dispose();
    });
  }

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
}
