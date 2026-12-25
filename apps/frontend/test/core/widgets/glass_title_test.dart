import 'dart:async';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/glass_title.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> show(
  WidgetTester tester, {
  bool danger = false,
  bool still = false,
  bool locked = false,
}) => tester.pumpWidget(
  MaterialApp(
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    home: MediaQuery(
      data: MediaQueryData(disableAnimations: still),
      child: TickerMode(
        enabled: !locked,
        child: Align(
          alignment: Alignment.topLeft,
          child: GlassTitle(danger: danger),
        ),
      ),
    ),
  ),
);

List<double> letters(WidgetTester tester) => tester
    .widgetList<Align>(
      find.byWidgetPredicate((w) => w is Align && w.widthFactor != null),
    )
    .skip(10)
    .map((a) => a.widthFactor!)
    .toList();

Finder get sign => find.byType(CircleAvatar).last;

Color signColor(WidgetTester tester) =>
    tester.widget<CircleAvatar>(sign).backgroundColor!;

Color glass(WidgetTester tester) {
  final box = tester.widget<DecoratedBox>(
    find
        .descendant(
          of: find.byType(GlassTitle),
          matching: find.byType(DecoratedBox),
        )
        .first,
  );
  return (box.decoration as ShapeDecoration).gradient!.colors[2];
}

Future<void> after(WidgetTester tester, int milliseconds) =>
    tester.pump(Duration(milliseconds: milliseconds));

const round = 30000;
final open = List.filled(10, 1.0);
final closed = List.filled(10, 0.0);

