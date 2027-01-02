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

  testWidgets(
    'FEAT070 TC42 another line shows, then Undo comes back for its rest',
    (tester) async {
      var undone = 0;
      final lines = (await open(tester))
        ..show('Goal archived', undo: () => undone++);
      await tester.pump(const Duration(seconds: 4));
      lines.show('ISIN copied');
      await tester.pump(const Duration(seconds: 1));
      lines.show('Company copied');
      await tester.pump(const Duration(milliseconds: 2900));
      expect(find.text('Company copied'), findsOne);
      expect(find.text('Undo'), findsNothing);
      await tester.pump(const Duration(milliseconds: 200));
      expect(find.text('Goal archived'), findsOne);
      await tester.pump(const Duration(milliseconds: 5700));
      expect(find.text('Undo'), findsOne);
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.text('Undo'), findsNothing);
      await tester.pump(const Duration(seconds: 20));
      expect(find.text('Goal archived'), findsNothing);
      expect(undone, 0);
    },
  );

  testWidgets('FEAT070 TC42 Undo works when it is back, and only once', (
    tester,
  ) async {
    var undone = 0;
    final lines = (await open(tester))
      ..show('Goal archived', undo: () => undone++);
    await tester.pump(const Duration(seconds: 1));
    lines.show('ISIN copied');
    await tester.pump(const Duration(milliseconds: 3100));
    await tester.tap(find.text('Undo'));
    lines.show('Goal is back');
    await tester.pump(const Duration(milliseconds: 3100));
    expect(undone, 1);
    expect(find.byType(ToastBox), findsNothing);
  });

  testWidgets('FEAT070 TC43 of two lines with Undo the newest counts', (
    tester,
  ) async {
    final undone = <String>[];
    final lines = (await open(tester))
      ..show('First archived', undo: () => undone.add('first'));
    await tester.pump(const Duration(seconds: 2));
    lines.show('Second archived', undo: () => undone.add('second'));
    await tester.pump(const Duration(seconds: 1));
    lines.show('ISIN copied');
    await tester.pump(const Duration(milliseconds: 3100));
    expect(find.text('Second archived'), findsOne);
    await tester.tap(find.text('Undo'));
    await tester.pump(const Duration(seconds: 20));
    expect(undone, ['second']);
    expect(find.byType(ToastBox), findsNothing);
  });
}
