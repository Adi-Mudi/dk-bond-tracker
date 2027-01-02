import 'dart:math' as math;

import 'package:app/core/network/engine.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/later_button.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'start_page_test.dart' show open, show;

final report = find.text('Report');
final soon = find.text('COMING SOON');
final help = find.textContaining('Do not uninstall');
final again = find.byType(FilledButton);

/// Phones with their letters: the locked boards, a small phone, double letters.
const phones = [
  (Size(412, 915), 1.0),
  (Size(360, 640), 1.0),
  (Size(320, 480), 1.0),
  (Size(320, 400), 1.0),
  (Size(412, 915), 2.0),
  (Size(320, 480), 2.0),
];

void main() {
  Future<void> page(
    WidgetTester tester, {
    Size size = const Size(412, 915),
    double letters = 1,
    bool full = false,
    VoidCallback? retry,
  }) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await open(
      tester,
      show(
        FaultPage(onRetry: retry ?? () {}, storageFull: full),
        textScale: letters,
      ),
    );
    expect(tester.takeException(), isNull);
  }

  for (final reason in const [
    storageFull,
    'no_certificate',
    'not_started',
    'stopped',
    'no_answer',
    null,
  ]) {
    testWidgets('FEAT118 XC10 TC57 Report stands on the page of every start '
        'that failed: ${reason ?? 'another fault'}', (tester) async {
      await tester.pumpWidget(
        StateScope(
          child: DkBondAlertApp(
            startEngine: () async => throw reason == null
                ? const FormatException()
                : EngineNotReady(reason),
            unlock: (_, {required tapped}) async => true,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byType(FaultPage), findsOne);
      // The one shared button of the app, not a second one.
      final button = find.byType(LaterButton);
      expect(find.descendant(of: button, matching: report), findsOne);
      expect(find.descendant(of: button, matching: soon), findsOne);
    });
  }

  testWidgets('FEAT118 XC10 TC57 Report stands 24 below the help line, in the '
      'middle, with COMING SOON beside it', (tester) async {
    await page(tester);
    final row = tester.getRect(find.byType(LaterButton));
    expect(row.top - tester.getRect(help).bottom, 24);
    expect(row.center.dx, 206);
    expect(tester.getRect(report).right, lessThan(tester.getRect(soon).left));
    expect(tester.getCenter(report).dy, tester.getCenter(soon).dy);
  });

  testWidgets('FEAT118 XC10 TC58 a tap on Report does nothing and sends '
      'nothing', (tester) async {
    var retries = 0;
    await page(tester, retry: () => retries++);
    final sent = <String>[];
    tester.binding.defaultBinaryMessenger.allMessagesHandler =
        (channel, handler, message) {
          sent.add(channel);
          return handler?.call(message);
        };
    addTearDown(
      () => tester.binding.defaultBinaryMessenger.allMessagesHandler = null,
    );
    final before = tester.allWidgets.length;
    for (final one in [report, soon]) {
      await tester.tap(one, warnIfMissed: false);
      await tester.longPress(one, warnIfMissed: false);
      await tester.pumpAndSettle();
    }
    expect(sent, isEmpty);
    expect((retries, tester.allWidgets.length), (0, before));
    final button = find.ancestor(
      of: report,
      matching: find.byType(OutlinedButton),
    );
    expect(tester.widget<OutlinedButton>(button).onPressed, isNull);
  });

  for (final (size, letters) in phones) {
    for (final full in [false, true]) {
      final name =
          '${size.width.round()}x${size.height.round()}, letters '
          '$letters${full ? ', full phone' : ''}';

      testWidgets('FEAT118 XC10 TC59 everything above Report keeps its place: '
          '$name', (tester) async {
        await page(tester, size: size, letters: letters, full: full);
        final top = tester.getRect(find.byType(Image)).top;
        final bottom = tester.getRect(help).bottom;
        // Before Report the page set icon to help line in the middle, and at
        // the top edge with its gap of 24 when they are higher than the phone.
        final middle = (size.height - (bottom - top)) / 2;
        expect(top, moreOrLessEquals(math.max(24, middle), epsilon: 0.001));
      });

      testWidgets('FEAT118 XC10 TC60 all can be reached and nothing covers Try '
          'again: $name', (tester) async {
        var retries = 0;
        await page(
          tester,
          size: size,
          letters: letters,
          full: full,
          retry: () => retries++,
        );
        final button = tester.getRect(again);
        final later = tester.getRect(find.byType(LaterButton));
        expect(later.top, greaterThan(tester.getRect(help).bottom));
        expect(later.overlaps(button), isFalse);
        for (final one in [report, soon, help, again]) {
          await tester.ensureVisible(one);
          await tester.pumpAndSettle();
          final seen = tester.getRect(one);
          expect(seen.top, greaterThanOrEqualTo(0));
          expect(seen.bottom, lessThanOrEqualTo(size.height));
          expect(seen.left, greaterThanOrEqualTo(0));
          expect(seen.right, lessThanOrEqualTo(size.width));
        }
        await tester.tap(again);
        expect(retries, 1);
      });
    }
  }

  testWidgets('FEAT118 XC10 TC59 the icon moves with the height while the '
      'page is open', (tester) async {
    await page(tester);
    double top() => tester.getRect(find.byType(Image)).top;
    expect(top(), 263.5);
    tester.view.physicalSize = const Size(412, 640);
    await tester.pumpAndSettle();
    expect(top(), 126);
  });

  testWidgets('FEAT118 XC10 TC60 large letters set COMING SOON below Report, '
      'both in the middle', (tester) async {
    await page(tester, letters: 2);
    final button = tester.getRect(
      find.ancestor(of: report, matching: find.byType(OutlinedButton)),
    );
    final beside = tester.getRect(soon);
    expect(beside.top, greaterThan(button.bottom));
    expect((button.center.dx, beside.center.dx), (206, 206));
  });

  testWidgets('FEAT118 XC10 TC61 a screen reader hears Report, coming soon '
      'after the help line', (tester) async {
    final handle = tester.ensureSemantics();
    await page(tester);
    expect(
      tester.getSemantics(find.byType(LaterButton)),
      isSemantics(
        label: 'Report, COMING SOON',
        isButton: true,
        hasEnabledState: true,
        isEnabled: false,
        hasTapAction: false,
      ),
    );
    final heard = tester.semantics
        .simulatedAccessibilityTraversal()
        .map((one) => one.label)
        .where((one) => one.isNotEmpty)
        .toList();
    expect(heard.last, 'Report, COMING SOON');
    expect(heard[heard.length - 2], startsWith('Do not uninstall'));
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });
}
