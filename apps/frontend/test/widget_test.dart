import 'package:app/core/network/engine.dart';

import 'dart:async';

import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/main.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
// ignore: depend_on_referenced_packages, the plugin's own part for tests
import 'package:local_auth_platform_interface/local_auth_platform_interface.dart';

void main() {
  testWidgets('the app opens at once, while the engine is still starting', (
    tester,
  ) async {
    final engine = Completer<String>();
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () => engine.future,
          unlock: (_, {required tapped}) async => true,
        ),
      ),
    );
    await tester.pump();
    expect(find.byType(AppFrame), findsOneWidget);
    engine.complete('0.5.1+any');
    await tester.pumpAndSettle();
    expect(find.byType(AppFrame), findsOneWidget);
  });

  testWidgets('the lock asks at once, while the engine is still starting', (
    tester,
  ) async {
    final engine = Completer<String>();
    final owner = Completer<bool>();
    var asked = 0;
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () => engine.future,
          unlock: (_, {required tapped}) {
            asked++;
            return owner.future;
          },
        ),
      ),
    );
    await tester.pump();
    expect(asked, 1);
    expect(find.byType(LockPage), findsOneWidget);
    engine.complete('1.0.0');
    await tester.pump();
    await tester.pump();
    expect(find.byType(LockPage), findsOneWidget);
    expect(find.byType(AppFrame), findsNothing);
    owner.complete(true);
    await tester.pumpAndSettle();
    expect(asked, 1);
    expect(find.byType(LockPage), findsNothing);
    expect(find.byType(AppFrame), findsOneWidget);
  });

  testWidgets('a failed start is shown even when the app is locked', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () async => throw Exception('no'),
          unlock: (_, {required tapped}) async => false,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.byType(FaultPage), findsOneWidget);
  });

  testWidgets('FEAT237 AC-8 TC42 full storage has its own words', (
    tester,
  ) async {
    var calls = 0;
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () async => ++calls == 1
              ? throw const EngineNotReady('storage_full')
              : '1.0.0',
          unlock: (_, {required tapped}) async => true,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(
      find.text('Phone storage is full — free some space and try again.'),
      findsOneWidget,
    );
    expect(find.text('The app could not start. Tap Try again.'), findsNothing);
    expect(find.textContaining('Do not uninstall'), findsOneWidget);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.byType(AppFrame), findsOneWidget);
  });

  testWidgets('a failed start can be tried again', (tester) async {
    var calls = 0;
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () async =>
              ++calls == 1 ? throw Exception('no') : '1.0.0',
          unlock: (_, {required tapped}) async => true,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(
      find.text('The app could not start. Tap Try again.'),
      findsOneWidget,
    );
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.byType(AppFrame), findsOneWidget);
  });

  testWidgets('a second start does not ask an unlocked owner again', (
    tester,
  ) async {
    final first = Completer<String>();
    var calls = 0;
    var asked = 0;
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () => ++calls == 1 ? first.future : Future.value('1'),
          unlock: (_, {required tapped}) async {
            asked++;
            return true;
          },
        ),
      ),
    );
    await tester.pump();
    first.completeError(Exception('no'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.byType(AppFrame), findsOneWidget);
    expect(asked, 1);
  });

  testWidgets('after a failed start the locked app is still locked', (
    tester,
  ) async {
    var calls = 0;
    await tester.pumpWidget(
      ProviderScope(
        child: DkBondAlertApp(
          startEngine: () async => ++calls == 1 ? throw Exception('no') : '1',
          unlock: (_, {required tapped}) async => false,
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.byType(LockPage), findsOneWidget);
    expect(find.byType(AppFrame), findsNothing);
  });

  testWidgets('a phone without a screen lock never opens the app', (
    tester,
  ) async {
    final calls = <String>[];
    LocalAuthPlatform.instance = _NoScreenLock();
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('dkbt/phone'),
      (call) async {
        calls.add(call.method);
        return null;
      },
    );
    expect(await unlock('why', tapped: false), isFalse);
    expect(calls, isEmpty);
    expect(await unlock('why', tapped: true), isFalse);
    expect(calls, ['setScreenLock']);
  });
}

class _NoScreenLock extends LocalAuthPlatform {
  @override
  Future<bool> authenticate({
    required String localizedReason,
    required Iterable<AuthMessages> authMessages,
    AuthenticationOptions options = const AuthenticationOptions(),
  }) => throw const LocalAuthException(
    code: LocalAuthExceptionCode.noCredentialsSet,
  );
}
