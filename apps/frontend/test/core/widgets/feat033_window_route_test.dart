import 'package:app/core/widgets/window_route.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late BuildContext page;
  final windows = <String, BuildContext>{};
  final answers = <String, Object?>{};

  Future<void> open(BuildContext from, String name) async {
    answers[name] = await openWindow<Object?>(
      from,
      Builder(
        builder: (context) {
          windows[name] = context;
          return Text(name);
        },
      ),
      shade: Colors.black54,
      moving: (_, _, _, child) => child,
    );
  }

  Future<void> start(WidgetTester tester) async {
    windows.clear();
    answers.clear();
    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) {
            page = context;
            return const Text('page');
          },
        ),
      ),
    );
  }

  testWidgets('FEAT033 TC106 a covered page opens nothing', (tester) async {
    await start(tester);
    open(page, 'first').ignore();
    await tester.pumpAndSettle();
    open(page, 'second').ignore();
    await tester.pumpAndSettle();
    expect(find.text('first'), findsOneWidget);
    expect(windows.keys, ['first']);
    expect(answers, {'second': null});
    // The window itself is not covered: it can open one more.
    open(windows['first']!, 'third').ignore();
    await tester.pumpAndSettle();
    expect(find.text('third'), findsOneWidget);
  });

  testWidgets('FEAT033 TC106 a window closes itself and no other one', (
    tester,
  ) async {
    await start(tester);
    open(page, 'below').ignore();
    await tester.pumpAndSettle();
    open(windows['below']!, 'above').ignore();
    await tester.pumpAndSettle();
    final below = windows['below']!;
    closeWindow(below, 'answer');
    await tester.pumpAndSettle();
    expect(find.text('below'), findsNothing);
    expect(find.text('above'), findsOneWidget);
    expect(answers, {'below': 'answer'});
  });

  for (final isStill in [false, true]) {
    testWidgets('FEAT033 TC106 a second call closes nothing more, '
        'animations ${isStill ? 'off' : 'on'}', (tester) async {
      tester.platformDispatcher.accessibilityFeaturesTestValue =
          FakeAccessibilityFeatures(disableAnimations: isStill);
      addTearDown(
        tester.platformDispatcher.clearAccessibilityFeaturesTestValue,
      );
      await start(tester);
      open(page, 'window').ignore();
      await tester.pumpAndSettle();
      final window = windows['window']!;
      closeWindow(window, 1);
      closeWindow(window, 2);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('page'), findsOneWidget);
      expect(answers, {'window': 1});
    });
  }
}