void main() {
  testWidgets(
    'FEAT-001 TC-4: letters close from the last and are born from the first',
    (tester) async {
      await show(tester);
      await tester.pump();
      final full = tester.getSize(find.byType(GlassTitle));
      final left = tester.getCenter(sign).dx;
      expect(letters(tester), open);
      await after(tester, 700);
      expect(letters(tester).first, 1);
      expect(letters(tester).last, 0);
      await after(tester, 1000);
      expect(letters(tester), closed);
      expect(tester.getSize(find.byType(GlassTitle)), full);
      final middle = tester.getCenter(sign).dx;
      expect(middle, greaterThan(left + 20));
      await after(tester, 500);
      expect(letters(tester).first, 1);
      expect(letters(tester).last, 0);
      expect(tester.getCenter(sign).dx, inExclusiveRange(left, middle));
      await after(tester, 700);
      expect(letters(tester), open);
      expect(tester.getCenter(sign).dx, left);
      expect(tester.getSize(find.byType(GlassTitle)), full);
    },
  );

  testWidgets(
    'FEAT-001 TC-5: one round, then it rests until 30 seconds are over',
    (tester) async {
      await show(tester);
      await tester.pump();
      for (var i = 0; i < 3; i++) {
        await after(tester, 1680);
        expect(letters(tester), closed);
        await after(tester, 1120);
        expect(letters(tester), open);
        await after(tester, 27199);
        expect(letters(tester), open);
        expect(tester.binding.hasScheduledFrame, isFalse);
        await after(tester, 1);
      }
    },
  );

  testWidgets('FEAT-001 TC-29: one round draws at most 42 pictures', (
    tester,
  ) async {
    await show(tester);
    await tester.pump();
    var pictures = 0;
    for (var i = 0; i < 2990; i++) {
      await tester.binding.delayed(const Duration(milliseconds: 10));
      if (!tester.binding.hasScheduledFrame) continue;
      pictures++;
      await tester.pump();
    }
    expect(pictures, inInclusiveRange(30, 42));
  });

  testWidgets('FEAT-001 TC-10: without danger every round is green', (
    tester,
  ) async {
    await show(tester);
    await tester.pump();
    final green = glass(tester);
    for (var i = 0; i < 20; i++) {
      await after(tester, 500);
      expect(signColor(tester), AppColor.accent);
      expect(glass(tester), green);
    }
  });

  testWidgets(
    'FEAT-001 TC-9: danger: one round green, one round red, changed when closed',
    (tester) async {
      await show(tester);
      await tester.pump();
      final green = glass(tester);
      await show(tester, danger: true);
      await tester.pump();
      for (var i = 0; i < 2; i++) {
        await after(tester, 1100);
        expect(letters(tester), closed);
        expect(glass(tester), green);
        await after(tester, 600);
        expect(letters(tester), closed);
        expect(glass(tester), AppColor.alarm);
        expect(signColor(tester), AppColor.surface);
        await after(tester, 1101);
        expect(letters(tester), open);
        expect(glass(tester), AppColor.alarm);
        await after(tester, 2400);
        await tester.pump();
        await after(tester, 1100);
        expect(glass(tester), AppColor.alarm);
        await after(tester, 600);
        expect(letters(tester), closed);
        expect(glass(tester), green);
        await after(tester, 1101);
        expect(letters(tester), open);
        await after(tester, 2400);
        await tester.pump();
      }
      await after(tester, 1700);
      expect(glass(tester), AppColor.alarm);
      await show(tester);
      await tester.pump();
      expect(glass(tester), green);
    },
  );

  testWidgets(
    'FEAT-001 TC-6: it waits behind the lock and starts after every unlock',
    (tester) async {
      await show(tester, locked: true);
      await after(tester, round * 2);
      expect(letters(tester), open);
      expect(tester.binding.hasScheduledFrame, isFalse);
      for (var i = 0; i < 2; i++) {
        await show(tester);
        await tester.pump();
        await after(tester, 1700);
        expect(letters(tester), closed);
        await show(tester, locked: true);
        await tester.pump();
        expect(letters(tester), open);
      }
    },
  );

  testWidgets(
    'FEAT-001 TC-7: it stops while the app is away and starts when it is back',
    (tester) async {
      void go(List<AppLifecycleState> states) =>
          states.forEach(tester.binding.handleAppLifecycleStateChanged);
      await show(tester);
      await tester.pump();
      await after(tester, 500);
      go([
        AppLifecycleState.inactive,
        AppLifecycleState.hidden,
        AppLifecycleState.paused,
      ]);
      final name = tester.element(find.byType(GlassTitle));
      await after(tester, round * 3);
      expect(tester.binding.hasScheduledFrame, isFalse);
      expect(name.dirty, isFalse);
      tester.binding.scheduleForcedFrame();
      await show(tester, danger: true);
      expect(tester.widget<GlassTitle>(find.byType(GlassTitle)).danger, isTrue);
      await after(tester, 1700);
      expect(name.dirty, isFalse);
      go([
        AppLifecycleState.hidden,
        AppLifecycleState.inactive,
        AppLifecycleState.resumed,
      ]);
      await tester.pump();
      await after(tester, 1700);
      expect(letters(tester), closed);
    },
  );

  testWidgets(
    'FEAT-001 TC-8: nothing moves when the phone removes animations; danger is red',
    (tester) async {
      await show(tester, still: true);
      final green = glass(tester);
      await after(tester, round);
      expect(tester.binding.hasScheduledFrame, isFalse);
      expect(letters(tester), open);
      await show(tester, danger: true, still: true);
      await after(tester, round);
      expect(tester.binding.hasScheduledFrame, isFalse);
      expect(letters(tester), open);
      expect(glass(tester), AppColor.alarm);
      expect(glass(tester), isNot(green));
      await show(tester);
      await tester.pump();
      await after(tester, 500);
      await show(tester, still: true);
      expect(letters(tester), open);
    },
  );

  testWidgets(
    'FEAT-001 TC-11: danger is also said in words and is easy to read',
    (tester) async {
      final handle = tester.ensureSemantics();
      await show(tester, danger: true, still: true);
      expect(
        find.bySemanticsLabel('DK Bond Alert, danger alert'),
        findsOneWidget,
      );
      for (final light in [0.0, 0.04, 0.05, 0.12]) {
        final back = Color.alphaBlend(
          AppColor.surface.withValues(alpha: light),
          AppColor.alarm,
        );
        final contrast = 1.05 / (back.computeLuminance() + 0.05);
        expect(contrast, greaterThanOrEqualTo(4.5), reason: '$light');
      }
      handle.dispose();
    },
  );

  testWidgets(
    'FEAT-001 TC-31: a busy phone that skips ticks still ends the round',
    (tester) async {
      await runZoned(
        () async {
          await show(tester);
          await tester.pump();
          for (var i = 0; i < 14; i++) {
            await after(tester, 70);
          }
          expect(letters(tester), open);
          await tester.binding.delayed(const Duration(milliseconds: 700));
          expect(tester.binding.hasScheduledFrame, isFalse);
          await after(tester, 26500);
          await after(tester, 600);
          expect(letters(tester), isNot(open));
        },
        zoneSpecification: ZoneSpecification(
          createPeriodicTimer: (self, parent, zone, period, call) =>
              _BusyTimer(parent, zone, period, call),
        ),
      );
    },
  );
}

/// Counts three ticks for each one that comes, so step 40 is never hit exactly.
class _BusyTimer implements Timer {
  _BusyTimer(
    ZoneDelegate parent,
    Zone zone,
    Duration period,
    void Function(Timer) call,
  ) {
    _timer = parent.createPeriodicTimer(zone, period, (_) => call(this));
  }

  late final Timer _timer;

  @override
  int get tick => _timer.tick * 3;

  @override
  bool get isActive => _timer.isActive;

  @override
  void cancel() => _timer.cancel();
}
