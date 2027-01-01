// traces: FEAT-088
// The eye of the top bar: its choice is read at the start and stored at each
// tap, so that it is there after a new start.
import 'dart:async';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/storage/amounts_shown.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:app/core/network/web_client.dart' as http;

import '../network/contract_engine.dart';
import '../network/web_double.dart';

final shown = find.byTooltip('Hide amounts');
final hidden = find.byTooltip('Show amounts');

/// A start of the app.
Future<void> start(
  WidgetTester tester,
  ContractEngine engine, {
  http.Client? client,
}) async {
  await tester.pumpWidget(const SizedBox());
  final router = createRouter({
    for (final path in [...AppRoute.menu, ...AppRoute.more])
      path: (context) => const SizedBox.expand(),
  }, eye: const StoredEye());
  addTearDown(router.dispose);
  await tester.pumpWidget(
    StateScope(
      key: UniqueKey(),
      overrides: [
        eyeMemoryProvider.overrideWithValue(
          EyeMemory(engine.api(client: client)),
        ),
      ],
      child: MaterialApp.router(
        theme: appTheme,
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        routerConfig: router,
      ),
    ),
  );
}

Future<void> tapEye(WidgetTester tester) async {
  await tester.tap(find.byTooltip(RegExp('^(Show|Hide) amounts')));
  await tester.pump();
}

void main() {
  late ContractEngine engine;
  setUp(() => engine = ContractEngine());

  testWidgets('FEAT088 TC59 shown at first, hidden after tap and new start', (
    tester,
  ) async {
    await start(tester, engine);
    await tester.pumpAndSettle();
    expect(shown, findsOne);
    await tapEye(tester);
    expect(hidden, findsOne);
    await tester.pumpAndSettle();
    expect(engine.bodyOf('updatePrefs'), {'hideAmounts': true});
    await start(tester, engine);
    await tester.pumpAndSettle();
    expect(hidden, findsOne);
    await tapEye(tester);
    await tester.pumpAndSettle();
    await start(tester, engine);
    await tester.pumpAndSettle();
    expect(shown, findsOne);
  });

  testWidgets('FEAT088 TC59 no amount shows before the choice is known', (
    tester,
  ) async {
    final late = Completer<void>();
    engine.hideAmounts = true;
    await start(
      tester,
      engine,
      client: MockClient((request) async {
        await late.future;
        return engine.answer(request);
      }),
    );
    await tester.pump();
    expect(hidden, findsOne);
    late.complete();
    await tester.pumpAndSettle();
    expect(hidden, findsOne);
  });

  testWidgets('FEAT088 TC59 hidden at every start when the owner wants so', (
    tester,
  ) async {
    engine.startupHideAmounts = true;
    await start(tester, engine);
    await tester.pumpAndSettle();
    expect(hidden, findsOne);
  });

  testWidgets('FEAT088 TC59 a tap before the answer wins', (tester) async {
    final late = Completer<void>();
    engine.hideAmounts = true;
    await start(
      tester,
      engine,
      client: MockClient((request) async {
        if (request.method == 'GET') await late.future;
        return engine.answer(request);
      }),
    );
    await tester.pump();
    await tapEye(tester);
    expect(shown, findsOne);
    engine.hideAmounts = true;
    late.complete();
    await tester.pumpAndSettle();
    expect(shown, findsOne);
  });

  testWidgets('FEAT088 TC59 quick taps end with the last choice stored', (
    tester,
  ) async {
    final late = Completer<void>();
    await start(
      tester,
      engine,
      client: MockClient((request) async {
        if (request.method == 'PATCH') await late.future;
        return engine.answer(request);
      }),
    );
    await tester.pumpAndSettle();
    for (var i = 0; i < 3; i++) {
      await tapEye(tester);
    }
    expect(hidden, findsOne);
    late.complete();
    await tester.pumpAndSettle();
    expect(engine.hideAmounts, isTrue);
    expect(engine.keysOf('updatePrefs').toSet(), hasLength(2));
  });

  testWidgets('FEAT088 TC59 the eye works without the engine', (tester) async {
    engine.missing.addAll(['getPrefs', 'updatePrefs']);
    await start(tester, engine);
    await tester.pumpAndSettle();
    expect(hidden, findsOne);
    await tapEye(tester);
    await tester.pumpAndSettle();
    expect(shown, findsOne);
    expect(tester.takeException(), isNull);
  });

  testWidgets('FEAT088 TC59 a choice that was not stored goes with the next', (
    tester,
  ) async {
    await start(tester, engine);
    await tester.pumpAndSettle();
    engine.next['updatePrefs'] = [refuse(500, 'internalError')];
    await tapEye(tester);
    await tester.pumpAndSettle();
    expect(hidden, findsOne);
    expect(engine.hideAmounts, isFalse);
    await tapEye(tester);
    await tapEye(tester);
    await tester.pumpAndSettle();
    expect(engine.hideAmounts, isTrue);
  });
}
