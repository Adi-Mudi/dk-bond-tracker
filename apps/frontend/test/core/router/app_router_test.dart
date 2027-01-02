import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:app/core/utils/state.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> open(WidgetTester tester) async {
  tester.view.physicalSize = const Size(412, 844);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  final router = createRouter({
    for (final path in [...AppRoute.menu, ...AppRoute.more])
      path: (context) => path == '/portfolio'
          ? Column(
              children: [
                Text('page $path'),
                TextButton(
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const Text('bond detail'),
                    ),
                  ),
                  child: const Text('open bond'),
                ),
              ],
            )
          : Text('page $path'),
  });
  addTearDown(router.dispose);
  await tester.pumpWidget(
    StateScope(
      child: MaterialApp.router(
        theme: appTheme,
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        routerConfig: router,
      ),
    ),
  );
  await tester.pumpAndSettle();
}

int selected(WidgetTester tester) =>
    tester.widget<AppFrame>(find.byType(AppFrame)).selected;

Future<void> tap(WidgetTester tester, String text) async {
  await tester.tap(find.text(text));
  await tester.pumpAndSettle();
}

Future<void> back(WidgetTester tester) async {
  await tester.binding.handlePopRoute();
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('every item of the bottom menu opens its page', (tester) async {
    await open(tester);
    expect(find.text('page /dashboard'), findsOneWidget);
    for (final (i, name) in ['Portfolio', 'Watchlist', 'Goals'].indexed) {
      await tap(tester, name);
      expect(find.text('page /${name.toLowerCase()}'), findsOneWidget);
      expect(selected(tester), i + 1);
      expect(find.byType(FloatingActionButton), findsOneWidget);
    }
  });

  testWidgets('FEAT060 TC55 the round button says what it opens', (
    tester,
  ) async {
    await open(tester);
    expect(find.byTooltip('Add bond'), findsOne);
    await tap(tester, 'Goals');
    expect(find.byTooltip('New Goal'), findsOne);
    expect(find.byTooltip('Add bond'), findsNothing);
    await tap(tester, 'Portfolio');
    expect(find.byTooltip('Add bond'), findsOne);
  });

  testWidgets('More opens four rows; their pages have no plus button', (
    tester,
  ) async {
    await open(tester);
    for (final name in ['Alerts', 'Search', 'Settings', 'About']) {
      await tap(tester, 'More');
      await tap(tester, name);
      expect(find.text('page /${name.toLowerCase()}'), findsOneWidget);
      expect(selected(tester), 4);
      expect(find.byType(FloatingActionButton), findsNothing);
    }
    await tap(tester, 'Dashboard');
    await tap(tester, 'More');
    await tester.tapAt(const Offset(200, 100));
    await tester.pumpAndSettle();
    expect(find.text('About'), findsNothing);
    expect(selected(tester), 0);
  });

  testWidgets(
    'FEAT-001 TC-20: the bell opens Alerts and the eye shows the amounts',
    (tester) async {
      await open(tester);
      await tester.tap(find.byTooltip('Show amounts'));
      await tester.pumpAndSettle();
      expect(find.byTooltip('Hide amounts'), findsOneWidget);
      await tester.tap(find.byTooltip('Alerts'));
      await tester.pumpAndSettle();
      expect(find.text('page /alerts'), findsOneWidget);
      expect(find.byTooltip('Hide amounts'), findsOneWidget);
    },
  );

  testWidgets('FEAT-001 TC-19: the search icon of the top bar opens Search', (
    tester,
  ) async {
    await open(tester);
    await tester.tap(find.byTooltip('Search'));
    await tester.pumpAndSettle();
    expect(find.text('page /search'), findsOneWidget);
    await back(tester);
    expect(find.text('page /dashboard'), findsOneWidget);
  });

  testWidgets('every item remembers its pages; Back ends at Dashboard', (
    tester,
  ) async {
    final closed = <String>[];
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      SystemChannels.platform,
      (call) async {
        if (call.method == 'SystemNavigator.pop') closed.add(call.method);
        return null;
      },
    );
    await open(tester);
    await tap(tester, 'Portfolio');
    await tap(tester, 'open bond');
    await tap(tester, 'Goals');
    await tap(tester, 'Portfolio');
    expect(find.text('bond detail'), findsOneWidget);
    await back(tester);
    expect(find.text('page /portfolio'), findsOneWidget);
    await back(tester);
    expect(find.text('page /dashboard'), findsOneWidget);
    expect(closed, isEmpty);
    await back(tester);
    expect(closed, ['SystemNavigator.pop']);
  });
}
