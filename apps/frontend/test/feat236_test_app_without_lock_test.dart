// traces: FEAT-236, SEC-02
// Fixed rule of the Developer, 2027-01-02: every TEST app opens without PIN and
// finger, and the real app always asks.
import 'package:app/core/storage/phone_lock.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

const testApp = 'com.dkbondtracker.app.test';
const realApp = 'com.dkbondtracker.app';

/// Every other start: the real app, no word, and words that only look like the TEST app.
const locked = [
  [realApp],
  <String>[],
  [''],
  ['$testApp.more'],
  ['more.$testApp'],
  ['com.dkbondtracker.app.Test'],
  [' $testApp'],
  ['test'],
  [realApp, testApp],
  [testApp, realApp],
];

void main() {
  var asked = 0;

  Future<void> open(WidgetTester tester, List<String> startWords) async {
    asked = 0;
    await tester.pumpWidget(
      StateScope(
        child: DkBondAlertApp(
          key: UniqueKey(),
          startWords: startWords,
          startEngine: () async => '1.0.0',
          unlock: (_, {required tapped}) async {
            asked++;
            return false;
          },
        ),
      ),
    );
  }

  Future<void> leaveAndComeBack(WidgetTester tester) async {
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    await tester.pumpAndSettle();
  }

  test('FEAT236 XC9 TC35 only the exact id of the TEST app has no lock', () {
    expect(opensWithoutLock([testApp]), isTrue);
    for (final words in locked) {
      expect(opensWithoutLock(words), isFalse, reason: '$words');
    }
  });

  testWidgets('FEAT236 XC9 TC36 the TEST app never shows the lock page', (
    tester,
  ) async {
    await open(tester, [testApp]);
    expect(find.byType(LockPage), findsNothing, reason: 'the first picture');
    await tester.pumpAndSettle();
    expect(find.byType(AppFrame), findsOneWidget);
    await leaveAndComeBack(tester);
    expect(find.byType(LockPage), findsNothing, reason: 'after coming back');
    expect(find.byType(AppFrame), findsOneWidget);
    expect(asked, 0, reason: 'Android is never asked');
  });

  testWidgets('FEAT236 XC9 TC37 every other app is locked at its first start', (
    tester,
  ) async {
    // No owner's switch is set here, so nothing says otherwise.
    for (final words in locked) {
      await open(tester, words);
      expect(find.byType(LockPage), findsOneWidget, reason: '$words');
      await tester.pumpAndSettle();
      expect(find.byType(LockPage), findsOneWidget, reason: '$words');
      expect(find.byType(AppFrame), findsNothing, reason: '$words');
      expect(asked, 1, reason: '$words');
    }
  });

  testWidgets('FEAT236 XC9 TC37 without any word the app is locked', (
    tester,
  ) async {
    await tester.pumpWidget(
      StateScope(
        child: DkBondAlertApp(
          startEngine: () async => '1.0.0',
          unlock: (_, {required tapped}) async => false,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.byType(LockPage), findsOneWidget);
    expect(find.byType(AppFrame), findsNothing);
  });
}
