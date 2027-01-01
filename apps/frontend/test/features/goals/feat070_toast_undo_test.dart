import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// The line as a page shows it.
class _Line extends ReadingWidget {
  const _Line();

  @override
  Widget build(BuildContext context, StateReader ref) {
    final toast = ref.watch(toastProvider);
    final lines = ref.read(toastProvider.notifier);
    if (toast == null) return const SizedBox();
    return ToastBox(
      toast.text,
      action: toast.undo == null ? null : 'Undo',
      onAct: lines.undo,
      onHold: lines.hold,
    );
  }
}

void main() {
  Future<ToastController> open(WidgetTester tester) async {
    await tester.pumpWidget(
      const StateScope(
        child: MaterialApp(home: Scaffold(body: _Line())),
      ),
    );
    return StateScope.containerOf(tester.element(find.byType(_Line)))
        .read(toastProvider.notifier);
  }

  testWidgets('FEAT070 TC17 a line without Undo still goes after 3 seconds', (
    tester,
  ) async {
    (await open(tester)).show('ISIN copied');
    await tester.pump(const Duration(milliseconds: 2900));
    expect(find.text('ISIN copied'), findsOne);
    expect(find.text('Undo'), findsNothing);
    await tester.pump(const Duration(milliseconds: 200));
    expect(find.text('ISIN copied'), findsNothing);
  });

  testWidgets('FEAT070 TC17 Undo stays 10 seconds', (tester) async {
    (await open(tester)).show('Goal archived', undo: () {});
    await tester.pump(const Duration(milliseconds: 9900));
    expect(find.text('Undo'), findsOne);
    await tester.pump(const Duration(milliseconds: 200));
    expect(find.text('Undo'), findsNothing);
  });

  testWidgets('FEAT070 TC18 two taps on Undo count once', (tester) async {
    var undone = 0;
    (await open(tester)).show('Goal archived', undo: () => undone++);
    await tester.pump();
    final button = find.text('Undo');
    await tester.tap(button);
    await tester.tap(button, warnIfMissed: false);
    await tester.pump();
    expect(undone, 1);
    expect(button, findsNothing);
  });

  testWidgets(
    'FEAT070 TC18 Undo does not go away while the keyboard is on it',
    (tester) async {
      (await open(tester)).show('Goal archived', undo: () {});
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pump();
      await tester.pump(const Duration(seconds: 30));
      expect(find.text('Undo'), findsOne);
      FocusManager.instance.primaryFocus!.unfocus();
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1100));
      expect(find.text('Undo'), findsNothing);
    },
  );

  testWidgets('FEAT070 TC18 after Undo was held, a new line has its own time', (
    tester,
  ) async {
    final lines = (await open(tester))..show('Goal archived', undo: () {});
    await tester.pump();
    lines
      ..hold(true)
      ..show('Goal is back');
    await tester.pump(const Duration(milliseconds: 3100));
    expect(find.text('Goal is back'), findsNothing);
  });
}
